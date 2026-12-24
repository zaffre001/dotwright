"""한낮의 사과나무 길. 검사와 멧돼지가 주인공이라 배경은 정한 수의 면으로만 칠한다. 캐릭터는 dotfilm/growl.py가 세운다."""
from dotwright import *
import numpy as np

W, H, VIEW = 512, 144, 320  # 필름은 이 가운데 256도트만 쓴다
LOOP = Loop(seconds=4, fps=12)
GROUND = 118   # 길의 윗선
TREE = 398     # 사과나무 줄기의 가로 위치

HAZE = ramp("#b4e0f0", steps=1)
CLOUD = ramp("#cfe0ee", "#ffffff", steps=2)
FAR = ramp("#8fb8c4", steps=1)
HILL = ramp("#74a890", "#8cbc98", steps=2)
WOOD = ramp("#4a8468", "#64a078", steps=2)
MOSS = ramp("#3c7848", "#5a9a50", "#84bc58", "#b0d468", steps=4)
LEAF = ramp("#2c6048", "#468a50", "#74b058", "#a8d068", steps=4)
SHADE = ramp("#24504a", "#346a50", steps=2)
TRUNK = Material(ramp("#4a3038", "#6e4a40", "#96684c", "#b88a60", steps=6), bark(5, 0.6), base=0.55)
PATH = ramp("#c89c6c", "#e0bc88", steps=2)
PLANK = Material(ramp("#6e4a40", "#96684c", "#b88a60", steps=4), base=0.6)
NOON = Sky(stops=((0.0, "#7cc0e4"), (1.0, "#7cc0e4")), seed=2)
SUN = Light(sky="#a8c4e0", ground="#8a9478", key="#fff0c8", key_intensity=0.8, azimuth=125, elevation=48, ambient=0.75, fog="#b8dcec", bloom=0, bands=8)


def distance(scene, down=0):
    """구름에서 숲까지의 먼 풍경. down만큼 아래로 내려 그린다."""
    sky = scene.layer("clouds", scroll=0.25, depth=1200)
    bank = below(np.full(sky.width, 78.0 + down), scene.height)  # 지평선에 깔린 먼 구름. 하늘을 두 색으로 자르면 반듯한 금이 생긴다
    for k in range(sky.width // 17 + 2):
        bank = bank | ellipse(k * 17 + 9 * hash2(k, 0, 6) - 6, 80 + down - 6 * hash2(k // 3, 1, 6), 13 + 7 * hash2(k, 2, 6), 9 + 9 * hash2(k, 3, 6))
    sky.paint(bank, Material(HAZE, base=0), z=-9, face=flat(bank))
    for k, (cx, cy, size, balls) in enumerate(((60, 38, 1.0, ((-24, 5, 7), (-11, -1, 11), (6, -7, 14), (21, 2, 9), (33, 6, 5))),
                                              (196, 24, 0.8, ((-15, 3, 7), (2, -3, 11), (15, 2, 8))),
                                              (268, 46, 0.9, ((-30, 5, 5), (-17, 1, 9), (0, -4, 12), (19, 3, 7))))):
        foliage(sky, [(cx + dx * size, cy + down + dy * size, r * size) for dx, dy, r in balls], Material(CLOUD, base=0), clump=(3, 5), cuts=(0.42,), whole=0.5, gap=0.2, seed=k, z=-6)

    far = scene.layer("mountains", scroll=0.25, depth=900, fog=0.25)
    shape = below(ridge(far, 88 + down, 26, 90, 8), scene.height)
    far.paint(shape, Material(FAR, base=0), face=flat(shape))

    hill = scene.layer("hills", scroll=0.5, depth=500, fog=0.12)
    shape = below(ridge(hill, 98 + down, 18, 110, 3), scene.height)
    hill.paint(shape, Material(HILL, base=0), face=flat(shape))
    edge = lit_edge(hill.mask, 0, reach=3)
    hill.paint(edge, Material(HILL, base=1), face=flat(edge))

    wood = scene.layer("woods", scroll=0.75, depth=250, fog=0.05)
    shape = below(treetops(wood.width, 106 + down, (72 + down, 22), step=19, seed=12), scene.height)
    wood.paint(shape, Material(WOOD, base=0), face=flat(shape))
    edge = lit_edge(wood.mask, 0)
    wood.paint(edge, Material(WOOD, base=1), face=flat(edge))


def build(clock):
    wind, x = clock.wind, np.arange(W)
    scene = Scene(W, H, view=VIEW, seed=4, clock=clock,
                  sky=NOON, light=SUN)
    distance(scene)

    s = scene.layer("play")
    line = np.full(W, GROUND - 9.0) + 1.5 * value_noise(x / 34, 0, 5)
    lawn = below(line + 2, H)
    s.paint(lawn, Material(MOSS, base=0.34), face=flat(lawn), plane=True)
    road = spill((W, H), *((cx, GROUND + 9 + dy, 74, 10) for cx, dy in ((-10, 1), (92, 0), (188, 2), (292, 0), (390, 1), (494, 2))), seed=8)
    s.paint(road, Material(PATH, base=0), z=0.2, face=flat(road), plane=True)
    worn = spill((W, H), *((cx, GROUND + 8 + dy, 40, 4.5) for cx, dy in ((30, 0), (128, 2), (236, 0), (338, 2), (452, 0))), within=road, seed=3)
    s.paint(worn, Material(PATH, base=1), z=0.2, face=flat(worn), plane=True)
    tree(s, TREE, GROUND - 10, 100, 84, Material(LEAF, base=0), Material(SHADE, base=0), TRUNK, girth=7, seed=9, wind=wind, clump=(4, 6.4))
    for k, (bx, rx, ry) in enumerate(((22, 16, 10), (146, 12, 8), (334, 13, 8), (478, 18, 12))):
        bush(s, bx, line[bx] - ry * 0.4, rx, ry, Material(LEAF, base=0), clump=(2, 3.6), seed=30 + k, wind=lambda x: wind(x, 0.7))
    s.paint(rect(84, GROUND - 32, 3, 28), PLANK.shifted(-0.2), z=5, form=cylinder(1))  # 길 안내판
    s.paint(polygon((74, GROUND - 31), (96, GROUND - 31), (101, GROUND - 26), (96, GROUND - 21), (74, GROUND - 21)), PLANK.shifted(0.2), z=6, form=bevel(1))
    grass(s, line, 0, Material(MOSS, base=0), z=1.5, thick=6, seed=2, wind=lambda x: wind(x, 1.1))

    front = scene.layer("front", scroll=1.25, depth=-60)
    for k, (bx, by, rx, ry) in enumerate(((12, 148, 26, 12), (300, 151, 30, 12), (420, 150, 24, 11), (566, 149, 30, 13))):
        bush(front, bx, by, rx, ry, Material(SHADE, base=0), clump=(3, 5), seed=50 + k, wind=lambda x: wind(x, 0.8))
    return scene
