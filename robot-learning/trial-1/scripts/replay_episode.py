import logging
import math
import sys
import time
from pathlib import Path

from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.robots.so_follower import SOFollower
from lerobot.robots.so_follower.config_so_follower import SOFollowerRobotConfig
from ports import arm_port

from record_pilot import QuietTargetClamps, check_arm, disable_and_verify

ROOT = Path(__file__).resolve().parents[1] / "recordings/pilots/am_arm_test_pilot_20261209_144254"
JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_yaw", "wrist_roll", "gripper")
ALIGN_SECONDS = 10

def load_episode():
    dataset = LeRobotDataset(f"j66shao/{ROOT.name}", root=ROOT, episodes=[0], video_backend="pyav")
    keys = tuple(dataset.features["action"]["names"])
    if keys != tuple(f"{joint}.pos" for joint in JOINTS) or keys != tuple(dataset.features["observation.state"]["names"]):
        raise RuntimeError("The recorded joint layout does not match the follower.")
    if dataset.fps != 8 or not 0 < dataset.num_frames <= 180 * dataset.fps:
        raise RuntimeError("Unexpected replay speed or duration.")
    table = dataset.select_columns(["action", "observation.state"])
    rows = table.with_format(None)
    initial = dict(zip(keys, map(float, rows[0]["observation.state"]), strict=True))
    actions = [
        dict(zip(keys, map(float, row["action"]), strict=True))
        for row in rows
    ]
    for sample in (initial, *actions):
        if any(not math.isfinite(value)
               or not (0 if key == "gripper.pos" else -100) <= value <= 100
               for key, value in sample.items()):
            raise RuntimeError("An episode sample is outside normalized motor bounds.")
    return dataset.fps, initial, actions

def movement_caps(arm, degrees, gripper_percent):
    return {
        joint: (gripper_percent if joint == "gripper"
                else degrees * 4095 / 360 * 200 / (calibration.range_max - calibration.range_min))
        for joint, calibration in arm.calibration.items()
    }

def bounded_action(arm, desired, previous, caps):
    targets = {}
    for joint, step in caps.items():
        key = f"{joint}.pos"
        value = previous[key]
        targets[key] = min(value + step, max(value - step, desired[key]))
    return arm.send_action(targets)

def replay(fps, initial, actions):
    follower = SOFollower(SOFollowerRobotConfig(
        port=arm_port("follower"), id="am200_follower", arm_profile="am-follower-6dof", use_degrees=False,
    ))
    armed = False
    try:
        follower.bus.connect()
        raw = check_arm(follower)
        if any(follower.bus.read("Operating_Mode", joint, normalize=False) != 0 for joint in raw):
            raise RuntimeError("Follower motors must be in position mode.")
        follower.bus.sync_write("Goal_Position", raw, normalize=False)
        current = follower.get_observation()
        previous = current.copy()
        caps = movement_caps(follower, degrees=2.5, gripper_percent=3.0)
        tolerances = movement_caps(follower, degrees=3.0, gripper_percent=5.0)
        follower.config.max_relative_target = caps
        armed = True
        follower.bus.enable_torque()
        print("Moving slowly to the recorded starting pose.")
        align_until = time.monotonic() + ALIGN_SECONDS
        while any(abs(current[f"{joint}.pos"] - initial[f"{joint}.pos"]) > tolerance
                  for joint, tolerance in tolerances.items()):
            start = time.monotonic()
            if start >= align_until:
                raise RuntimeError("The follower did not reach the start pose. Replay stopped.")
            previous = bounded_action(follower, initial, previous, caps)
            current = follower.get_observation()
            time.sleep(max(0, start + 1 / fps - time.monotonic()))

        caps = movement_caps(follower, degrees=4.0, gripper_percent=3.0)
        follower.config.max_relative_target = caps
        print(f"Replaying {len(actions)} frames at {fps} Hz. Press Control-C to stop.")
        deadline = time.monotonic() + len(actions) / fps + 5
        for index, desired in enumerate(actions, 1):
            start = time.monotonic()
            if start >= deadline:
                raise RuntimeError(f"Replay timed out after {index - 1} frames.")
            previous = bounded_action(follower, desired, previous, caps)
            time.sleep(max(0, start + 1 / fps - time.monotonic()))
        print(f"Replay completed: {len(actions)} frames.")
    finally:
        try:
            if armed:
                disable_and_verify(follower)
        finally:
            if follower.bus.is_connected:
                follower.bus.disconnect(disable_torque=False)

if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    for handler in logging.getLogger().handlers:
        handler.addFilter(QuietTargetClamps())
    fps, initial, actions = load_episode()
    print(f"Saved episode verified: {len(actions)} frames at {fps} Hz ({len(actions) / fps:.1f} seconds).")
    if "--check" not in sys.argv:
        print("Reset the task setup to match the video and keep the follower's workspace clear of hands.")
        input("Press Enter to move to the start pose and replay, or Control-C to cancel. ")
        try:
            replay(fps, initial, actions)
        except KeyboardInterrupt:
            print("Replay stopped by operator.")
