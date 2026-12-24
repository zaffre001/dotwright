"""해 질 녘 숲속 오두막. 바람이 지나가고, 연기가 오르고, 못이 반짝인다."""
from dotwright import *
import numpy as np

W, H = 480, 270
LOOP = Loop(seconds=4, fps=10)

STONE = ramp("#2c3042", "#50566a", "#80868c", "#b4b4aa", steps=7)
ROCK = ramp("#2c3042", "#50566a", "#80868c", "#b4b4aa", steps=4)
TRUNK = Material(ramp("#1a1519", "#382a28", "#5c473a", "#8a6d50", steps=6), bark(5, 0.6), base=0.55)
MOSS = ramp("#1a3a40", "#2c6048", "#549450", "#84c468", steps=4)
LEAF = ramp("#1a3c48", "#2c6850", "#58a058", "#88d070", steps=4)
SHADE = ramp("#224654", "#2c5e58", "#38705a", steps=3)  # 나무 안쪽과 뒤쪽의 잎
FRONT = ramp("#0a1424", "#0e2030", "#16303c", "#244444", steps=4)
PINE = ramp("#14283e", "#204450", "#386864", "#648c70", steps=4)
WOOD = ramp("#1f1518", "#43291f", "#70462c", "#a06d40", "#cf9e63", steps=7)
BARK = ramp("#1a1519", "#382a28", "#5c473a", "#8a6d50", steps=6)
ROOF = ramp("#282c3e", "#444a5c", "#666c78", "#8c9090", "#b4b4a8", steps=7)
CUT = ramp("#5c3c28", "#a47444", "#dcb074", steps=5)
SOIL = ramp("#3a2830", "#523838", "#74503e", "#946a4a", steps=4)
WATER = ramp("#0d1a2a", "#16304a", "#2a5068", steps=4)
SMOKE = ramp("#5a5278", "#8a7894", "#c0a0a4", "#e8c8b4", steps=6)
FIREFLY = ramp("#c8f070", "#f8ffb0", steps=3)
PANE = ramp("#d87a28", "#ffb84a", "#ffe9a0", steps=4)
HILL = ramp("#2a2f58", "#4a4a78", "#7a6a94", steps=6)
IRON = ramp("#14141c", "#2c2e3a", "#50545e", "#808488", steps=4)
DOOR = ramp("#10202a", "#1f4450", "#3a7470", "#74a890", steps=6)
SHORE = 232  # 못의 수면이 시작되는 높이


def ground_line():
    x = np.arange(W)
    line = 224 - 5 * smoothstep(60, 200, x) + 3 * value_noise(x / 40, 0, 3)
    return line + 46 * smoothstep(312, 356, x)  # 오른쪽은 못으로 내려간다


def hut(s, x, base):
    """통나무집. 아래에서 위로 짓는다: 주춧돌 → 통나무벽 → 문과 창 → 서까래 → 너와 → 박공널과 용마루 → 굴뚝."""
    w, middle, sill = 96, x + 48, base - 7
    timber, dark, iron = Material(WOOD, base=0.68), Material(WOOD, base=0.3), Material(IRON, base=0.4)

    # 돌은 나무가 땅에 닿지 않게 받치는 데에만 쓴다.
    courses(s, x - 1, base + 5, w + 2, 2, Material(STONE, base=0.55), block=(11, 6), z=7, seed=8)
    logs(s, x, sill, w, 7, Material(WOOD, base=0.52), Material(CUT, base=0.75), z=6, seed=3)

    # 문: 벽을 끊고 문틀을 세운 뒤 널 세 장을 단다.
    left = x + 16
    s.paint(rect(left, sill - 32, 3, 32) | rect(left + 22, sill - 32, 3, 32), timber, z=11, form=bevel(1))
    s.paint(rect(left - 2, sill - 35, 29, 4), timber, z=12, form=bevel(1))  # 인방
    s.paint(rect(left + 3, sill - 31, 19, 31), Material(DOOR, base=0.1), z=7)
    for dx, wide in ((0, 6), (7, 5), (13, 6)):
        s.paint(rect(left + 3 + dx, sill - 31, wide, 31), Material(DOOR, base=0.6), z=8, form=bevel(1, 0.6))
    for y in (sill - 26, sill - 8):
        s.paint(rect(left + 3, y, 12, 2), iron, z=9.5)  # 경첩
    s.paint(rect(left + 18, sill - 17, 2, 4), Material(PANE, base=0.1), z=9.5, keep=True)
    s.paint(rect(left - 3, sill, 31, 5), Material(STONE, base=0.75), z=13, form=bevel(1))  # 디딤돌

    # 창: 빛이 안에서 나오므로 창틀과 창살은 역광으로 어둡다.
    at, top = x + 55, sill - 30
    s.paint(rect(at, top, 28, 20), Material(WOOD, base=0.0), z=10, form=bevel(1))
    for dx, dy in ((3, 3), (15, 3), (3, 11), (15, 11)):
        s.paint(rect(at + dx, top + dy, 10, 6), Material(PANE, base=0.45), z=7, glow=0.66)
    s.paint(rect(at - 2, top + 20, 32, 3), timber, z=13, form=bevel(1))

    # 지붕: 같은 간격의 서까래 끝 위에 너와를 얹고, 양 끝을 박공널로 마감한다.
    eave = sill - 39
    for k in range(10):
        s.paint(ellipse(middle - 54 + k * 12, eave + 2, 2.5, 2.5), Material(CUT, base=0.75), z=15)
    shakes(s, middle, eave, 6, 15, Material(ROOF, base=0.5), z=18, seed=6)
    for way in (-1, 1):
        edge = lambda y: middle + way * (60 - 6 * (eave - y) / 36)
        s.paint(polygon((edge(eave + 2) - 2, eave + 2), (edge(eave + 2) + 2, eave + 2), (edge(eave - 38) + 2, eave - 38), (edge(eave - 38) - 2, eave - 38)), timber, z=19.5, form=bevel(1))
    s.paint(rect(middle - 58, eave - 40, 116, 4), timber, z=20, form=bevel(1))  # 용마루 널
    for px in (middle - 20, middle + 19):
        s.paint(rect(px, eave - 40, 1, 4), dark, z=20, keep=True)  # 널 세 장을 이은 자리

    for k, (dx, dy, rx, ry) in enumerate(((-46, -2, 9, 2.2), (-30, -8, 5, 1.6), (48, -20, 5, 2))):  # 오래된 너와에 낀 이끼. 널에 붙어 있어서 얇다
        foliage(s, heap(ellipse(middle + dx, eave + dy, rx, ry), 2.4, 1.6), Material(MOSS, base=0), z=18.6, clump=(1.2, 2.0), cuts=(0.3, 0.72, 1.06), seed=40 + k)

    # 굴뚝은 불이 닿으므로 돌이다. 지붕을 뚫고 나오는 밑동은 함석을 둘러 물이 새지 않게 한다.
    foot = eave - 18
    s.paint(rect(middle + 19, foot - 2, 20, 3), iron.shifted(0.25), z=21, form=bevel(1, 0.6))
    courses(s, middle + 20, foot - 1, 18, 6, Material(STONE, base=0.55), block=(9, 6), z=23, seed=5)
    s.paint(rect(middle + 18, foot - 40, 22, 4), Material(STONE, base=0.75), z=25, form=bevel(1))


