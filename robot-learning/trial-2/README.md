[Robot-learning architecture](../README.md)

# Trial 2 · Two MicronArms with ACT

## Architecture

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
