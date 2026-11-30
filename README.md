# MicronBot

MicronBot adapts the AlohaMini2 mobile robot for assembly and test warehouse tasks. The project is developing Quest 3 teleoperation and robot-learning policies, starting with a single AM-ARM200 arm.

![AM-ARM200 robot arm demonstration](https://raw.githubusercontent.com/liyiteng/AM-ARM/5b03af1ef6c80595bd988e0137cf8e7c35811eb6/am-arm200/media/demo-am200.gif)

*AM-ARM200 reference demonstration from the [AM-ARM project](https://github.com/liyiteng/AM-ARM).*

## Robot learning

Trial 1 uses one arm to pick up a red object and place it in a box. Trial 2 extends ACT to the full robot. Trial 3 plans to fine-tune pi_0 and GR00T on full-robot demonstrations. All ACT training and model fine-tuning will run on [AutoDL cloud GPUs](https://autodl.com/home).

The [robot-learning README](robot-learning/README.md) contains setup steps, current status, teleoperation and training plans.

![Quest controller alignment reference](https://raw.githubusercontent.com/Dicomsky/StairVLA/c128495cf8c9882734d2d8e21ed7db3435d96920/examples/PiperX/teleoperation/docs/calibration.svg)

*Controller alignment diagram from [StairVLA](https://github.com/Dicomsky/StairVLA/tree/c128495cf8c9882734d2d8e21ed7db3435d96920/examples/PiperX/teleoperation). The robot shown is PiperX. MicronBot's arm frame must be checked separately.*

## Hardware

The planned full robot uses two AM-ARM200 arms, an AlohaMini2 mobile base and a Raspberry Pi 5. See the [hardware notes](hardware/README.md).

![Follower arms mounted on an AlohaMini2](https://raw.githubusercontent.com/liyiteng/AlohaMini/59f024b6005b8516005150b98a3f6daa5d04d851/AlohaMini2/docs/media/assembly/follower-arms-mounted.jpg)

*Reference assembly photo from the [AlohaMini project](https://github.com/liyiteng/AlohaMini).*
