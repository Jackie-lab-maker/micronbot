# Action Chunking with Transformers (ACT)

[Robot-learning overview](../README.md) · [Trial 2](../trial-2/README.md) · [Trial 3](../trial-3/README.md) · [Trial 4](../trial-4/README.md) · [Original paper (PDF)](https://arxiv.org/pdf/2304.13705) · [LeRobot implementation guide](https://huggingface.co/docs/lerobot/act) · [Project website](https://tonyzhaozh.github.io/aloha/)

**Reference:** Zhao, T. Z., Kumar, V., Levine, S., & Finn, C. (2023). *Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware*. arXiv:2304.13705. [Local reference copy, v1](references/2304.13705.pdf).

The figures below are excerpts from the supplied v1 paper, credited to its authors. Confirm redistribution rights before uploading the PDF or figure images to a public repository. Published ALOHA experiments are not micronbot results.

## 1. Motivation and hardware context

ACT is a supervised imitation-learning policy designed for precise manipulation. It predicts a sequence of continuous robot commands from visual and joint-state observations, addressing error accumulation and variability between human demonstrations.

![ALOHA hardware and example tasks](figures/fig-01-aloha.png)

*Figure 1, Zhao et al. (2023), p. 1: original ALOHA teleoperation platform and task examples.*

## 2. Observation and action representation

Let $o_t$ be the current observation, including RGB images and measured joint positions. Let $a_t$ be the operator's commanded action. Record commanded actions separately from measured states; their difference matters when position controllers track targets.

The paper uses four RGB views and 14 joint targets. For micronbot, validate the actual state/action schema rather than copying those dimensions: the full platform has two arms, a lift, and three base velocity channels, with five camera views planned.

## 3. Action chunking and temporal ensembling

Instead of predicting a single action, ACT predicts a chunk of length $k$:

$$
\hat{A}_t = (\hat{a}_{t|t},\ldots,\hat{a}_{t+k-1|t})
$$

For nonoverlapping execution, the number of policy queries over a trajectory of length $T$ is approximately $T/k$. Larger chunks can reduce error accumulation but also delay reactions to disturbances.

![Chunking and temporal ensemble](figures/fig-05-temporal-ensemble.png)

*Figure 5, p. 4: nonoverlapping chunks versus overlapping predictions.*

Temporal ensembling queries the policy at each step and combines predictions for the **same** execution time. With predictions indexed from oldest to newest:

$$
w_i = e^{-mi},\qquad a_t=\frac{\sum_i w_i\hat a_{t|i}}{\sum_i w_i}
$$

In the paper's convention, a smaller $m$ gives newer predictions more relative weight. This is not a moving average of consecutive execution times.

## 4. Model architecture

![ACT architecture](figures/fig-04-act-architecture.png)

*Figure 4, p. 4: training-only latent encoder (left) and observation-conditioned policy (right).*

The policy combines ResNet-18 image features, joint state and a latent style vector in a transformer encoder. A decoder uses cross-attention to generate the action sequence. The original four-camera configuration has 1,202 tokens of width 512 after visual and state/latent embeddings; the output is $k\times14$.

### Conditional variational autoencoder (CVAE)

During training, the latent encoder receives the current joint state and demonstrated future actions. Its Gaussian posterior is regularized toward a unit normal prior. The implementation described in Section IV-C uses L1 reconstruction (Algorithm 1 lists MSE; this discrepancy is explicit in the paper).

$$
z=\mu_\phi+\sigma_\phi\odot\epsilon,\qquad\epsilon\sim\mathcal N(0,I)
$$

$$
\mathcal L=\|\hat A_t-A_t\|_1+\beta D_{\mathrm{KL}}\bigl(q_\phi(z\mid A_t,q_t)\parallel\mathcal N(0,I)\bigr)
$$

At inference the training-only latent encoder is discarded and $z=0$ is used. The deployed policy still includes its visual transformer encoder and action decoder.

![Detailed ACT training and inference architecture](figures/fig-11-detailed-architecture.png)

*Figure 11, p. 17: dataset sampling, latent estimation, prediction and test-time policy.*

## 5. Original experimental results

![Real-world manipulation tasks](figures/fig-06-real-world-tasks.png)

*Figure 6, p. 7: six real-world tasks.*

![Simulated manipulation tasks](figures/fig-07-simulation-tasks.png)

*Figure 7, p. 8: cube transfer and bimanual insertion.*

Final task success reported in Tables I–II (25 real-world evaluations per task, one seed):

| Task | ACT | Best reported comparator final success |
|---|---:|---:|
| Slide Ziploc | 88% | 0% |
| Slot Battery | 96% | 0% |
| Open Cup | 84% | 0% |
| Thread Velcro | 20% | 0% |
| Prep Tape | 64% | 0% |
| Put On Shoe | 92% | 0% |

![ACT ablation studies](figures/fig-08-ablation-studies.png)

*Figure 8, p. 10: chunk length, temporal ensembling, CVAE training and teleoperation frequency.*

The ablations show the importance of chunk length and latent training on human data. In the simulated aggregate, removing the CVAE reduced human-data success from 35.3% to 2%. The limited success on Thread Velcro illustrates that perception and precision remain bottlenecks.

## 6. LeRobot implementation

ACT is included in the standard LeRobot installation. Use the project's pinned `lerobot_alohamini` environment; check `lerobot-train --help` and `lerobot-rollout --help` because the fork may differ from current upstream documentation.

### Reference hyperparameters (paper, Table III)

| Parameter | Original configuration |
|---|---:|
| Learning rate | $10^{-5}$ |
| Batch size | 8 |
| Encoder / decoder layers | 4 / 7 |
| Hidden / feedforward dimension | 512 / 3200 |
| Attention heads | 8 |
| Chunk size | 100 |
| KL weight | 10 |
| Dropout | 0.1 |

These are paper settings, not validated micronbot settings. Choose chunk duration based on the measured control rate; $k=100$ at 50 Hz corresponds to 2 seconds. Start with the installed policy defaults and record any changes.

### Training on AutoDL

Use a CUDA environment on one RTX 4090 (24 GB) initially. Verify dataset integrity, joint order, action units, camera fields, episode boundaries and timestamps. Example adapted from the official LeRobot guide; replace placeholders and validate flags against the installed fork:

```bash
lerobot-train \
  --dataset.repo_id=<HF_USER>/<FULL_ROBOT_DATASET> \
  --policy.type=act \
  --output_dir=outputs/train/act_micronbot \
  --job_name=act_micronbot \
  --policy.device=cuda \
  --policy.repo_id=<HF_USER>/<ACT_POLICY>
```

The upstream guide uses `lerobot-rollout` for evaluation. Its single-arm example is not a drop-in command for micronbot; use the full-robot AlohaMini client and verify supported rollout integration. Do not publish internal datasets or checkpoints unless authorized.

## 7. Application to Trials 2–4

- Keep training separate from the single-arm Trial 1 checkpoint.
- Establish safe teleoperation, synchronized observations and consistent command labels before collecting demonstrations.
- Validate inference latency, command limits, watchdog and safe stopping in a controlled test environment before autonomous rollouts.
- Compare ACT, pi_0 and GR00T on the same Trial 3 full-robot dataset and matched task conditions. Log about 20 evaluations per policy, checkpoint, successes, failure modes and timing.

**Status:** Implementation and evaluation pending; these are planned procedures, not results.

## References

- [Zhao et al., arXiv:2304.13705](https://arxiv.org/abs/2304.13705)
- [Hugging Face LeRobot ACT guide](https://huggingface.co/docs/lerobot/act)
- [AlohaMini software workflow](https://github.com/liyiteng/lerobot_alohamini/blob/main/docs/alohamini/alohamini.md)
