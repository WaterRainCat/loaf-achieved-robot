# loaf-achieved-robot

[![make.fun](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/WaterRainCat/loaf-achieved-robot/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/WaterRainCat/loaf-achieved-robot/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

An entry for the make.fun **Loaf Achieved: A Flour-Dusted Robot's First
Sourdough**: a tiny, earnest kitchen robot, dusted in flour, proudly
hoisting a hilariously lopsided sourdough loaf — charm first, comedy
second, clarity always.

The picture is drawn entirely by `main.py` itself: a small standard-library
rasteriser (ellipses, rounded rectangles, capsules and arcs over an RGB
pixel buffer) plus a `zlib`/`struct` PNG encoder. No PIL, no external
files, deterministic output.

## Run

```sh
python3 main.py
```

This writes a 1024×1024 PNG to `/output/entry.png`. Set
`MAKEFUN_OUTPUT_DIR` to write to a different directory instead:

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

Standard library only; the write is atomic (temporary file plus rename),
the resulting file has mode 0644, and the program refuses to write a PNG
over the 1 MiB gate. See `IDEA.md` for the composition choices.
