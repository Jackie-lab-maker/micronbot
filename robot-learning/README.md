# MicronBot: Robot Learning

[Action Chunking with Transformers (ACT) — shared research and implementation reference](ACT/README.md)

Nov 23, 2026 · Jackie

MicronBot adapts the AlohaMini dual-arm mobile robot for assembly and test warehouse work. Quest 3 controllers provide teleoperation for collecting demonstrations.

| Trial | Robot | Model | State |
| --- | --- | --- | --- |
| [1 · MicronArm](trial-1/README.md) | One arm and camera | ACT on AutoDL | Arm, camera and URDF verified. Teleoperation and training pending. |
| [2 · Two MicronArms](trial-2/README.md) | Two AM-ARM200 arms connected to the Mac, using the Trial 1 setup | ACT on AutoDL | Planned. Two-arm integration and task pending. |
| [3 · Full MicronBot](trial-3/README.md) | Two arms, cameras, lift and mobile base | ACT on AutoDL | Planned. Pi SSH access is the first blocker. |
| [4 · Full MicronBot](trial-4/README.md) | Same full robot as Trial 3 | Fine-tune pi_0 and GR00T on AutoDL | Planned after Trial 3. |

## Trial 1 · Single-arm MicronArm with ACT

Trial 1 follows `am-arm200.md`: one follower arm and one camera on the Mac, driven by Quest 3 controllers.