def earth(s, line, right):
    """흙도 큰 덩어리로 나눈다."""
    def field(x, y):
        at = np.clip(np.floor(x).astype(int), 0, len(line) - 1)
        return np.where((y - line[at] > 3) & (x < right), value_noise(x / 38, y / 17, 41), np.nan)
    patches(s, field, (0, 212, right, H), Material(SOIL, base=0), clump=(4, 7), cuts=(0.34, 0.56, 0.72), z=0, seed=200)


def smoke(s, clock, x, y, count=8):
    """덩어리들이 같은 길을 저마다 다른 시점에 출발해 따라 오른다. 커졌다가 작아지며 사라진다."""
    for k in range(count):
        age = clock.cycle(1, k / count)
        r = (2 + 7 * age ** 0.6) * (1 - smoothstep(0.55, 1, age))
        if r >= 1:
            puff = ellipse(x + 26 * age ** 1.4 + 2 * np.sin(age * 9 + k), y - 58 * age, r, r * 0.8).rough(r * 0.25, 3, k)
            s.paint(puff, Material(SMOKE, base=0.5), z=4 + k % 3, form=dome(r * 0.8))


def fireflies(scene, s, clock, spots):
    for k, (x, y) in enumerate(spots):
        phase = hash2(k, 0, 3)
        if clock.wave(1 + k % 2, phase) < -0.25:
            continue  # 쉬는 동안에는 꺼져 있다
        fx, fy = round(x + 9 * clock.wave(1, phase + 0.3)), round(y + 5 * clock.wave(2, phase))
        s.paint(rect(fx, fy, 2, 1), Material(FIREFLY, base=0.8), z=14, glow=1.3)
        scene.lamps.append(Lamp(fx, fy, "#b8f060", radius=17, intensity=0.8, z=18, figures=False))


def lantern(scene, s, x, base):
    s.paint(rect(x, base - 34, 3, 36), Material(WOOD, base=0.4), z=6, form=cylinder(2))
    s.paint(rect(x, base - 34, 11, 2), Material(WOOD, base=0.5), z=7, form=bevel(1))
    s.paint(rect(x + 7, base - 31, 6, 8), Material(BARK, base=0.2), z=8)
    s.paint(rect(x + 8, base - 30, 4, 6), Material(PANE, base=0.9), z=9, glow=1.2)
    flicker = 1 + 0.22 * (scene.clock.noise(1, 0, 10, seed=6) - 0.5)
    scene.lamps.append(Lamp(x + 10, base - 27, "#ffb050", radius=96, intensity=3.2 * flicker, z=16))


