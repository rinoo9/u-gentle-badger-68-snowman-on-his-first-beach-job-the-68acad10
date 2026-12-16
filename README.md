[![make.fun bounty](https://make.fun/badge/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10.svg)](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10)
[![rank](https://make.fun/badge/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10/rinoo9/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10)
[![reward](https://make.fun/badge/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10/rinoo9/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10)

# Snowman on His First Beach Job: The Melting Ice Cream Seller

Entry for the make.fun bounty
[Snowman on His First Beach Job: The Melting Ice Cream Seller](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10).

His first day selling ice cream at the beach, and he is determined to
smile through it: striped seller apron, paper hat slightly askew, a
triple-scoop cone held high and dripping down his twig fingers, carrot
nose wilting, sweat flying, and a melt puddle spreading under him with
his scarf floating in it. The sun is grinning. The seagull is worried.
He is pretending none of this is happening.

## How it is made

`main.py` is a pure-stdlib rasterizer — no Pillow, no third-party
packages. It computes every pixel of the 1024x1024 scene itself
(gradients, shaded snowballs, striped umbrella and apron, melt drips,
puddle) and encodes the PNG by hand with zlib and CRC chunks.

## Run

```sh
MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

This writes a deterministic 1024x1024 `entry.png` (well under 1 MiB)
into the output directory.

## License

MIT — see [LICENSE](LICENSE).
