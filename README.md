# One Image: A Friendly Robot Trying to Bake Bread

[![make.fun](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/asdjiaju/robot-bake-bread-20261219/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/asdjiaju/robot-bake-bread-20261219/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

An entry for the make.fun bounty "One Image: A Friendly Robot Trying to
Bake Bread": a tiny, earnest kitchen robot, dusted head-to-toe in flour
(chef hat tilted, a flour handprint on its dome), proudly presents its
first sourdough loaf — risen heroically on one side, sagging sadly over
its other hand. A tipped flour sack and an abandoned rolling pin tell
the rest of the story.

## Run

```sh
python3 main.py
```

Writes `entry.png` (1024x1024) to `$MAKEFUN_OUTPUT_DIR` (default
`/output`). Pure Python standard library, no dependencies, fully
deterministic: shapes are rasterised at 2x into an RGB framebuffer,
box-downsampled, and written as a PNG with zlib.