def build(clock):
    wind = clock.wind
    scene = Scene(
        W, H, seed=4, clock=clock,
        sky=Sky(stops=((0.0, "#1a2452"), (0.2, "#3a3c7a"), (0.36, "#80568e"), (0.48, "#d87c78"), (0.6, "#ffc07c")),
                sun=(388, 118, 12, "#fff2c0"), halo=("#ff9448", 0.6), stars=0.004, seed=11,
                clouds=((48, 18, "#46427a", "#b86a8c", 0.62), (90, 12, "#8a5284", "#ffb488", 0.62))),
        light=Light(sky="#6a78b8", ground="#5a3a48", key="#ffa868", key_intensity=0.95, azimuth=32, elevation=30,
                    ambient=0.62, fog="#a07a9c", bloom=0.55, bands=9),
        figures=Figures(dark="#bcb3c8", lamp="#cebc7c"))

    far = scene.layer("mountains", depth=900, fog=0.42, mist=0.35)
    far.paint(below(ridge(far, 172, 62, 74, 5), H), Material(HILL, facets(17, 0.9)), seed=2)

    mid = scene.layer("forest-far", depth=500, fog=0.3, mist=0.22)
    line = ridge(mid, 200, 24, 90, 9)
    mid.paint(below(line, H), Material(PINE, base=0.33), seed=3)
    for k in sorted(range(48), key=lambda k: hash2(k, 2, 5)):
        x = k * 10 + int(hash2(k, 0, 5) * 7)
        size = 22 + 22 * hash2(k, 1, 5)
        conifer(mid, x, line[min(max(x, 0), W - 1)] + 6, size, size * 0.55, Material(PINE, base=0), clump=(1.5, 2.4), cuts=(0.35, 0.95, 1.4), seed=k)

    near = scene.layer("forest-near", depth=250, fog=0.1, mist=0.12)
    line = np.minimum(ridge(near, 226, 12, 80, 15), SHORE - 3)
    near.paint(below(line, H), Material(PINE, base=0.33), seed=3)
    for k, x in enumerate((8, 34, 78, 100, 236, 258, 276, 306, 330, 344, 424, 446, 470)):
        size = 58 + 40 * hash2(k, 1, 8)
        conifer(near, x, line[x] + 5, size, size * 0.52, Material(PINE, base=0), clump=(2.2, 3.8), seed=40 + k)
    grass(near, line, 0, Material(PINE, base=0), thick=5, blade=0, seed=31)

    smoke(scene.layer("smoke", depth=40, fog=0.25), clock, 205, 118)

    s = scene.layer("play")
    line = ground_line()
    pond = rect(300, SHORE, W - 300, H - SHORE)
    s.paint(pond, Material(WATER, blotches(8, 0.3), base=0.5), z=-2, seed=9)
    s.set_mirror(pond, SHORE, 0.85, squash=2.6)
    s.paint(below(line[:356] + 3, H), Material(SOIL, base=0.33), seed=1)
    earth(s, line, 352)
    for k, (x, y, w, h, lean, sides, face) in enumerate(((58, 254, 38, 24, -12, 6, 0.4), (88, 263, 14, 11, 0, 6, 0.0), (152, 248, 28, 11, 10, 6, 0.5),
                                                         (216, 260, 48, 27, 9, 7, 0.45), (247, 266, 20, 12, -18, 6, 0.0), (292, 246, 13, 10, 20, 6, 0.0), (304, 263, 31, 14, -22, 6, 0.35))):
        boulder(s, x, y, w, h, Material(ROCK, base=0), lean, sides, face, z=2 + k * 0.4, seed=k)
    for x, y, w, h, seed in ((334, 268, 34, 22, 6), (353, 272, 28, 12, 10)):  # 물가에 놓인 바위
        rock(s, x, y, w, h, Material(ROCK, base=0), seed=seed)
    tree(s, 38, 222, 112, 64, Material(LEAF, base=0), Material(SHADE, base=0), TRUNK, girth=7, seed=22, wind=wind, clump=(3.6, 5.8))
    hut(s, 128, 222)
    lantern(scene, s, 270, 222)
    scene.lamps.append(Lamp(199, 226, "#ffa040", radius=58, intensity=0.95, z=34))
    rock(s, 118, line[118] + 3, 16, 11, Material(ROCK, base=0), seed=37)
    for k, (x, rx, ry) in enumerate(((92, 17, 11), (230, 12, 9), (294, 14, 8))):
        bush(s, x, line[x] - ry * 0.5, rx, ry, Material(LEAF, base=0), clump=(2, 3.4), seed=60 + k, wind=lambda x: wind(x, 0.8))
    grass(s, line[:344], 0, Material(MOSS, base=0), z=2.5, thick=9, seed=2, wind=lambda x: wind(x, 1.3))
    fireflies(scene, s, clock, ((92, 196), (118, 206), (252, 204), (300, 200), (322, 214), (348, 224)))

    front = scene.layer("front", depth=-60)
    for k, (x, y, rx, ry) in enumerate(((-6, 272, 40, 24), (476, 270, 34, 30), (440, 282, 30, 18))):
        bush(front, x, y, rx, ry, Material(FRONT, base=0), clump=(2, 3.4), seed=90 + k, wind=lambda x: wind(x, 1.4, phase=0.2))
    return scene
