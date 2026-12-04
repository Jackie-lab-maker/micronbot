# Trial 2 · Full micronbot with ACT

**Status:** Planned. Raspberry Pi SSH access is the first blocker.

## Objective

Establish a separate full-robot ACT baseline for cardboard-box opening and empty-box transfer in a controlled workspace. Reuse the dataset and evaluation protocol in Trial 3 for pi_0 and GR00T.

## Documentation

- [Action Chunking with Transformers — theory, paper figures and implementation](../ACT/README.md)
- [Robot-learning project plan](../README.md)
- [LeRobot ACT documentation](https://huggingface.co/docs/lerobot/act)
- [Original ACT paper](https://arxiv.org/abs/2304.13705)

## Planned workflow

1. Establish SSH access, install the pinned software environment and verify the host/client link.
2. Confirm serial buses, camera layout, calibration, action units and right-arm URDF alignment.
3. Integrate Quest teleoperation and validate the recording pipeline.
4. Collect and inspect full-robot demonstrations; hold out whole episodes for validation.
5. Train a separate ACT baseline on AutoDL, starting with an RTX 4090 (24 GB).
6. Evaluate approximately 20 attempts per checkpoint with consistent start conditions and task success criteria. Record failures and checkpoint/dataset versions.

No full-robot training or evaluation results are reported yet. See the parent README for implementation details and open issues.
