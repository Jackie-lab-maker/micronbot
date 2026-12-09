[Robot-learning architecture](../README.md)

# Trial 3 · Full MicronBot with ACT

## Architecture

```mermaid
flowchart LR
    D1["Left and right physical leaders"] -->|"USB"| M["Mac · teleoperation client"]
    M <-->|"LAN · commands, state, cameras"| P["Raspberry Pi 5 · robot host"]
    P --> L["Left follower adapter"]
    P --> R["Right follower adapter"]
    P --> B["Mobile base and lift adapter"]
    C["Five cameras · USB layout TBD"] --> P
    M --> D["Full-robot demonstration dataset"]
    D --> G["AutoDL GPU · ACT training"]
    G --> E["ACT checkpoint · robot evaluation"]
```

Trial 3 trains and evaluates a new ACT baseline on the whole robot. The Raspberry Pi 5 hosts the robot-side follower arms, mobile base and five cameras. The Mac reads a pair of physical leader arms over USB and sends commands to the matching followers over the local network. The setup follows `alohamini.md`. Trial 3 is planned and still needs SSH access to the Pi.

**Goal:** use MicronBot to unpack a cardboard box and clear it away, in two tasks:

1. Open the cardboard box with a knife.
2. Transfer the empty box to another empty area.

![Follower arms mounted on an AlohaMini2](https://raw.githubusercontent.com/liyiteng/AlohaMini/59f024b6005b8516005150b98a3f6daa5d04d851/AlohaMini2/docs/media/assembly/follower-arms-mounted.jpg)

*Reference assembly photo from [Li Yiteng and Wu Zhiyong's AlohaMini project](https://github.com/liyiteng/AlohaMini). MicronBot's exact build and camera layout are still being documented.*

### Architecture

The Pi 5 hosts the follower arms, base and cameras. The Mac hosts the physical leader arms and connects to the Pi over the network.

```mermaid
flowchart LR
    D1["Left and right physical leaders"] -- "USB" --> M["Mac<br/>LeRobot PC client"]
    M -- "TCP 5555 to 5557<br/>commands, state, camera stream" --> P["Raspberry Pi 5<br/>(host)"]
    P -- "USB" --> L["Servo adapter + left follower"]
    P -- "USB" --> R["Servo adapter + right follower"]
    P -- "USB" --> B["Servo adapter + mobile base"]
    P -- "USB (layout to confirm)" --> C["5 cameras"]
```

The Mac sends joint commands to the Pi host and receives state and camera frames back over TCP 5556 and 5557. The leader calibration and left–right input mapping stay on the Mac.

### Hardware and the alohamini.md workflow

The Pi 5 hosts the robot-side devices. The Mac connects to the leader arms over USB and to the Pi over the network.

- Raspberry Pi 5, with the RAM size not yet confirmed
- Three servo adapters (left arm, right arm, mobile base) and five cameras (one on each arm, one on the lifter chest, two on the head). That is more USB devices than the Pi's four ports, so the port and camera layout still needs to be confirmed. The doc says each camera needs its own USB port, not a shared hub.
- 12 V supply for the servos, and a separate power supply for the Pi
- Mac as the PC client, with two physical AM-ARM200 leader arms, USB servo adapters and 5 V supplies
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

On the Mac, use `calibrate_bi.py` with the `am-leader-6dof` profile for the paired leader arms. Then use `teleoperate_bi.py` and `record_bi.py` with the AlohaMini host. Follow the [two-arm workflow](https://github.com/liyiteng/lerobot_alohamini/blob/main/docs/alohamini/alohamini.md) for the left and right leader port configuration.

### What changes from Trial 2

Assess which teleoperation and URDF components from Trials 1 and 2 can be reused. Compatibility with the full-robot host remains to be verified.

**Carries over**

- The physical leader calibration and direct joint control tested in Trial 1 and planned for Trial 2
- Joint direction and left–right mapping checks
- The URDF, `build_urdf.py`, `patch_limits.py` and the `gripper_tip` frame
- The LeRobot workflow for recording and evaluation on the Mac and training on an AutoDL cloud GPU

**Changes**

- **The robot object.** Instead of `SOFollower` over USB, the Mac uses the AlohaMini client over the network. The client class has not been read yet.
- **Units and names.** The AlohaMini config defaults to `use_degrees = False`, and its joint names may be prefixed with left and right. Verify that leader actions and follower states use the same representation before recording.
- **Calibration** is redone on the Pi with the AlohaMini calibration script, so the Trial 1 calibration file does not carry over.
- **Alignment** must be rechecked on this path, since the zero pose and joint directions can differ.
- **Two arms.** Map the left leader to the left follower and the right leader to the right follower. Mirror the left URDF if a right-arm model is needed for alignment checks.
- **Cameras** come from the Pi's camera stream, not directly from the Mac.

A joint-reading and command interface is a proposed integration approach. Its implementation and compatibility with the full-robot client remain to be verified.

### Moving the base in Trial 3

Start with teleoperation and evaluate the other two base control options in order.

```mermaid
flowchart LR
    A["1 Teleoperate base<br/>keyboard<br/>policy: arms, lift"] --> B["2 Policy-driven<br/>short fixed moves<br/>clear area only"]
    B --> C["3 Marker nav<br/>AprilTag per station<br/>no map needed"]
```

1. **Teleoperate the base.** Drive the base with the keyboard supported by LeRobot. The policy handles the arms and lift. Start here.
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

7. **Connect and calibrate both physical leader arms on the Mac.** Verify that each leader maps to the matching follower and test both pairs through the AlohaMini client.
8. **Record full-robot demonstrations** with the physical leader arms and `record_bi.py`. Keep camera views, joint states and action definitions consistent, and label each task in language for Trial 4.
9. **Train ACT on the full-robot dataset** on an AutoDL cloud GPU. Evaluate the checkpoint on about 20 runs and record the setup and success criteria for Trial 4.
