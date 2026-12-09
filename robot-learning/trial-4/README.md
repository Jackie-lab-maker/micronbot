[Robot-learning architecture](../README.md)

# Trial 4 · Full MicronBot with pi_0 and GR00T

## Architecture

```mermaid
flowchart LR
    D["Trial 3 demonstrations<br/>physical leader and follower arms"] --> P["AutoDL GPU · pi_0 fine-tuning"]
    D --> G["AutoDL GPU · GR00T fine-tuning"]
    P --> E["Evaluate on full MicronBot"]
    G --> E
    A["Trial 3 ACT baseline"] --> E
```

After Trial 3 establishes the full-robot ACT baseline, fine-tune pretrained pi_0 and GR00T on AutoDL cloud GPUs using the same full-robot demonstrations collected with the physical leader and follower arms. Use the same hardware, tasks and evaluation protocol to compare both models with ACT.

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
