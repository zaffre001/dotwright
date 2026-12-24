"""한밤의 모닥불. 숲 한가운데의 빈터에 불 하나만 있다. 캐릭터는 act가 세운다.

배경도 캐릭터처럼 면의 수를 먼저 정하고 칠한다. 하늘은 바탕과 달무리, 먼 숲은 하나, 가까운 숲은
몸과 달빛 받는 가장자리 둘, 흙은 셋이다. 매끄럽게 계산한 뒤 색을 줄이면 띠와 얼룩이 생긴다.
"""
import campers as art
import numpy as np
from beasts import beast
from dotwright import *
from dotwright.stamp import still

W, H = 256, 144
LOOP = Loop(seconds=4, fps=10)
FIRE = (134, 110)  # 불 밑동의 한가운데
MOON = 203

ROCK = ramp("#232a44", "#424a66", "#6a7088", "#9c9ca4", steps=4)
TRUNK = Material(ramp("#17131f", "#30242c", "#523c38", "#806050", steps=6), bark(5, 0.6), base=0.55)
LEAF = ramp("#142c44", "#1e4a50", "#3a7054", "#68985c", steps=4)
SHADE = ramp("#142840", "#1c3c4c", "#265050", steps=3)
PINE = ramp("#1a2c54", "#38588c", steps=2)
FAR = ramp("#34487c", steps=1)
MOSS = ramp("#16343c", "#245048", "#40744a", "#6c9a54", steps=4)
FRONT = ramp("#080e1e", "#0c1828", "#122434", "#1a3440", steps=4)
SOIL = ramp("#463c3e", "#6c5040", "#8c6848", steps=3)
EMBER = ramp("#ff9038", "#ffe08a", steps=3)


def build(clock):
    wind = clock.wind
    flicker = 1 + 0.2 * (clock.noise(1, 0, 10, seed=6) - 0.5)
    scene = Scene(W, H, seed=9, clock=clock,
                  sky=Sky(stops=((0.0, "#2a3a76"), (1.0, "#2a3a76")),
                          sun=(MOON, 25, 10, "#fff4d8"), halo=("#6c84c0", 0.13), rings=1, reach=1.7, stars=0.006, seed=5),
                  light=Light(sky="#4c60a0", ground="#28304c", key="#8ca4e0", key_intensity=0.42, azimuth=50, elevation=38,
                              ambient=0.7, fog="#4a5c90", bloom=0, bands=12),  # 이보다 적거나 많으면 넓은 흙이나 풀밭이 통째로 깜빡인다
                  figures=Figures(dark="#7c80c0", lamp="#f4cc88"))

    x = np.arange(W)
    far = scene.layer("far", depth=500, fog=0.2)
    woods = below(treetops(W, 84, (50, 22), seed=7), H)
    far.paint(woods, Material(FAR, base=0), face=flat(woods))

    near = scene.layer("near", scroll=0.9, depth=200, fog=0.04)  # 속도가 달라 불빛을 받지 않는다
    line = ridge(near, 96, 6, 70, 15)
    near.paint(below(line, H), Material(PINE, base=0.33), seed=3)
    for k, (at, size) in enumerate(((2, 84), (58, 66), (80, 50), (158, 46), (186, 60), (236, 88), (253, 64))):
        conifer(near, at, line[min(at, W - 1)] + 6, size, size * 0.5, Material(PINE, base=0), clump=(2.4, 4), seed=50 + k)
    trees = Shape(0, 0, near.mask.copy())  # 가지는 윤곽만 쓰고 속은 한 면으로 덮는다
    near.paint(trees, Material(PINE, base=0), face=flat(trees))
    near.paint(lit_edge(near.mask, MOON), Material(PINE, base=1), face=flat(trees))

    s = scene.layer("play")
    line = 101 + 2.5 * value_noise(x / 30, 0, 3) - 3 * smoothstep(60, 0, x) - 4 * smoothstep(200, 256, x)
    fx, fy = FIRE
    lawn = below(line + 3, H)
    s.paint(lawn, Material(MOSS, base=0.36), face=flat(lawn), plane=True)
    tree(s, 17, 104, 112, 80, Material(LEAF, base=0), Material(SHADE, base=0), TRUNK, girth=8, seed=31, wind=wind, clump=(4, 6.4))
    for k, (bx, rx, ry) in enumerate(((0, 16, 11), (217, 13, 9), (252, 17, 12))):
        bush(s, bx, line[min(bx, W - 1)] - ry * 0.4, rx, ry, Material(LEAF, base=0), clump=(2, 3.6), seed=70 + k, wind=lambda x: wind(x, 0.7))
    grass(s, line, 0, Material(MOSS, base=0), z=1.5, thick=7, seed=2, wind=lambda x: wind(x, 1.1))
    trodden = spill((W, H), (fx - 6, fy + 18, 80, 17), (fx + 48, fy + 21, 44, 13), (fx - 58, fy + 21, 36, 9), (fx + 22, fy + 7, 34, 10), seed=20)
    s.paint(trodden, Material(SOIL, base=0), z=0.2, face=flat(trodden), plane=True)
    for tone, reach in ((0.5, 1.0), (1, 0.56)):  # 불빛이 고인 자리
        lit = spill((W, H), (fx, fy + 4, 50 * reach, 17 * reach), within=trodden)
        s.paint(lit, Material(SOIL, base=tone), z=0.2, face=flat(lit), plane=True)
    for k, (dx, dy, w, h) in enumerate(((-15, 3, 9, 6), (-8, 6, 8, 5), (1, 7, 9, 6), (10, 5, 8, 6), (16, 2, 8, 6))):  # 불을 두른 돌
        rock(s, fx + dx, fy + dy, w, h, Material(ROCK, base=0), z=3, seed=90 + k)
    s.paint(ellipse(fx, fy - 5, 5, 6), Material(EMBER, base=0.6), z=4, glow=1.1 * flicker)
    scene.lamps.append(Lamp(fx, fy - 8, "#ff9a48", radius=138, intensity=3.3 * flicker, z=44))

    front = scene.layer("front", depth=-60)
    for k, (bx, by, rx, ry) in enumerate(((-8, 143, 28, 16), (24, 150, 20, 11), (260, 142, 26, 17), (232, 151, 20, 11))):
        bush(front, bx, by, rx, ry, Material(FRONT, base=0), clump=(3, 5), seed=110 + k, wind=lambda x: wind(x, 0.8))
    return scene


