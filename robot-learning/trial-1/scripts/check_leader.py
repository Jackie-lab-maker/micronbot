import time
from lerobot.teleoperators.so_leader import SOLeader
from lerobot.teleoperators.so_leader.config_so_leader import SOLeaderTeleopConfig
from ports import arm_port

leader = SOLeader(SOLeaderTeleopConfig(port=arm_port("leader"), id="my_leader", arm_profile="am-leader-6dof"))
joint = "shoulder_lift"
print("Bring the leader shoulder lift near the middle of its travel.")
input("Press Enter, then move only that joint slowly about 10° each way. The follower stays off. ")
try:
    leader.bus.connect()
    if leader.bus.read_calibration() != leader.calibration:
        raise RuntimeError("Leader calibration does not match the saved file.")
    setting = leader.calibration[joint]
    previous = leader.bus.sync_read("Present_Position", normalize=False)
    minima = previous.copy()
    maxima = previous.copy()
    biggest_step = dict.fromkeys(previous, 0)
    outside = set()
    end = time.monotonic() + 15
    report = 0
    while time.monotonic() < end:
        now = time.monotonic()
        pose = leader.bus.sync_read("Present_Position", normalize=False)
        for name, value in pose.items():
            minima[name] = min(minima[name], value)
            maxima[name] = max(maxima[name], value)
            biggest_step[name] = max(biggest_step[name], abs(value - previous[name]))
            cal = leader.calibration[name]
            if not cal.range_min <= value <= cal.range_max:
                outside.add(name)
        if now >= report:
            print(f"Shoulder-lift encoder: {pose[joint]} (calibrated {setting.range_min} to {setting.range_max})")
            report = now + 1
        previous = pose
        time.sleep(max(0, now + 0.05 - time.monotonic()))
    print("Joint | minimum | maximum | largest change between samples")
    for name in minima:
        print(f"{name} | {minima[name]} | {maxima[name]} | {biggest_step[name]}")
    print("Joints outside calibration:", ", ".join(sorted(outside)) or "none")
finally:
    if leader.bus.is_connected:
        leader.bus.disconnect(disable_torque=False)
