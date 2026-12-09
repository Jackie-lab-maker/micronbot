[Robot-learning architecture](../README.md)

# Trial 1 · Single-arm MicronArm with ACT

## Architecture

```mermaid
flowchart LR
    L["AM-ARM200 leader"] --> M["Mac · teleoperation and recording"]
    M -->|"USB"| A["Servo adapter · MicronArm"]
    C["Camera"] -->|"USB"| M
    M --> D["Demonstration dataset"]
    D --> G["AutoDL GPU · ACT training"]
    G --> P["ACT checkpoint · robot evaluation"]
```

**Goal.** Train and evaluate ACT to pick up a red object and place it in a box with the single arm.

### Status

The current recording setup uses an AM-ARM200 leader and follower on the Mac with a GC02 USB camera. The training dataset contains **2/50 accepted demonstrations** in this snapshot. The Quest work below documents the earlier prototype. Trial 2 adds a second arm, and Trial 3 moves to the full robot on a Raspberry Pi 5.

| Step | Item | State | Note |
| --- | --- | --- | --- |
| 1 | Install LeRobot on the Mac | Done | `lerobot_alohamini` installed |
| 2 | Find the servo adapter port | Done | Recheck if the port changes |
| 3 | Calibrate the follower arm | Done | Lift and elbow ranges look narrow, see Gotchas |
| 4 | Set up the USB camera | Done | GC02 footage stored at 640×360 and 8 fps |
| 5 | Test joint readings, camera and small motion | Done | |
| 6 | Prepare the URDF for IK | Done | Calibration limits, axis corrections and tip frame added |
| 7 | Check URDF alignment against the arm | Done | Zero pose, six joint directions and tip |
| 8 | Leader-arm teleoperation and demonstration recording | In progress | Physical leader and follower, live preview and per-take review |
| 9 | Check the demonstration dataset | In progress | Verified camera video, actions and follower joint states |
| 10 | Train ACT | Not started | Planned on an AutoDL cloud GPU |
| 11 | Evaluate ACT on the arm | Not started | About 20 attempts per checkpoint, then iterate |

### Earlier Quest architecture

The Mac does the work of both the Raspberry Pi and the PC: it reads the Quest, computes the IK and drives the arm over USB.

```mermaid
flowchart LR
    Q["Quest 3 controllers<br/>WebXR page"] -- "WSS :8443" --> M["Mac<br/>server + retarget + IK"]
    M -- "USB" --> S["Servo adapter<br/>(12 V supply)"]
    S --> A["AM-ARM200<br/>follower arm"]
    C["USB camera"] -- "USB" --> M
```

Solid boxes work and are verified today. The Quest-to-Mac link and the retarget and IK stage are not confirmed or built yet. Trial 2 explores two-arm control. Trial 3 plans to connect the full robot through a Pi 5 host.

### Hardware and software for the earlier Quest prototype

The prototype used one AM-ARM200 follower and one USB camera on a Mac, with Quest 3 controllers intended as the leader.

**Hardware**

- AM-ARM200 follower arm: 6+1 DoF (six joints plus gripper), STS3215 and STS3095 servos
- Waveshare servo controller (USB) and a 12 V supply. USB alone does not power the servos.
- Mac (Apple silicon laptop)
- USB camera: macOS camera index 2, 1080p native, used at 640x480 and 30 fps
- Meta Quest 3 and controllers, on the same Wi-Fi network as the Mac
- Raspberry Pi 5: not used in this trial (see Trial 3)

**Software**

