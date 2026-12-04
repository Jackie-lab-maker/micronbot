# MicronBot · Robot learning architectures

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

[ACT model README](https://github.com/tonyzhaozh/act/blob/main/README.md)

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

[ACT model README](https://github.com/tonyzhaozh/act/blob/main/README.md)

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

[ACT model README](https://github.com/tonyzhaozh/act/blob/main/README.md)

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
