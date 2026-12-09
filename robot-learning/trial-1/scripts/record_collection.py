import fcntl
import json
import logging
import os
from queue import Empty, Full, Queue
import selectors
import subprocess
import time
from threading import Event, Thread
from pathlib import Path

import numpy as np
from lerobot.configs.video import RGBEncoderConfig
from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.robots.so_follower import SOFollower
from lerobot.robots.so_follower.config_so_follower import SOFollowerRobotConfig
from lerobot.teleoperators.so_leader import SOLeader
from lerobot.teleoperators.so_leader.config_so_leader import SOLeaderTeleopConfig
from lerobot.utils.feature_utils import build_dataset_frame, hw_to_dataset_features
from pyarrow import parquet
from ports import arm_port

CAMERA_NAME = "GC02 720P CAMERA"
CAMERA_KEY = "cam_usb"
WIDTH, HEIGHT, FPS = 640, 360, 8
DEFAULT_EPISODE_SECONDS = 60
MAX_EPISODE_SECONDS = 180
GAIN = 3.0
REVERSED = {"elbow_flex.pos", "wrist_flex.pos"}
WRIST_INPUT = {"wrist_yaw.pos": "wrist_roll.pos", "wrist_roll.pos": "wrist_yaw.pos"}
ROOT = Path(__file__).resolve().parents[1] / "recordings" / "am_arm_training_50"
REPO_ID = "j66shao/am_arm_training_50"
TARGET_EPISODES = 50

class QuietTargetClamps(logging.Filter):
    def filter(self, record):
        return not record.getMessage().startswith("Relative goal position magnitude had to be clamped")

def open_camera():
    return subprocess.Popen([
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "fatal", "-f", "avfoundation",
        "-framerate", "10", "-video_size", "1280x720", "-pixel_format", "uyvy422",
        "-i", f"{CAMERA_NAME}:none", "-an", "-vf", f"fps={FPS},scale={WIDTH}:{HEIGHT}",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1",
    ], stdout=subprocess.PIPE, bufsize=0)

def close_camera(camera):
    camera.terminate()
    camera.stdout.close()
    try:
        camera.wait(timeout=2)
    except subprocess.TimeoutExpired:
        camera.kill()
        camera.wait()

class LivePreview:
    def __init__(self):
        self.pending = Queue(maxsize=1)
        self.done = Event()
        self.player = subprocess.Popen([
            "ffplay", "-hide_banner", "-loglevel", "error", "-probesize", "32",
            "-analyzeduration", "0", "-fflags", "nobuffer", "-framedrop",
            "-window_title", "AM-ARM200 | Live GC02 Camera", "-x", "800", "-y", "450",
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{WIDTH}x{HEIGHT}",
            "-framerate", str(FPS), "-i", "pipe:0",
        ], stdin=subprocess.PIPE, bufsize=0)
        self.worker = Thread(target=self._show_frames, daemon=True)
        self.worker.start()

    def submit(self, frame):
        if self.done.is_set():
            return
        try:
            self.pending.put_nowait(frame)
        except Full:
            pass

    def _show_frames(self):
        while not self.done.is_set():
            try:
                frame = self.pending.get(timeout=0.1)
            except Empty:
                continue
            try:
                remaining = memoryview(frame).cast("B")
                while remaining:
                    written = self.player.stdin.write(remaining)
                    if not written:
                        return
                    remaining = remaining[written:]
            except (BrokenPipeError, OSError):
                return

    def close(self):
        self.done.set()
        self.player.terminate()
        try:
            self.player.wait(timeout=1)
        except subprocess.TimeoutExpired:
            self.player.kill()
            self.player.wait()
        self.worker.join(timeout=1)
        self.player.stdin.close()

def read_frame(stream, timeout=0.8):
    expected = WIDTH * HEIGHT * 3
    data = bytearray()
    deadline = time.monotonic() + timeout
    with selectors.DefaultSelector() as poll:
        poll.register(stream, selectors.EVENT_READ)
        while len(data) < expected:
            if not poll.select(max(0, deadline - time.monotonic())):
                raise RuntimeError("The camera stopped supplying frames.")
            block = os.read(stream.fileno(), expected - len(data))
            if not block:
                raise RuntimeError("The camera feed closed.")
            data.extend(block)
    return np.frombuffer(data, dtype=np.uint8).reshape(HEIGHT, WIDTH, 3)

