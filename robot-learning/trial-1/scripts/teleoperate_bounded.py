import logging
import time

from lerobot.robots.so_follower import SOFollower
from lerobot.robots.so_follower.config_so_follower import SOFollowerRobotConfig
from lerobot.teleoperators.so_leader import SOLeader
from lerobot.teleoperators.so_leader.config_so_leader import SOLeaderTeleopConfig
from ports import arm_port

DURATION = 180
HZ = 15
BODY_STEP_DEGREES = 4.0
GRIPPER_STEP_PERCENT = 3.0
LEADER_GAIN = 3.0
REVERSED_JOINTS = {'elbow_flex.pos', 'wrist_flex.pos'}
WRIST_INPUTS = {'wrist_yaw.pos': 'wrist_roll.pos', 'wrist_roll.pos': 'wrist_yaw.pos'}
WRIST_YAW_TRAVEL_DEGREES = 36.0

class StartupPoseError(RuntimeError):
    pass

def arm_check(arm):
    if len(arm.calibration) != 7 or arm.bus.read_calibration() != arm.calibration:
        raise RuntimeError(f"{arm.id}: saved calibration does not match all seven motors")
    raw = arm.bus.sync_read("Present_Position", normalize=False)
    outside = []
    for joint, position in raw.items():
        limits = arm.calibration[joint]
        if not limits.range_min <= position <= limits.range_max:
            outside.append(f"{joint}: {position}, expected {limits.range_min}–{limits.range_max}")
    if outside:
        raise StartupPoseError(f"{arm.id}: " + "; ".join(outside))
    for joint in raw:
        if arm.bus.read("Torque_Enable", joint, normalize=False):
            raise RuntimeError(f"{arm.id}: {joint} torque is already enabled")
    return raw

def scaled_target(key, leader_position, leader_start, follower_start):
    direction = -1 if key in REVERSED_JOINTS else 1
    target = follower_start + direction * LEADER_GAIN * (leader_position - leader_start)
    lower = 0.0 if key == "gripper.pos" else -100.0
    return min(100.0, max(lower, target))

def movement_caps(arm):
    caps = {}
    for joint, limits in arm.calibration.items():
        if joint == "gripper":
            caps[joint] = GRIPPER_STEP_PERCENT
        else:
            ticks = BODY_STEP_DEGREES * 4095 / 360
            caps[joint] = ticks * 200 / (limits.range_max - limits.range_min)
    return caps

class HideExpectedClamping(logging.Filter):
    def filter(self, record):
        return not record.getMessage().startswith("Relative goal position magnitude had to be clamped")

def test():
    print(f"Full calibrated travel. Each joint is limited to {BODY_STEP_DEGREES:g} degrees per update at up to {HZ} Hz.")
    print(f"The gripper is limited to {GRIPPER_STEP_PERCENT:g}% of its range per update. Keep clear of the follower.")
    print(f"Input gain is {LEADER_GAIN:g}x from the starting poses. Hold the leader still as the session starts.")
    print("Elbow flex (3) and wrist flex (4) are reversed to match your arm setup.")
    print("Wrist verification: leader 5 drives follower 6, and leader 6 drives follower 5.")
    print(f"Follower wrist roll (ID 6) uses its full calibrated travel. Wrist yaw (ID 5) stays within {WRIST_YAW_TRAVEL_DEGREES:g} degrees of its starting position.")
    input("Press Enter to start the three-minute session or Control-C to cancel. ")
    leader = SOLeader(SOLeaderTeleopConfig(
        port=arm_port("leader"), id="my_leader", arm_profile="am-leader-6dof", use_degrees=False,
    ))
    follower = SOFollower(SOFollowerRobotConfig(
        port=arm_port("follower"), id="am200_follower", arm_profile="am-follower-6dof", use_degrees=False,
    ))
    armed = False
    try:
        leader.bus.connect()
        follower.bus.connect()
        arm_check(leader)
        raw = arm_check(follower)
        if any(follower.bus.read("Operating_Mode", joint, normalize=False) != 0 for joint in follower.bus.motors):
            raise RuntimeError("Follower motors must be in position mode")
        caps = movement_caps(follower)
        follower.config.max_relative_target = caps
        follower.bus.sync_write("Goal_Position", raw, normalize=False)
        initial = follower.get_observation()
        leader_start = leader.get_action()
        previous_targets = initial.copy()
        wrist_envelope = WRIST_YAW_TRAVEL_DEGREES / BODY_STEP_DEGREES
        max_motion = dict.fromkeys(initial, 0.0)
        count = 0
        armed = True
        follower.bus.enable_torque()
        print("Teleoperation active. Press Control-C to stop.")
        deadline = time.monotonic() + DURATION
        while time.monotonic() < deadline:
            start = time.monotonic()
            desired = leader.get_action()
            targets = {}
            for key, origin in initial.items():
                leader_key = WRIST_INPUTS.get(key, key)
                target = scaled_target(key, desired[leader_key], leader_start[leader_key], origin)
                step = caps[key.removesuffix(".pos")]
                if key == "wrist_yaw.pos":
                    travel = step * wrist_envelope
                    target = min(origin + travel, max(origin - travel, target))
                previous = previous_targets[key]
                targets[key] = min(previous + step, max(previous - step, target))
            previous_targets = follower.send_action(targets)
            for key, pos in follower.get_observation().items():
                max_motion[key] = max(max_motion[key], abs(pos - initial[key]))
            count += 1
            time.sleep(max(0, start + 1 / HZ - time.monotonic()))
        print(f"Completed {count} control updates.")
        print("Peak observed motion in normalized joint units:", max_motion)
    finally:
        try:
            if armed and follower.bus.is_connected:
                follower.bus.disable_torque(num_retry=5)
                if any(follower.bus.read("Torque_Enable", joint, normalize=False) for joint in follower.bus.motors):
                    raise RuntimeError("Follower torque could not be verified off")
                print("Follower torque verified off on all seven motors.")
        finally:
            if follower.bus.is_connected:
                follower.bus.disconnect(disable_torque=False)
            if leader.bus.is_connected:
                leader.bus.disconnect(disable_torque=False)

logging.basicConfig(level=logging.WARNING)
for handler in logging.getLogger().handlers:
    handler.addFilter(HideExpectedClamping())
try:
    while True:
        try:
            test()
        except StartupPoseError as error:
            print(error)
            print("Move the listed joints toward mid-travel, then retry.")
        else:
            break
except KeyboardInterrupt:
    print("Teleoperation stopped by operator.")