![AM-ARM200 robot arm demonstration](https://raw.githubusercontent.com/liyiteng/AM-ARM/5b03af1ef6c80595bd988e0137cf8e7c35811eb6/am-arm200/media/demo-am200.gif)

*Reference demonstration of the AM-ARM200 from [Li Yiteng and Wu Zhiyong's AM-ARM project](https://github.com/liyiteng/AM-ARM).*


**Goal.** Train and evaluate ACT to pick up a red object and place it in a box with the single arm.

### Status

The arm, camera, calibration and URDF are set up and verified on the Mac. The existing Quest stream is a prototype. The Step 8 teleoperation and recording solution is to be determined. Trial 2 adds a second arm. Trial 3 moves to the full robot on a Raspberry Pi 5.

| Step | Item | State | Note |
| --- | --- | --- | --- |
| 1 | Install LeRobot on the Mac | Done | `lerobot_alohamini` installed |
| 2 | Find the servo adapter port | Done | Recheck if the port changes |
| 3 | Calibrate the follower arm | Done | Lift and elbow ranges look narrow, see Gotchas |
| 4 | Set up the USB camera | Done | 640×480 at 30 fps |
| 5 | Test joint readings, camera and small motion | Done | |
| 6 | Prepare the URDF for IK | Done | Calibration limits, axis corrections and tip frame added |
| 7 | Check URDF alignment against the arm | Done | Zero pose, six joint directions and tip |
| 8 | Quest teleoperation and demonstration recording | Not started | Teleoperation and recording solution to be determined. |
| 9 | Check the demonstration dataset | Not started | Follows recording in Step 8 |
| 10 | Train ACT | Not started | Planned on an AutoDL cloud GPU |
| 11 | Evaluate ACT on the arm | Not started | About 20 attempts per checkpoint, then iterate |

### Architecture

The Mac does the work of both the Raspberry Pi and the PC: it reads the Quest, computes the IK and drives the arm over USB.

```mermaid
flowchart LR
    Q["Quest 3 controllers<br/>WebXR page"] -- "WSS :8443" --> M["Mac<br/>server + retarget + IK"]
    M -- "USB" --> S["Servo adapter<br/>(12 V supply)"]
    S --> A["AM-ARM200<br/>follower arm"]
    C["USB camera"] -- "USB" --> M
```

Solid boxes work and are verified today. The Quest-to-Mac link and the retarget and IK stage are not confirmed or built yet. Trial 2 explores two-arm control. Trial 3 plans to connect the full robot through a Pi 5 host.

### Hardware and software

The setup is one AM-ARM200 follower arm and one USB camera driven from a Mac, with Quest 3 controllers acting as the leader.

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

Copies of all these scripts are in [`scripts/`](scripts/), exactly as run on the Mac.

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

![align_check.py live skeleton: side and top views with the tip triad](images/align_check_live_skeleton.png)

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

### Step 8: Quest 3 teleoperation and demonstration recording

Teleoperation and recording solution to be determined. Detailed instructions will be added later.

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

Steps 9–11 are planned. Training and rollout commands follow the [AM-ARM200 guide](https://github.com/liyiteng/lerobot_alohamini/blob/main/docs/alohamini/am-arm200.md).

## Trial 2 · Two MicronArms with ACT

Trial 2 uses the same Mac-based setup as Trial 1, with a second AM-ARM200 follower arm added. Both arms connect to the Mac through their USB servo adapters and receive 12 V power. The Trial 1 camera and Quest 3 controller approach carry over, with two-arm control and recording to be integrated. The task, mounting, USB port layout and any additional cameras are to be determined.

**Status:** Planned. No two-arm setup, demonstrations or ACT results are recorded yet.

### Planned steps

1. Choose a two-arm task and define success and starting conditions.
2. Connect, power and calibrate each arm independently. Record its serial port and calibration ID.
3. Establish the mounting and coordinate frames, check each arm model and verify joint names, units and limits.
4. Select and adapt a two-arm teleoperation and recording approach. Test each arm individually, then coordinated control.
5. Configure cameras and record a pilot with synchronized images, measured state and commanded actions for both arms.
6. Inspect the pilot and collect demonstrations of the selected task.
7. Train a separate two-arm ACT policy on an AutoDL cloud GPU. Evaluate it and record the dataset, checkpoint and results.

See the [Trial 2 overview](trial-2/README.md).

## Trial 3 · Full MicronBot with ACT

Trial 3 trains and evaluates a new ACT baseline on the whole robot. The Raspberry Pi 5 on the robot connects to three servo adapters (left arm, right arm, mobile base) and five cameras (one on each arm, one on the lifter chest, two on the head), and the Mac controls it as the PC client over SSH and the local network. Quest 3 controllers still act as the fake leader arm. It follows `alohamini.md`. It has not started: the Pi has no SSH access yet.

**Goal:** use MicronBot to unpack a cardboard box and clear it away, in two tasks:

1. Open the cardboard box with a knife.
2. Transfer the empty box to another empty area.

![Follower arms mounted on an AlohaMini2](https://raw.githubusercontent.com/liyiteng/AlohaMini/59f024b6005b8516005150b98a3f6daa5d04d851/AlohaMini2/docs/media/assembly/follower-arms-mounted.jpg)

*Reference assembly photo from [Li Yiteng and Wu Zhiyong's AlohaMini project](https://github.com/liyiteng/AlohaMini). MicronBot's exact build and camera layout are still being documented.*

### Architecture

The Pi 5 owns the arms, base and cameras, and the Mac talks to it over the network.

```mermaid
flowchart LR
    Q["Quest 3 controllers<br/>WebXR page"] -- "WSS :8443" --> M["Mac<br/>server + retarget + IK<br/>(PC client)"]
    M -- "TCP 5555 to 5557<br/>commands, state, camera stream" --> P["Raspberry Pi 5<br/>(host)"]
    P -- "USB" --> L["Servo adapter + left arm"]
    P -- "USB" --> R["Servo adapter + right arm"]
    P -- "USB" --> B["Servo adapter + mobile base"]
    P -- "USB (layout to confirm)" --> C["5 cameras"]
```

The Mac sends joint commands to the Pi host and receives state and camera frames back over TCP 5556 and 5557. The Quest stream and the IK stay on the Mac, as in Trial 1.

### Hardware and the alohamini.md workflow

The Pi 5 owns every robot-side device, and the Mac only needs the network. Per the plan:

- Raspberry Pi 5, with the RAM size not yet confirmed
- Three servo adapters (left arm, right arm, mobile base) and five cameras (one on each arm, one on the lifter chest, two on the head). That is more USB devices than the Pi's four ports, so the port and camera layout still needs to be confirmed. The doc says each camera needs its own USB port, not a shared hub.
- 12 V supply for the servos, and a separate power supply for the Pi
- Mac as the PC client, plus the Quest 3 controllers
- Wi-Fi works, but an Ethernet cable to the router gives lower latency for teleoperation

The workflow in [alohamini.md](https://github.com/liyiteng/lerobot_alohamini/blob/main/docs/alohamini/alohamini.md) sets the serial ports in `src/lerobot/robots/alohamini/config_alohamini.py` on the Pi:

```python
@dataclass
class AlohaMiniConfig(RobotConfig):
    left_port:  str = "/dev/ttyACM0"   # replace with your left-bus port
    right_port: str = "/dev/ttyACM1"   # replace with your right-bus port
```

Camera indices are set in the same file after running `lerobot-find-cameras`. `alohamini2` is the AM-ARM 6-DoF follower with an 18-dim state. Calibrate the followers, then start the host, both on the Pi:

```bash
python -m lerobot.robots.alohamini.alohamini_calibrate --robot_model alohamini2
python -m lerobot.robots.alohamini.alohamini_host --robot_model alohamini2
```

Add `--camera-stream` to the host command to expose the camera stream on TCP 5557. State requests use TCP 5556. The host gives control to the first command client and stops motion if that client sends nothing for 1 second by default.

On the Mac, the doc's scripts reach the host with `--robot.remote_ip <Pi_IP>`:

```bash
python examples/alohamini/replay_bi.py \
  --dataset.repo_id $HF_USER/am2_bi_test \
  --dataset.episode 0 \
  --robot.remote_ip <Pi_IP> \
  --robot.robot_model alohamini2
```

The doc's `teleoperate_bi.py` and `record_bi.py` require a leader arm, so they cannot be used with the Quest. Our own Quest client will talk to the host the same way.

### What changes from Trial 2

Assess which teleoperation and URDF components from Trials 1 and 2 can be reused. Compatibility with the full-robot host remains to be verified.

**Carries over**

- The Quest controller stream and teleoperation solution selected in Step 8
- The clutch retargeting math and the `RobotKinematics` IK with `placo`
- The URDF, `build_urdf.py`, `patch_limits.py` and the `gripper_tip` frame
- The LeRobot workflow for recording and evaluation on the Mac and training on an AutoDL cloud GPU

**Changes**

- **The robot object.** Instead of `SOFollower` over USB, the Mac uses the AlohaMini client over the network. The client class has not been read yet.
- **Units and names.** The AlohaMini config defaults to `use_degrees = False`, and its joint names may be prefixed with left and right. The IK needs degrees.
- **Calibration** is redone on the Pi with the AlohaMini calibration script, so the Trial 1 calibration file does not carry over.
- **Alignment** must be rechecked on this path, since the zero pose and joint directions can differ.
- **Two arms.** The URDF is the left arm. The right arm needs a mirrored URDF, and each controller maps to its own arm.
- **Cameras** come from the Pi's camera stream, not directly from the Mac.

A joint-reading and command interface is a proposed integration approach. Its implementation and compatibility with the full-robot client remain to be verified.

### Moving the base in Trial 3

Start with teleoperation and evaluate the other two base control options in order.

```mermaid
flowchart LR
    A["1 Teleoperate<br/>keyboard or Quest<br/>policy: arms, lift"] --> B["2 Policy-driven<br/>short fixed moves<br/>clear area only"]
    B --> C["3 Marker nav<br/>AprilTag per station<br/>no map needed"]
```

1. **Teleoperate the base.** Drive with the keyboard (supported by the repo) or the Quest joystick. The policy handles the arms and lift. Start here.
2. **Policy-driven base.** The action space includes base velocity (x.vel, y.vel, theta.vel), so demos that include driving let ACT reproduce short, repeatable moves, such as a fixed path between two stations. There is no obstacle awareness, so use it only in a clear, controlled area.
3. **Marker-based navigation.** Put an AprilTag at each station. The robot sees the tag with its normal camera and drives toward it. This needs no map and also gives the repeatable docking pose the policy needs.

### Planned steps

The first blocker is getting SSH access to the Pi. None of these steps has been run yet, and the Pi's RAM size is not confirmed.

1. **Flash the Pi** with Raspberry Pi OS (64-bit) using Raspberry Pi Imager. In its settings, set a hostname, username, password and Wi-Fi (the same network as the Mac), and enable SSH.

   ```bash
   brew install --cask raspberry-pi-imager
   ```

2. **SSH in from the Mac.** If the `.local` name does not resolve, use the IP from the router's device list.

   ```bash
   ssh <username>@micronbot.local
   ```

3. **Install the same environment on the Pi**, using the Linux ARM64 Miniforge installer, then the same clone, environment and `pip` steps as Trial 1, Step 1. Add the Pi user to the serial group and reboot.

   ```bash
   wget "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-aarch64.sh"
   bash Miniforge3-Linux-aarch64.sh
   sudo usermod -a -G dialout $USER
   sudo reboot
   ```

   The `[all]` install is heavy for a Pi with little RAM. If it struggles, install a smaller set of packages.

4. **Find both servo ports and the camera indices** on the Pi, then edit `config_alohamini.py`.

   ```bash
   lerobot-find-port
   ls /dev/ttyACM*
   lerobot-find-cameras
   ```

5. **Calibrate both followers on the Pi** and power-cycle the arms.

   ```bash
   python -m lerobot.robots.alohamini.alohamini_calibrate --robot_model alohamini2
   ```

6. **Start the host on the Pi** and check the link from the Mac.

   ```bash
   python -m lerobot.robots.alohamini.alohamini_host --robot_model alohamini2 --camera-stream
   ```

7. **Rerun the alignment check** on the new robot object, then port the Quest control loop to it through `ArmInterface`.
8. **Record full-robot demonstrations** with the Quest teleoperator in LeRobot format. Keep camera views, joint states and action definitions consistent, and label each task in language for Trial 4.
9. **Train ACT on the full-robot dataset** on an AutoDL cloud GPU. Evaluate the checkpoint on about 20 runs and record the setup and success criteria for Trial 4.

## Trial 4 · Full MicronBot with pi_0 and GR00T

After Trial 3 establishes the full-robot ACT baseline, fine-tune pretrained pi_0 and GR00T on AutoDL cloud GPUs using the same full-robot demonstrations. Use the same hardware, tasks and evaluation protocol to compare both models with ACT.

```mermaid
flowchart LR
    R["Trial 3 dataset<br/>full-robot demonstrations"] --> P["Fine-tune pi_0"]
    R --> G["Fine-tune GR00T"]
    A["Trial 3 ACT baseline"] --> E["Compare on the same tasks<br/>about 20 runs per policy"]
    P --> E
    G --> E
```

| Model | Role | What it is | Fine-tune hardware |
| --- | --- | --- | --- |
| ACT | Baseline, trained from scratch | Small policy in LeRobot, action chunking with a CVAE | AutoDL: 1× RTX 4090, 24 GB |
| pi_0 | Trial 4 pretrained model | 3B-parameter flow-matching vision-language-action model from Physical Intelligence, via [openpi](https://github.com/Physical-Intelligence/openpi) or LeRobot's [pi0](https://huggingface.co/docs/lerobot/pi0) | AutoDL: 1× RTX 4090, 24 GB for LoRA; A100 80 GB for full fine-tuning |
| GR00T N1.7 | Trial 4 pretrained model | 3B-parameter open vision-language-action model from NVIDIA, with a Cosmos-Reason2-2B backbone and a diffusion transformer action head ([Isaac-GR00T](https://github.com/NVIDIA/Isaac-GR00T)) | AutoDL: 1× A100, 80 GB for fine-tuning; inference needs 16 GB+ |

### Steps

1. **Reuse the full-robot dataset and ACT baseline from Trial 3.** Keep the camera views, joint states, action definitions and task labels consistent across both fine-tuning runs.
2. **Fine-tune pi_0.** On AutoDL, start with LoRA on one RTX 4090 (24 GB) using the LeRobot or openpi training path with our dataset. Monitor memory and reduce batch size if needed.
3. **Fine-tune GR00T on an AutoDL GPU.** Its data is a variant of the LeRobot v2 layout with an extra `meta/modality.json`, and `convert_v3_to_v2.py` converts LeRobot v3 data. Register the robot with the `NEW_EMBODIMENT` tag and a modality config, using `examples/SO100/so100_config.py` as the closest example. The base model needs gated Hugging Face access to `nvidia/Cosmos-Reason2-2B`. The repo's single-GPU example:

   ```bash
   CUDA_VISIBLE_DEVICES=0 uv run python \
       gr00t/experiment/launch_finetune.py \
       --base-model-path nvidia/GR00T-N1.7-3B \
       --dataset-path <our_dataset> \
       --embodiment-tag NEW_EMBODIMENT \
       --modality-config-path <our_modality_config>.py \
       --num-gpus 1 --output-dir <output_dir> \
       --max-steps 2000 --global-batch-size 32
   ```
4. **Compare pi_0 and GR00T with the Trial 3 ACT baseline.** Run about 20 evaluations per policy using the same tasks, starting conditions and success criteria. Log failures for the next round of data collection.

### Open questions

- How pi_0 and GR00T handle the full robot’s action space and camera inputs.
- Where inference runs: a cloud GPU server, or a local GPU machine with the Mac as the client.

Sources: [openpi README](https://github.com/Physical-Intelligence/openpi), [LeRobot pi0 docs](https://huggingface.co/docs/lerobot/pi0), [Isaac-GR00T README](https://github.com/NVIDIA/Isaac-GR00T).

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