class StartingPoseError(RuntimeError):
    pass

def check_arm(arm):
    if len(arm.calibration) != 7 or arm.bus.read_calibration() != arm.calibration:
        raise RuntimeError(f"{arm.id}: saved calibration does not match all seven motors.")
    raw = arm.bus.sync_read("Present_Position", normalize=False)
    outside = []
    for joint, value in raw.items():
        limits = arm.calibration[joint]
        if not limits.range_min <= value <= limits.range_max:
            outside.append(f"{joint}: {value}, expected {limits.range_min}–{limits.range_max}")
    if outside:
        raise StartingPoseError(f"{arm.id}: " + "; ".join(outside))
    if any(arm.bus.read("Torque_Enable", joint, normalize=False) for joint in raw):
        raise RuntimeError(f"{arm.id}: torque was already enabled.")
    return raw

def disable_and_verify(follower):
    joints = list(follower.bus.motors)
    try:
        follower.bus.sync_write("Torque_Enable", dict.fromkeys(joints, 0), normalize=False)
    except ConnectionError as error:
        print(f"Group torque-off write failed: {error}")
    unverified = []
    for joint in joints:
        try:
            if follower.bus.read("Torque_Enable", joint, normalize=False, num_retry=2):
                follower.bus.disable_torque(joint, num_retry=3)
            if follower.bus.read("Torque_Enable", joint, normalize=False, num_retry=2):
                unverified.append(joint)
        except ConnectionError:
            unverified.append(joint)
    if unverified:
        raise RuntimeError(
            "Torque off could not be verified. Switch off the follower's 12 V supply before handling it. "
            + ", ".join(unverified)
        )
    print("Follower torque verified off on all seven motors.")

def open_collection(root):
    return LeRobotDataset.resume(
        REPO_ID, root=root, video_backend="pyav", streaming_encoding=True,
        encoder_threads=2, rgb_encoder=RGBEncoderConfig(vcodec="h264", preset="fast"),
    )

def collection_count():
    return json.loads((ROOT / "meta/info.json").read_text())["total_episodes"]

