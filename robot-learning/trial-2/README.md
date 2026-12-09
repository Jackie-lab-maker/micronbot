[Robot-learning architecture](../README.md)

# Trial 2 · Two MicronArms with ACT

## Architecture

```mermaid
flowchart LR
    LL["Left physical leader"] -->|"USB"| M["Mac · two-arm teleoperation and recording"]
    RL["Right physical leader"] -->|"USB"| M
    M -->|"USB"| L["Servo adapter · left follower"]
    M -->|"USB"| R["Servo adapter · right follower"]
    C["Trial 1 camera · additional views TBD"] -->|"USB"| M
    M --> D["Two-arm demonstration dataset"]
    D --> G["AutoDL GPU · ACT training"]
    G --> P["ACT checkpoint · robot evaluation"]
```

Trial 2 expands the Mac-based setup to two physical AM-ARM200 leader–follower pairs. Each leader controls the follower on the same side. The leaders use 5 V supplies and the followers use 12 V supplies. All four arms connect to the Mac through USB servo adapters. The task, mounting, USB layout and any additional cameras are still planned.

**Status:** Planned. No two-arm setup, demonstrations or ACT results are recorded yet.

### Planned steps

1. Choose a two-arm task and define success and starting conditions.
2. Connect, power and calibrate each leader and follower independently. Record the serial ports and calibration IDs for the four arms.
3. Establish the mounting and coordinate frames, check each arm model and verify joint names, units and limits.
4. Map each physical leader to its matching follower. Test each pair individually, then test coordinated control and recording.
5. Configure cameras and record a pilot with synchronized images, measured state and commanded actions for both arms.
6. Inspect the pilot and collect demonstrations of the selected task.
7. Train a separate two-arm ACT policy on an AutoDL cloud GPU. Evaluate it and record the dataset, checkpoint and results.
