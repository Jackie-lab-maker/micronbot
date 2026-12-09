import math
import time

from lerobot.robots.so_follower import SOFollower
from lerobot.robots.so_follower.config_so_follower import SOFollowerRobotConfig
from lerobot.teleoperators.so_leader import SOLeader
from lerobot.teleoperators.so_leader.config_so_leader import SOLeaderTeleopConfig
from ports import arm_port

JOINTS = {"1": "shoulder_lift", "2": "wrist_flex", "3": "shoulder_pan"}
choice = input("Test one joint: [1] shoulder lift (default), [2] wrist flex, [3] shoulder pan: ").strip() or "1"
if choice not in JOINTS:
    raise SystemExit("No joint selected.")
joint = JOINTS[choice]
key = f"{joint}.pos"
print("Clear the follower's workspace. Hold the leader still until the test starts.")
input("Press Enter to start a 20-second test, or Control-C to cancel. ")

leader = SOLeader(SOLeaderTeleopConfig(port=arm_port("leader"), id="my_leader", arm_profile="am-leader-6dof"))
follower = SOFollower(SOFollowerRobotConfig(port=arm_port("follower"), id="am200_follower", arm_profile="am-follower-6dof"))
armed = False

def check(arm):
    if len(arm.calibration) != 7 or arm.bus.read_calibration() != arm.calibration:
        raise RuntimeError(f"{arm.id}: calibration mismatch")
    values = arm.bus.sync_read("Present_Position", normalize=False)
    for name, raw in values.items():
        cal = arm.calibration[name]
        if not cal.range_min <= raw <= cal.range_max:
            raise RuntimeError(f"{arm.id}: {name} is outside the calibration range")
        if arm.bus.read("Torque_Enable", name, normalize=False):
            raise RuntimeError(f"{arm.id}: {name} torque is already enabled")
    return values

try:
    leader.bus.connect()
    follower.bus.connect()
    check(leader)
    raw = check(follower)
    if any(follower.bus.read("Operating_Mode", name, normalize=False) != 0 for name in follower.bus.motors):
        raise RuntimeError("Follower must be in position mode")
    follower.bus.sync_write("Goal_Position", raw, normalize=False)
    initial = follower.get_observation()[key]
    reference = leader.get_action()[key]
    allowed = follower.calibration[joint]
    # LeRobot's degree convention uses the midpoint of each calibrated range.
    midpoint = (allowed.range_min + allowed.range_max) / 2
    low = max(initial - 12, (allowed.range_min - midpoint) * 360 / 4095)
    high = min(initial + 12, (allowed.range_max - midpoint) * 360 / 4095)
    if not low <= initial <= high:
        raise RuntimeError("Starting pose is outside the selected range")
    goal = initial
    peaks = [0.0, 0.0, 0.0]
    armed = True
    follower.bus.enable_torque()
    print(f"Test active. Slowly move only the leader's {joint.replace('_', ' ')} joint, about 10 degrees each way.")
    previous_time = time.monotonic()
    end = previous_time + 20
    report_at = previous_time
    while time.monotonic() < end:
        now = time.monotonic()
        leader_change = leader.get_action()[key] - reference
        current = follower.get_observation()[key]
        if not math.isfinite(leader_change) or not math.isfinite(current):
            raise RuntimeError("Invalid position reading")
        if abs(current - initial) > 16:
            raise RuntimeError("Follower exceeded the selected joint's travel limit")
        desired = min(high, max(low, initial + leader_change))
        step = min(0.1, now - previous_time) * 18
        goal = min(goal + step, max(goal - step, desired))
        command = min(high, max(low, min(current + 5, max(current - 5, goal))))
        follower.send_action({key: command})
        for index, value in enumerate((leader_change, command - initial, current - initial)):
            peaks[index] = max(peaks[index], abs(value))
        if now >= report_at:
            print(f"Leader {leader_change:+5.1f}°, command {command - initial:+5.1f}°, follower {current - initial:+5.1f}°")
            report_at = now + 1
        previous_time = now
        time.sleep(max(0, now + 0.05 - time.monotonic()))
    print(f"Peak movement: leader {peaks[0]:.1f}°, command {peaks[1]:.1f}°, follower {peaks[2]:.1f}°.")
except KeyboardInterrupt:
    print("Test stopped by operator.")
finally:
    try:
        if follower.bus.is_connected and armed:
            follower.bus.disable_torque(num_retry=5)
            if any(follower.bus.read("Torque_Enable", j, normalize=False) for j in follower.bus.motors):
                raise RuntimeError("Follower torque could not be verified off")
            print("Follower torque verified off.")
    finally:
        if follower.bus.is_connected:
            follower.bus.disconnect(disable_torque=False)
        if leader.bus.is_connected:
            leader.bus.disconnect(disable_torque=False)