def record_episode(task, episode_seconds):
    leader = SOLeader(SOLeaderTeleopConfig(
        port=arm_port("leader"), id="my_leader", arm_profile="am-leader-6dof", use_degrees=False,
    ))
    follower = SOFollower(SOFollowerRobotConfig(
        port=arm_port("follower"), id="am200_follower", arm_profile="am-follower-6dof", use_degrees=False,
    ))
    camera = None
    preview = None
    dataset = None
    pending = False
    armed = False
    stopped = False
    try:
        try:
            leader.bus.connect()
            follower.bus.connect()
            check_arm(leader)
            raw = check_arm(follower)
            if any(follower.bus.read("Operating_Mode", joint, normalize=False) != 0 for joint in raw):
                raise RuntimeError("Follower motors must be in position mode.")
            camera = open_camera()
            first_frame = read_frame(camera.stdout, timeout=5)
            preview = LivePreview()
            preview.submit(first_frame)
            print("Live camera preview is open. Recording starts in about five seconds.")
            preview_until = time.monotonic() + 5
            while time.monotonic() < preview_until:
                preview.submit(read_frame(camera.stdout))

            features = hw_to_dataset_features(follower.action_features, "action")
            observations = dict(follower.observation_features, **{CAMERA_KEY: (HEIGHT, WIDTH, 3)})
            features.update(hw_to_dataset_features(observations, "observation"))
            dataset = open_collection(ROOT)
            if dataset.fps != FPS or any(
                dataset.features[key]["dtype"] != expected["dtype"]
                or tuple(dataset.features[key]["shape"]) != tuple(expected["shape"])
                or dataset.features[key]["names"] != expected["names"]
                for key, expected in features.items()
            ):
                raise RuntimeError("Recording features no longer match the accepted training dataset.")
            raw = check_arm(follower)
            follower.bus.sync_write("Goal_Position", raw, normalize=False)
            origin = follower.get_observation()
            leader_origin = leader.get_action()
            caps = {}
            for joint, calibration in follower.calibration.items():
                span = calibration.range_max - calibration.range_min
                caps[joint] = 3.0 if joint == "gripper" else 4.0 * 4095 / 360 * 200 / span
            follower.config.max_relative_target = caps
            previous = origin.copy()
            armed = True
            follower.bus.enable_torque()
            print(f"Recording one local episode for {episode_seconds} seconds. Control-C ends the take so you can choose whether to keep it.")
            deadline = time.monotonic() + episode_seconds
            for _ in range(FPS * episode_seconds):
                start = time.monotonic()
                if start >= deadline:
                    break
                image = read_frame(camera.stdout)
                preview.submit(image)
                observation = follower.get_observation()
                leader_pose = leader.get_action()
                targets = {}
                for key, neutral in origin.items():
                    source = WRIST_INPUT.get(key, key)
                    direction = -1 if key in REVERSED else 1
                    value = neutral + direction * GAIN * (leader_pose[source] - leader_origin[source])
                    minimum = 0 if key == "gripper.pos" else -100
                    value = min(100, max(minimum, value))
                    step = caps[key.removesuffix(".pos")]
                    if key == "wrist_yaw.pos":
                        travel = step * (36 / 4)
                        value = min(neutral + travel, max(neutral - travel, value))
                    targets[key] = min(previous[key] + step, max(previous[key] - step, value))
                previous = follower.send_action(targets)
                observation[CAMERA_KEY] = image
                frame = build_dataset_frame(dataset.features, observation, "observation")
                frame.update(build_dataset_frame(dataset.features, previous, "action"))
                pending = True
                dataset.add_frame(dict(frame, task=task))
                time.sleep(max(0, start + 1 / FPS - time.monotonic()))
        except KeyboardInterrupt:
            stopped = True
        finally:
            try:
                if armed:
                    disable_and_verify(follower)
            finally:
                for arm in (follower, leader):
                    if arm.bus.is_connected:
                        arm.bus.disconnect(disable_torque=False)
                try:
                    if camera is not None:
                        close_camera(camera)
                finally:
                    if preview is not None:
                        preview.close()
        if dataset is not None and dataset.has_pending_frames():
            frames = dataset.writer.episode_buffer["size"]
            answer = input(f"Recorded {frames} frames. Did the task succeed? Keep this take [y/N]: ").strip().lower()
            if answer in {"y", "yes"}:
                dataset.save_episode(parallel_encoding=False)
                pending = False
                print(f"Kept {frames} frames. Progress: {dataset.meta.total_episodes}/{TARGET_EPISODES} episodes.")
            else:
                print("Take discarded. The accepted episode count is unchanged.")
        elif stopped:
            print("Recording stopped before any frames were captured.")
    finally:
        if dataset is not None:
            try:
                if pending:
                    dataset.clear_episode_buffer()
            finally:
                dataset.finalize()

if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    for handler in logging.getLogger().handlers:
        handler.addFilter(QuietTargetClamps())
    task = parquet.read_table(ROOT / "meta/tasks.parquet", columns=["task"])["task"][0].as_py()
    print(f"Task: {task}")
    print(f"Local collection: {collection_count()}/{TARGET_EPISODES} accepted episodes.")
    while True:
        entered = input(f"Recording seconds, {DEFAULT_EPISODE_SECONDS}–{MAX_EPISODE_SECONDS} [{DEFAULT_EPISODE_SECONDS}]: ").strip()
        if not entered:
            episode_seconds = DEFAULT_EPISODE_SECONDS
            break
        if entered.isascii() and entered.isdecimal() and len(entered) <= 3:
            episode_seconds = int(entered)
            if DEFAULT_EPISODE_SECONDS <= episode_seconds <= MAX_EPISODE_SECONDS:
                break
        print(f"Enter a whole number from {DEFAULT_EPISODE_SECONDS} to {MAX_EPISODE_SECONDS}.")
    lock_path = Path(__file__).with_name("collection.lock")
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        while (count := collection_count()) < TARGET_EPISODES:
            print(f"{count}/{TARGET_EPISODES} accepted.")
            choice = input("Reset the object and clear your hands. Enter to record, q to finish for now: ").strip().lower()
            if choice == "q":
                break
            if choice:
                continue
            try:
                record_episode(task, episode_seconds)
            except StartingPoseError as error:
                print(error)
                print("Move the listed joints toward mid-travel, then retry.")
        print(f"Saved {collection_count()}/{TARGET_EPISODES} accepted episodes in {ROOT}.")
