# Run Trial 1 on the Mac

The physical leader is powered by its own 5 V supply. The standard follower uses its own 12 V supply. Both USB serial adapters and the GC02 USB camera connect to the Mac.

Use Python 3.12 in the `lerobot_alohamini` environment. This run used [LeRobot fork revision d78dd5c](https://github.com/liyiteng/lerobot_alohamini/tree/d78dd5c0ee563566266d118538f77ba5bbe5c7c9) with FFmpeg 7.1.1. The camera and live preview use AVFoundation and `ffplay`.

From `robot-learning/trial-1`, activate the environment and identify both ports. Set them to the actual device paths reported by the serial listing.

```bash
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda activate "$HOME/miniforge3/envs/lerobot_alohamini"
export PATH="$CONDA_PREFIX/bin:$PATH"
python -m serial.tools.list_ports -v
export AM_ARM_LEADER_PORT='/dev/cu.usbmodem...'
export AM_ARM_FOLLOWER_PORT='/dev/cu.usbmodem...'
```

Use IDs `my_leader` and `am200_follower`. The [saved calibration files](../calibrations/) belong to the physical arms used in this trial. They correspond to LeRobot's `teleoperators/so_leader/` and `robots/so_follower/` calibration directories under `~/.cache/huggingface/lerobot/calibration/`.

## Record and review

Run one of these commands from the activated environment. You can also open the [Mac recorder launcher](../Record%20AM-ARM200%20Training%20Episodes.command), which prompts for the serial ports.

| Command | Use |
| --- | --- |
| `python scripts/record_collection.py` | Append accepted episodes to `recordings/am_arm_training_50`. |
| `python scripts/record_pilot.py` | Save a standalone local take and open it in QuickTime. |
| `python scripts/teleoperate_bounded.py` | Open a three-minute leader-driven session with movement-rate limits. |
| `python scripts/replay_episode.py --check` | Load and verify the approved pilot offline without accessing the robot. |
| `python scripts/replay_episode.py` | Return slowly to the saved starting pose and replay after operator confirmation. |
| `python scripts/check_leader.py` | Read the leader encoders during a short manual sweep. |
| `python scripts/check_joint.py` | Measure commanded versus actual movement for one selected joint. |

The collection prompts for a duration between 60 and 180 seconds and shows a live camera preview. Reset the object and clear your hands before each take. Press Control-C in Terminal to finish a take early, then enter `y` if the object ended up in the box. Enter `q` between takes to pause. Run the same collector again to resume.

The follower uses `am-follower-6dof` and the leader uses `am-leader-6dof`. Follower IDs 3 and 4 reverse direction in the software. Leader IDs 5 and 6 feed follower IDs 6 and 5 respectively. Recording keeps 3× input gain and applies caps before saving the actual commands sent to the follower.

To prepare a new leader servo, switch off the 5 V supply, connect only the intended servo, and restore power. From Trial 1, set `AM_ARM_LEROBOT_ROOT` to the LeRobot checkout and run `python scripts/verify_or_assign_leader_servo.py <target-id>`. The tool scans and verifies that a single STS3215 responds before changing an ID. The [AM-ARM200 assembly guide](https://github.com/liyiteng/AM-ARM/blob/main/am-arm200/hardware_assembly.md#leader-arm-5v) shows the joint order.