- Fork [`liyiteng/lerobot_alohamini`](https://github.com/liyiteng/lerobot_alohamini), based on Hugging Face LeRobot
- Python 3.12 in a conda environment named `lerobot_alohamini`
- `placo` for kinematics, installed by the `[all]` extras
- `aiohttp` for the Quest stream server, `matplotlib` for the alignment drawing

### Repo layout

All custom scripts sit in the repo root, the URDFs in `assets/am_arm200/`, and the Quest stream in `quest_teleop/`.

```text
lerobot_alohamini/
├── assets/am_arm200/
│   ├── am-arm200.urdf             # working URDF: renamed joints, real limits, flipped axes, tip link
│   ├── am-arm200.original.urdf    # untouched copy as received
│   └── am-arm200-ik.urdf          # generated kinematics-only copy (no meshes), used by the IK
├── test_follower.py               # connect, read joints and a camera frame
├── test_move.py                   # nudge shoulder_pan by +5 deg and back
├── fk_monitor.py                  # live joint angles and forward-kinematics position
├── align_check.py                 # live skeleton from the URDF vs the real arm
├── patch_limits.py                # writes calibration ranges into the URDF as joint limits
├── build_urdf.py                  # axis fixes, tip link, regenerates the IK URDF
└── quest_teleop/
    ├── index.html                 # WebXR page, runs in the Quest browser
    ├── server.py                  # HTTPS and WebSocket server, prints controller data
    └── cert.pem, key.pem          # self-signed certificate (do not commit)
```

Copies of all these scripts are in [`scripts/`](../scripts/), exactly as run on the Mac.

The calibration file is stored outside the repo:

```text
~/.cache/huggingface/lerobot/calibration/robots/so_follower/my_follower.json
```

Suggested `.gitignore` entry:

```text
quest_teleop/*.pem
```

### Step 1: Install on the Mac

The fork installs into a Python 3.12 conda environment (Miniforge is installed first). The fork's install guide documents Ubuntu x86-64 and Raspberry Pi ARM64, so macOS is not a documented target, but it worked here.

```bash
git clone https://github.com/liyiteng/lerobot_alohamini.git
cd lerobot_alohamini
conda create -y -n lerobot_alohamini python=3.12
conda activate lerobot_alohamini
pip install -e ".[all]"
pip install pyzmq feetech-servo-sdk
conda install -y ffmpeg=7.1.1 -c conda-forge
pip install aiohttp matplotlib
```

- `-e` installs the repo in editable mode, so code changes apply without reinstalling.
- `feetech-servo-sdk` is the servo driver. `ffmpeg` encodes and decodes the dataset videos.
- If `pip install -e ".[all]"` fails on macOS, `pip install -e .` plus the two extra packages is enough for teleop and recording.

Check the install:

```bash
python -c "import lerobot; print('lerobot ok')"
python -c "import placo; print('placo ok')"
```

### Step 2: Find the servo port

The servo adapter shows up on macOS as `/dev/tty.usbmodemXXXXXXXX`. Find it with LeRobot's port finder:

```bash
lerobot-find-port
```

Follow the prompt: unplug the adapter's USB cable, then press Enter. It prints the port that disappeared. The port in this setup was `/dev/tty.usbmodem5C931508261`.

- The adapter also needs the 12 V supply connected, not just USB.
- Port names can change after a reconnect or reboot, so run the finder again if the arm is not found.

### Step 3: Calibrate the follower

The follower is calibrated on its own, with no leader arm. The command comes from `docs/alohamini/am-arm200.md` section 3, and the port is passed as a flag, so no config file needs editing:

```bash
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/tty.usbmodem5C931508261 \
    --robot.id=my_follower \
    --robot.arm_profile=am-follower-6dof
```

For the AM-ARM200 Pro, use `am-follower-6dof-hd` as the arm profile.

- If a calibration file for that id already exists, the script asks whether to reuse it. Type `c` to recalibrate.
- Put the arm in the middle of its range and press Enter. Then move every joint slowly to both mechanical stops and press Enter again.
- Power-cycle the arm after calibrating, as the doc requires.

The saved calibration gives these limits, as half-range about the calibrated midpoint:

| Joint | Half-range (degrees) |
| --- | ---: |
| `shoulder_pan` | 125.5 |
| `shoulder_lift` | 31.2 |
| `elbow_flex` | 41.9 |
| `wrist_flex` | 93.5 |
| `wrist_yaw` | 95.3 |
| `wrist_roll` | full turn, not range-limited |

Degrees come from servo ticks (4096 per revolution):

```math
\theta_{\text{half}} = \frac{\text{range\_max} - \text{range\_min}}{2} \cdot \frac{360}{4095}
```

`use_degrees` defaults to `True` in the follower config, so joint readings are in degrees.

### Step 4: Cameras

Camera ID 2 is the one in use, configured at 640x480 and 30 fps. List the available cameras and save a test frame from each:

```bash
lerobot-find-cameras
```

Three sources were listed on the Mac, and test frames were saved to `outputs/captured_images`. The correct source was identified by opening those images.

- On macOS the list can include the built-in camera and a nearby iPhone (Continuity Camera), so the IDs are not only the cameras you plugged in.
- Camera 2 reports 1920x1080 at 30 fps natively. It was configured at 640x480 and returns frames of shape (480, 640, 3).
- Camera IDs can reorder when devices are plugged or unplugged. Keep the cameras connected the same way, and recheck after changes.
- macOS may ask to let Terminal use the camera. Click Allow.

### Step 5: Link test

The Mac can read the arm and camera and command a small motion, which confirms the whole serial and camera path before any teleoperation work.

`test_follower.py` connects the arm with the camera and reads one observation:

```python
from lerobot.cameras.opencv import OpenCVCameraConfig
from lerobot.robots.so_follower import SOFollower, SOFollowerRobotConfig

config = SOFollowerRobotConfig(
    port="/dev/tty.usbmodem5C931508261",
    id="my_follower",
    arm_profile="am-follower-6dof",
    cameras={"camera2": OpenCVCameraConfig(index_or_path=2, width=640, height=480, fps=30)},
)
robot = SOFollower(config)
robot.connect()
obs = robot.get_observation()   # joint .pos values in degrees + camera frame (480, 640, 3)
robot.disconnect()
```

Run it from the repo root:

```bash
python test_follower.py
```

The verified output was seven joint readings (`shoulder_pan.pos` through `gripper.pos`) and `camera2: image (480, 640, 3)`.

`test_move.py` reads the current positions, ramps `shoulder_pan` by +5 degrees over about 0.5 s with `robot.send_action(...)`, and ramps back:

```bash
python test_move.py
```

The base moved and returned, so the Mac can command the arm. Connecting turns servo torque on, so keep clear of the joints and the gripper, and keep a hand near the 12 V plug.

### Step 6: URDF for IK

The AM-ARM200 URDF (`am-arm200.urdf`) had four problems for use with LeRobot's IK, and each one is fixed by a script in the repo.

| Problem | Fix |
| --- | --- |
| Joint names did not match LeRobot's motor names (`left_shoulder_pan`, `left_wrist_yaw_joint`, ...) | Renamed to `shoulder_pan`, `shoulder_lift`, `elbow_flex`, `wrist_flex`, `wrist_yaw`, `wrist_roll`, `gripper`. Only the `<joint name=...>` tags change, so link names are untouched. |
| Joint limits were placeholders (plus or minus 3.14 rad, `effort=0`) | `patch_limits.py` writes calibration-derived limits in radians for the five limited joints |
| Mesh paths use `package://am-arm200/am-arm200-meshes/...`, which `placo` cannot resolve | `build_urdf.py` makes a kinematics-only copy, `am-arm200-ik.urdf`, with all `<visual>` and `<collision>` blocks removed |
| No end-effector frame for the IK to target | Added a fixed link `gripper_tip` (below) |

The kinematic chain, confirmed from the `<parent>` and `<child>` tags:

```text
left_Base -> shoulder_pan -> left_Rotation_Pitch -> shoulder_lift -> left_Upper_Arm
-> elbow_flex -> left_Lower_Arm -> wrist_flex -> left_Wrist_Pitch_Roll
-> wrist_yaw -> left_wrist_yaw -> wrist_roll -> left_Fixed_Jaw
     |- gripper -> left_Moving_Jaw
     |- left_camera_joint8 (fixed) -> left_camera
```

The two axis fixes (found in the alignment check) are applied by `build_urdf.py`:

```python
AXES = {
    "shoulder_lift": "0 0 1",   # was 0 0 -1
    "wrist_roll":    "0 0 -1",  # was 0 0 1
}
```

The tip link sits 70 mm along the +y axis of `left_Fixed_Jaw`, which is the gripper's roll axis and points toward the fingertips:

```xml
<link name="gripper_tip" />
<joint name="gripper_tip_joint" type="fixed">
  <parent link="left_Fixed_Jaw" />
  <child link="gripper_tip" />
  <origin xyz="0 0.07 0" rpy="0 0 0" />
</joint>
```

The IK URDF is generated, so rebuild it after every URDF edit. It went stale once, because it was made before the second calibration:

```bash
python patch_limits.py   # calibration -> limits in am-arm200.urdf
python build_urdf.py     # axes + tip link, then regenerate am-arm200-ik.urdf
```

**How LeRobot's IK uses the URDF.** `src/lerobot/model/kinematics.py` defines `RobotKinematics(urdf_path, target_frame_name, joint_names)`, built on `placo`:

- `forward_kinematics(joint_pos_deg)` returns a 4x4 pose of the target frame.
- `inverse_kinematics(current_joint_pos, desired_ee_pose, position_weight=1.0, orientation_weight=0.01)` returns joint angles in degrees. The default orientation weight is small and will be raised to follow the controller's rotation.
- This project uses `urdf_path="assets/am_arm200/am-arm200-ik.urdf"`, `target_frame_name="gripper_tip"`, and the six arm joints as `joint_names`. The gripper is left out, since the trigger drives it.
- Run scripts from the repo root. `placo` treats a path it cannot find as a directory and reports a misleading `.../robot.urdf does not exist` error.

LeRobot also ships `robot_kinematic_processor.py` with `EEReferenceAndDelta`, `EEBoundsAndSafety`, `InverseKinematicsEEToJoints` and `GripperVelocityToJoint`. These have been identified by name but not read or used yet.

### Step 7: Alignment check (URDF vs real arm)

After two axis flips and the tip link, all six arm joints and the zero pose match the real arm. An unverified URDF makes the IK aim wrong even when the code is right, so the model was checked in two ways, both with torque off and the arm supported by hand.

#### 7a. Link lengths

`fk_monitor.py` prints the live joint angles and the forward-kinematics position of the wrist point. The arm was held in two poses, and the model's displacement was compared with a ruler measurement of how far the real wrist moved:

```bash
python fk_monitor.py
```

| Pose | x (mm) | y (mm) | z (mm) |
| --- | ---: | ---: | ---: |
| A: folded rest | -9.7 | 65.3 | 56.3 |
| B: forearm raised | -10.7 | -27.2 | 269.9 |

```math
d = \sqrt{\Delta x^2 + \Delta y^2 + \Delta z^2} = \sqrt{(-1.0)^2 + (-92.5)^2 + (213.6)^2} \approx 232.8\ \text{mm}
```

The ruler distance agreed with the model. (It was reported as matching; the exact number was not recorded.) This validates the link lengths of the pitch joints in one plane. Comparing displacements avoids needing to know where the URDF origin sits.

#### 7b. Live skeleton: zero pose and joint directions

`align_check.py` draws the URDF's forward-kinematics skeleton live, in side and top views, from the real joint angles while the arm is moved by hand. It also draws a red, green and blue triad for the tip frame:

```bash
python align_check.py
```

![align_check.py live skeleton: side and top views with the tip triad](../images/align_check_live_skeleton.png)

*Example `align_check.py` window. The title shows the six live joint angles in degrees, in joint order (the labels are truncated in the plot): about -2.2, -31.0, 14.2, -14.2, 8.1 and 4.5. Left: side view (y against z, in mm). Right: top view (x against y). The red, green and blue lines are the tip frame axes; green is the gripper pointing axis.*

| Check | Result |
| --- | --- |
| Zero pose (all joints about 0 degrees) | Matches the real arm, so the URDF zero is LeRobot's calibrated midpoint |
| `shoulder_pan` | Matches (both turn clockwise from above when increasing) |
| `shoulder_lift` | Mirrored, so the URDF axis was flipped |
| `elbow_flex` | Matches (also confirmed the viewing side was right) |
| `wrist_flex` | Matches |
| `wrist_yaw` | Matches |
| `wrist_roll` | Mirrored, so the URDF axis was flipped |
| Gripper pointing axis | Green, the local y of `left_Fixed_Jaw`: the axis that stays still when the wrist rolls |
| Tip frame | 70 mm along +y lands at the midpoint between the fingertips |

Not checked: the gripper jaw joint (driven directly by the trigger, not by IK) and workspace accuracy beyond the tested motions.

### Step 8: Physical leader teleoperation and demonstration recording

- [Recordings](recordings/README.md) contains every saved pilot and the accepted training dataset.
- [Setup and operating instructions](scripts/README.md) covers the Mac recorder, calibrations, joint mapping, diagnostics and replay.
- [Leader calibration](calibrations/my_leader.json) and [follower calibration](calibrations/am200_follower.json) are specific to the trial hardware.

### Earlier Step 8 plan for the Quest prototype

These headings track the earlier controller approach.

#### 8.1 Choose and set up the teleoperation software

#### 8.2 Connect the Quest to the Mac

#### 8.3 Connect and check the arm

#### 8.4 Adapt the robot model and interface

#### 8.5 Map the controller to the arm

#### 8.6 Calculate and limit joint commands

#### 8.7 Test without moving the arm

#### 8.8 Test on the physical arm

#### 8.9 Integrate demonstration recording

#### 8.10 Record a pilot, then demonstrations

### Step 9: Check the demonstration dataset

After completing Step 8, review the recorded episodes before training.

1. Inspect several episodes, including the first and last. Confirm the camera shows the workspace and the recorded joint positions, gripper and actions match the movement.
2. Check frame rate, timestamps, episode lengths and task label. Remove or re-record interrupted or failed demonstrations. Keep about 50 successful demonstrations as planned in Step 8.
3. Record the dataset ID, local path, camera configuration, joint order, units and LeRobot version. Hold out whole episodes for validation if the installed training version supports it.
4. Open the dataset with the installed LeRobot viewer. The upstream guide uses the following command. Check `lerobot-dataset-viz --help` for local dataset options.

```bash
lerobot-dataset-viz --repo-id <HF_USER>/<DATASET_NAME> \
  --episode-index 0 --display-compressed-images
```

### Cloud GPU selection

All ACT training and pi_0 and GR00T post-training and fine-tuning run on [AutoDL](https://autodl.com/home). Recording stays on the robot-connected Mac. Inference location is determined separately during evaluation.

| Workload | Starting AutoDL instance | Notes |
| --- | --- | --- |
| Trials 1, 2 and 3 ACT | 1× RTX 4090, 24 GB | Start with one GPU and monitor VRAM for the actual batch size and camera setup. |
| Trial 4 pi_0 LoRA | 1× RTX 4090, 24 GB | openpi lists more than 22.5 GB VRAM. This leaves little headroom, so reduce batch size if necessary or use an 80 GB GPU. |
| Trial 4 GR00T N1.7 | 1× A100, 80 GB | NVIDIA lists 40 GB+ for default fine-tuning. 80 GB provides additional headroom for this robot's camera and action configuration. |
| pi_0 full fine-tuning | 1× A100, 80 GB | Use if full fine-tuning is chosen. openpi lists more than 70 GB VRAM. |

Choose an available pay-as-you-go instance for the run, review the current GPU, storage and networking charges on AutoDL, and retain datasets and checkpoints in persistent storage. GPU availability, price and required memory depend on the instance and training settings. Validate with a short run before committing to a longer session.

Sources: [openpi hardware requirements](https://github.com/Physical-Intelligence/openpi), [NVIDIA GR00T hardware recommendations](https://github.com/NVIDIA/Isaac-GR00T/blob/main/getting_started/hardware_recommendation.md), [AutoDL billing documentation](https://autodl.com/docs/price/).

### Step 10: Train ACT

1. Rent an AutoDL cloud GPU instance with the same `lerobot_alohamini` fork and dependencies. Record the Git revision and package versions. Transfer the complete dataset or make it accessible through its Hugging Face dataset ID.
2. Verify the dataset opens and the image fields, joint order and action dimensions match the recorded configuration. Check `lerobot-train --help` for the local dataset path option supported by the installed version.
3. Replace the example IDs with your own and start ACT training using the command from the AM-ARM200 guide.

```bash
lerobot-train \
  --dataset.repo_id=<HF_USER>/<DATASET_NAME> \
  --policy.type=act \
  --output_dir=outputs/train/act_micronarm \
  --job_name=act_micronarm \
  --policy.device=cuda \
  --wandb.enable=false \
  --policy.repo_id=<HF_USER>/<POLICY_NAME> \
  --dataset.video_backend=pyav
```

4. Monitor the training log and validation loss if configured. Record the dataset version, settings and checkpoint step. Copy the complete `pretrained_model` checkpoint directory to the Mac, along with its training configuration.

### Step 11: Evaluate ACT on the arm

1. Connect the calibrated follower and the same camera setup used for recording. Confirm the current serial port, starting pose and workspace. Define success as picking up the red object and placing it inside the box.
2. Check `lerobot-rollout --help`, then replace the port, checkpoint path and task description in the AM-ARM200 guide's command. Confirm that the installed version supports the Mac's available inference device.

```bash
lerobot-rollout \
  --strategy.type=base \
  --robot.type=so101_follower \
  --robot.port=<MAC_SERIAL_PORT> \
  --robot.id=my_follower \
  --robot.arm_profile=am-follower-6dof \
  --policy.path=<PATH_TO_CHECKPOINT>/pretrained_model \
  --task="<SAME_TASK_DESCRIPTION>"
```

3. Clear the workspace and keep the power cutoff accessible. Watch the first rollout and stop it if the motion or camera input is incorrect.
4. Run about 20 attempts, resetting the scene each time. Record the checkpoint, starting conditions, success or failure and failure mode. Calculate success rate as successful attempts divided by attempts.
5. Review failures, collect more demonstrations for difficult cases, retrain and repeat the same evaluation. Record the dataset, checkpoint and results to complete Trial 1.

Dataset review is in progress. Training and rollout commands follow the [AM-ARM200 guide](https://github.com/liyiteng/lerobot_alohamini/blob/main/docs/alohamini/am-arm200.md).

## Gotchas

The two that cost the most time were the stale IK URDF and the narrow lift and elbow ranges.

- **Rebuild the IK URDF after every edit** with `python build_urdf.py`. A stale copy silently keeps old limits.
- **Run scripts from the repo root.** A relative URDF path from a subfolder gives a misleading `robot.urdf does not exist` error.
- **Quote glob patterns in zsh**, for example `--include="*.py"`, or zsh reports `no matches found`.
- **Power-cycle the arm after calibration.**
- **Narrow lift and elbow ranges.** Two calibrations gave `shoulder_lift` about plus or minus 31 to 36 degrees and `elbow_flex` about plus or minus 42 degrees, and the rest pose read slightly outside the first recorded range. These may be undersampled sweeps or real limits. If the IK later refuses poses the arm can clearly reach, redo the sweep with live feedback and rerun `patch_limits.py`.
- **Limits are symmetric about the midpoint** in the URDF. That is correct only because the zero pose matches the calibrated midpoint, which the alignment check verified.
- **macOS camera IDs** include the built-in camera and any nearby iPhone. Check the saved test frames to see which is which.
- **Torque.** Connecting a follower turns torque on. Scripts that call `robot.bus.disable_torque()` leave the arm limp, so support it by hand.
- **The calibration file lives outside the repo**, under `~/.cache/huggingface/`. Back it up before reinstalling.
- **Do not commit** `quest_teleop/*.pem`.
- **Unconfirmed:** whether the URDF is the standard AM-ARM200 or the Pro. If it is the Pro, use the `am-follower-6dof-hd` arm profile and rerun the alignment check.

## References

- Software fork: [liyiteng/lerobot_alohamini](https://github.com/liyiteng/lerobot_alohamini), see `docs/alohamini/install.md` and `docs/alohamini/am-arm200.md`
- Arm hardware: [liyiteng/AM-ARM](https://github.com/liyiteng/AM-ARM)
- Upstream: [huggingface/lerobot](https://github.com/huggingface/lerobot)
- Code used here: `src/lerobot/model/kinematics.py` and `src/lerobot/robots/so_follower/` in the fork
