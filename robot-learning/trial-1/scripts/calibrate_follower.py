from lerobot.robots.so_follower import SOFollower
from lerobot.robots.so_follower.config_so_follower import SOFollowerRobotConfig
from ports import arm_port

print("Support the follower before starting. Calibration disables motor torque.")
input("Press Enter once the follower is supported, or Control-C to cancel. ")
follower = SOFollower(SOFollowerRobotConfig(
    port=arm_port("follower"), id="am200_follower", arm_profile="am-follower-6dof",
))
if follower.calibration_fpath.exists():
    raise SystemExit(f"Fresh calibration stopped: {follower.calibration_fpath} already exists.")

try:
    follower.bus.connect()
    follower.calibrate()
    live = follower.bus.read_calibration()
    if len(live) != 7 or live != follower.calibration:
        raise RuntimeError("Saved follower calibration did not match all seven motors")
    print("Verified saved follower calibration against all seven motors.")
finally:
    if follower.bus.is_connected:
        try:
            follower.bus.disable_torque(num_retry=5)
            if any(follower.bus.read("Torque_Enable", joint, normalize=False) for joint in follower.bus.motors):
                raise RuntimeError("Follower torque could not be verified off")
            print("Follower torque verified off.")
        finally:
            follower.bus.disconnect(disable_torque=False)
