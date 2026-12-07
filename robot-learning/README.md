# MicronBot · Robot learning architectures

| Trial | Robot | Model | State |
| --- | --- | --- | --- |
| [1 · MicronArm](trial-1/README.md) | One arm and camera | ACT on AutoDL | Arm, camera and URDF verified. Teleoperation and training pending. |
| [2 · Two MicronArms](trial-2/README.md) | Two AM-ARM200 arms connected to the Mac, using the Trial 1 setup | ACT on AutoDL | Planned. Two-arm integration and task pending. |
| [3 · Full MicronBot](trial-3/README.md) | Two arms, cameras, lift and mobile base | ACT on AutoDL | Planned. Pi SSH access is the first blocker. |
| [4 · Full MicronBot](trial-4/README.md) | Same full robot as Trial 3 | Fine-tune pi_0 and GR00T on AutoDL | Planned after Trial 3. |

## Trial 1 · One MicronArm with ACT

### Architecture

```mermaid
flowchart LR
    Q["Quest 3 controllers"] --> M["Mac · teleoperation and recording"]
    M -->|"USB"| A["Servo adapter · MicronArm"]
    C["Camera"] -->|"USB"| M
    M --> D["Demonstration dataset"]
    D --> G["AutoDL GPU · ACT training"]
    G --> P["ACT checkpoint · robot evaluation"]
```

[ACT model README](ACT/README.md)

## Trial 2 · Two MicronArms with ACT

### Architecture

```mermaid
flowchart LR
    Q["Quest 3 controllers"] --> M["Mac · two-arm teleoperation and recording"]
    M -->|"USB"| L["Servo adapter · left MicronArm"]
    M -->|"USB"| R["Servo adapter · right MicronArm"]
    C["Trial 1 camera · additional views TBD"] -->|"USB"| M
    M --> D["Two-arm demonstration dataset"]
    D --> G["AutoDL GPU · ACT training"]
    G --> P["ACT checkpoint · robot evaluation"]
```

[ACT model README](ACT/README.md)

## Trial 3 · Full MicronBot with ACT

### Architecture

```mermaid
flowchart LR
    Q["Quest 3 controllers"] --> M["Mac · teleoperation client"]
    M <-->|"LAN · commands, state, cameras"| P["Raspberry Pi 5 · robot host"]
    P --> L["Left arm adapter"]
    P --> R["Right arm adapter"]
    P --> B["Mobile base and lift adapter"]
    C["Five cameras · USB layout TBD"] --> P
    M --> D["Full-robot demonstration dataset"]
    D --> G["AutoDL GPU · ACT training"]
    G --> E["ACT checkpoint · robot evaluation"]
```

[ACT model README](ACT/README.md)

## Trial 4 · Full MicronBot with pi_0 and GR00T

### Architecture

```mermaid
flowchart LR
    D["Trial 3 full-robot demonstrations"] --> P["AutoDL GPU · pi_0 fine-tuning"]
    D --> G["AutoDL GPU · GR00T fine-tuning"]
    P --> E["Evaluate on full MicronBot"]
    G --> E
    A["Trial 3 ACT baseline"] --> E
```

[pi_0 model README](https://github.com/Physical-Intelligence/openpi/blob/main/README.md) · [GR00T model README](https://github.com/NVIDIA/Isaac-GR00T/blob/main/README.md)


# Software (LeRobot Integration)


AlohaMini’s LeRobot integration is maintained in a separate repository and this is the general process for post-training using a physical leader arm:


- **lerobot_alohamini:** https://github.com/liyiteng/lerobot_alohamini


For the detail process of each trail done on the micronbot, see //
**trial 1:** [https://github.com/liyiteng/lerobot_alohamini](https://github.com/Jackie-lab-maker/micronbot/tree/main/robot-learning/trial-1)//
**trial 2:** [https://github.com/liyiteng/lerobot_alohamini](https://github.com/Jackie-lab-maker/micronbot/tree/main/robot-learning/trial-2)//
**trial 3:** [https://github.com/liyiteng/lerobot_alohamini](https://github.com/Jackie-lab-maker/micronbot/tree/main/robot-learning/trial-3)//
**trial 4:** [https://github.com/liyiteng/lerobot_alohamini](https://github.com/Jackie-lab-maker/micronbot/tree/main/robot-learning/trial-4)//

## Recommended workflow


Please follow the instructions in `lerobot_alohamini`:


1. Clone and install `lerobot_alohamini`
2. Configure your robot / ports as described there
3. Run teleoperation / data collection / evaluation from that repo