# 이름, 발밑의 x와 y, 뒤집기, 숨 쉴 때 늘어나는 줄, 숨의 박자
CAST = (
    ("mossback", 27, 112, False, 9, 0.1), ("sheep", 209, 112, True, 6, 0.55), ("deer", 237, 105, True, 13, None),
    ("bear", 77, 125, False, 9, 0.0), ("napper", 67, 128, False, None, 0.0), ("capybara", 174, 122, True, 8, 0.35),
    ("boar", 88, 141, False, 3, 0.7), ("cat", 141, 138, False, 11, 0.25), ("fox", 190, 140, True, 5, 0.8),
)


def act(stage):
    fx, fy = FIRE
    t, n = stage.clock.cycle(), round(stage.clock.time * LOOP.fps)
    near = (fx, fy - 8)
    for name, x, y, flip, row, beat in CAST:
        inhale = beat is not None and ((t * 2 + beat) % 1) < 0.45  # 4초에 두 번 숨 쉰다
        canvas = art.napper(drop=0 if inhale else 1) if name == "napper" else beast("deer") if name == "deer" else art.pose(name)
        if inhale and row:
            canvas = art.swell(canvas, row)
        stage.shade(x, y - 1, len(canvas[0]) // 2, FIRE)
        stage.put(canvas, x, y, flip, fire=near, light=stage.shades[1] if name == "cat" else None)  # 고양이는 등만 보이므로 그늘져 있다
    stage.shade(41, 126, 6, FIRE)
    stage.put(still(art.LOGS, art.FIRE), fx, fy + 1, light=1)
    flame = still(art.FLAMES[n // 2 % 4], art.FIRE, False)
    for row in (11, 9, 8, 6, 3):  # 불은 글자로 찍은 것보다 다섯 도트 높게 타오른다
        flame = art.swell(flame, row)
    stage.put(flame, fx, fy - 1, order=fy + 1.1, light=1)
    stage.put(still(art.SWORD, art.COLORS)[:-1], 42, 127, fire=near, light=stage.light(42, 118))
    stage.put(art.marshmallow(), 156, 116, order=122.5, light=1)
    size = (4, 4, 5, 5, 6, 6, 6, 6, 5, 5)[n // 2 % 10]
    stage.put(art.bubble(size), 73 + size // 2, 121, order=128.5, light=1)
    for k in range(5):  # 불티
        age = (t * 2 + k * 0.37) % 1
        if age < 0.8:
            x, y = fx + int(round(5 * np.sin(k * 2.3 + age * 4) + (k - 2) * 2 * age)), int(fy - 14 - 40 * age)
            stage.put([["#ffd868"] * 2 if age < 0.4 else ["#ff9038"]], x + (age < 0.4), y + 1, order=999, light=1)
