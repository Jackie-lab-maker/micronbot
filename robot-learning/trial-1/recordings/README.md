# Recordings

This snapshot contains the complete LeRobot datasets saved during Trial 1. Each dataset includes the recorded camera video, follower states, actions sent to the follower, and episode metadata.

- [am_arm_training_50](am_arm_training_50/) is the collection for ACT training. It has **2 accepted episodes and 2,332 frames** at 8 fps. The target is 50 accepted episodes.
- [pilots](pilots/) contains five separate one-episode pilot datasets. The pilot ending in `144254` is also episode 0 in the training collection, so count it once when training.
- [manifest.json](manifest.json) lists the episode counts and frame counts for every dataset.

The GC02 USB camera records RGB video at 640 × 360 and 8 fps without audio. State and action vectors have seven entries in servo ID order. Body joints use LeRobot's normalized −100 to 100 representation and the gripper uses 0 to 100. The recorded actions already include the verified wrist routing, direction corrections, and movement limits.
