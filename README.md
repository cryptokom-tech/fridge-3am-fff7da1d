# The Fridge at 3 A.M. — Milk on Guard

![make.fun bounty](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)
![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/cryptokom-tech/fridge-3am-fff7da1d/rank.svg)
![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/cryptokom-tech/fridge-3am-fff7da1d/reward.svg)

An entry for the make.fun bounty
[One Image: The Fridge at 3 A.M.](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d).

## What it is

One 1024×1024 image of the inside of a fridge at 3 a.m.: the milk
carton is on night-guard duty — police cap on, flashlight in hand —
and has just caught a slice of cake sneaking away on little legs,
cherry and all, while the eggs sleep through the whole thing. The wall
clock reads 3:00 and the fridge bulb glows against the dark. One
frame, one joke, no words.

## How it runs

`main.py` (Python 3, standard library only) draws the scene from
scratch with a small built-in rasterizer — flat shapes, faces, a
flashlight beam and a radial bulb glow — encodes it as PNG and writes
it to `/output/entry.png` (or to `$MAKEFUN_OUTPUT_DIR` when that is
set), then reads it back and checks the PNG signature, dimensions
(1024×1024) and size (≤ 1 MiB). It needs no network and no installed
packages, and two runs write identical bytes.

## License

MIT — see `LICENSE`.
