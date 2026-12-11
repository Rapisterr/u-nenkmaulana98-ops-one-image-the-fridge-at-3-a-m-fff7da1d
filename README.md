# One Image: The Fridge at 3 A.M.

[![make.fun bounty](https://img.shields.io/badge/make.fun-bounty-blue)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

Entry for the [make.fun bounty](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d): a pure-stdlib Python program that paints one 1024×1024 PNG of a fridge's secret night life — the leftovers holding a meeting around a table, a milk carton standing guard like a bouncer, and a cake with a slice missing pretending it was never touched. The clock on the wall reads 3:00.

## The image

- Leftovers' meeting: a little container chairs the meeting from the tabletop, tie on, arm raised at a pie-chart whiteboard (one slice gone).
- Milk bouncer: sunglasses, arms crossed, standing guard by the fridge door.
- Cake: a wedge is missing, and the missing slice leans on the plate in disguise — sunglasses and a moustache.

## Run

```sh
python3 main.py
```

Writes the image to `/output/entry.png` (1024×1024 PNG, deterministic — two runs are byte-identical). No third-party libraries, no fonts: the PNG encoder and every shape are drawn in code with the standard library only.
