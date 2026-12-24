"""이른 아침의 숲길. 오른쪽 끝이 왼쪽 끝과 이어져 끝없이 걸을 수 있다.

길은 언덕을 오르내리고, 뒤 둔덕은 길과 반대로 기울어 서로 엇갈린다. 쓰러진 나무가 다리가 된 골짜기는 맵에 한 번만 나온다.
"""
from dotwright import *
import numpy as np

W, H, VIEW = 1280, 180, 320
LOOP = Loop(seconds=4, fps=10)

STONE = ramp("#34384c", "#5c6070", "#908e90", "#ccc4b4", steps=7)
ROCK = ramp("#34384c", "#5c6070", "#908e90", "#ccc4b4", steps=4)
MOSS = ramp("#1a4c50", "#33845a", "#70ba58", "#bcea74", steps=4)
LEAF = ramp("#1d5660", "#34905e", "#74c65c", "#c6f580", steps=4)
SHADE = ramp("#25606c", "#2e7a6c", "#3c9068", steps=3)  # 나무 안쪽과 뒤쪽의 잎
FRONT = ramp("#0e2230", "#16343c", "#22504c", "#34705a", steps=4)
FRONT_BARK = ramp("#14141f", "#241f2a", "#3a2f36", steps=3)
RISE = ramp("#2c665c", "#4a8c64", "#7cb070", "#b4d08c", steps=4)  # 뒤 둔덕의 풀
PATH = ramp("#8a7458", "#b89c74", "#dcc498", steps=3)
PINE = ramp("#1c4258", "#2c6470", "#4c9084", "#8cc09c", steps=4)
BARK = ramp("#1c1a22", "#3c2e30", "#645042", "#98805e", steps=6)
WOOD = ramp("#221a1e", "#4a3230", "#7c5438", "#b0824e", "#dcb47c", steps=7)
SOIL = ramp("#3a2c34", "#54403c", "#785a46", "#a07c58", steps=4)
CLOUD = ramp("#7c9cc8", "#a8c4e4", "#d8e4f4", "#f4f8ff", steps=4) * 1.75  # 햇빛에 물들어도 희게 남도록 밝힌다
WATER = ramp("#123040", "#20505c", "#3e7c80", steps=4)
HILL = ramp("#4a6a90", "#7090a8", "#a0b4b8", steps=6)
TRUNK = Material(BARK, bark(4, 0.6), base=0.5)
PANE = ramp("#f0a040", "#ffd878", "#fff4c0", steps=4)
RIVER, BANK, LEVEL = 800, 1000, 156  # 강이 시작하고 끝나는 곳, 수면의 높이
TURF = (0, 391), (523, 806), (994, W)  # 풀이 덮인 곳. 골짜기와 강의 벼랑에서는 끊긴다


def contour(layer, points, rough, seed):
    """점 (x, y)들을 부드럽게 이은 땅의 윗선. 처음과 끝의 높이를 같게 주면 맵이 이어진다."""
    px, py = np.array(points, float).T
    x = np.arange(layer.width)
    k = np.clip(np.searchsorted(px, x, "right") - 1, 0, len(px) - 2)
    line = py[k] + (py[k + 1] - py[k]) * smoothstep(px[k], px[k + 1], x)
    return line + rough * (layer.noise(x, 34, seed) - 0.5) + rough * 0.5 * (layer.noise(x, 13, seed + 1) - 0.5)


def lantern(scene, s, x, base, phase):
    s.paint(rect(x, base - 30, 3, 32), Material(WOOD, base=0.35), z=6, form=cylinder(2))
    s.paint(rect(x - 1, base - 30, 11, 2), Material(WOOD, base=0.5), z=7, form=bevel(1))
    s.paint(rect(x + 6, base - 27, 6, 8), Material(BARK, base=0.2), z=8)
    s.paint(rect(x + 7, base - 26, 4, 6), Material(PANE, base=0.8), z=9, glow=1.1)
    flicker = 1 + 0.2 * (scene.clock.noise(1, 0, 10, phase, seed=6) - 0.5)
    scene.lamps.append(Lamp(x + 9, base - 23, "#ffb458", radius=62, intensity=1.1 * flicker, z=15))


def bridge(s, x0, x1, y):
    """교각 위에 가로보를 얹고, 폭이 같은 널을 깐다. 난간 기둥은 교각 바로 위와 그 한가운데에 선다."""
    wood = Material(WOOD, base=0.55)
    posts = np.rint(np.linspace(x0 + 8, x1 - 8, 11)).astype(int)
    for px in posts[2:-1:2]:  # 양 끝은 둑이 받친다
        s.paint(rect(px - 3, y, 6, H - y), TRUNK, z=2, form=cylinder(3), seed=int(px))
    s.paint(rect(x0, y + 4, x1 - x0, 3), wood.shifted(-0.25), z=6, form=bevel(1))
    s.paint(rect(x0, y, x1 - x0, 4), wood.shifted(-0.45), z=7)  # 널 사이의 틈
    boards = np.rint(np.linspace(x0, x1, round((x1 - x0) / 6) + 1)).astype(int)
    for k, (a, b) in enumerate(zip(boards, boards[1:])):
        s.paint(rect(a, y, b - a - 1, 4), wood.shifted((hash2(k, 0, 4) > 0.7) / 6), z=8, form=bevel(1, 0.6))
    for px in posts:
        s.paint(rect(px - 1, y - 14, 3, 14), wood.shifted(-0.1), z=7, form=cylinder(1))
    s.paint(rect(x0 + 5, y - 13, x1 - x0 - 10, 2), wood.shifted(0.1), z=8, form=bevel(1))


def ruin(s, x, base):
    """무너진 돌문. 왼쪽 기둥에는 아치의 시작인 쐐기돌이 남아 있고, 나머지는 무너져 땅에 떨어졌다."""
    stone = Material(STONE, base=0.6)
    courses(s, x, base + 4, 18, 8, stone, block=(9, 7), z=5, seed=2)
    s.paint(rect(x - 2, base - 56, 22, 4), stone.shifted(0.15), z=6, form=bevel(1))  # 아치를 받치는 머릿돌
    arch(s, x + 35, base - 56, 17, 33, 180, 128, 3, stone, z=5, seed=4)
    courses(s, x + 52, base + 4, 18, 6, stone, block=(9, 7), z=5, seed=7, top=0.4)
    for k, (dx, dy, turn) in enumerate(((28, -2, 12), (43, -1, -24), (84, -2, 8))):  # 떨어진 쐐기돌
        a = np.radians(turn)
        corner = lambda u, v: (x + dx + np.cos(a) * u - np.sin(a) * v, base + dy + np.sin(a) * u + np.cos(a) * v)
        s.paint(polygon(corner(-7, 3), corner(-5, -6), corner(5, -6), corner(7, 3)), stone.shifted(0.17 * (k - 1)), z=6, form=bevel(1, 0.8))
    ivy = [(x + 3, base - 59, 5), (x + 9, base - 58, 4), (x + 1, base - 52, 4), (x + 2, base - 45, 3.2), (x + 1, base - 39, 2.4)]  # 머릿돌에서 기둥을 타고 늘어진다
    foliage(s, ivy, Material(LEAF, base=0), z=8, clump=(1.6, 2.6), cuts=(0.2, 0.6, 0.96), seed=71, wind=lambda x: s.wind(x, 0.4))


def fallen(s, a, b):
    """쓰러져 다리가 된 나무. 뽑힌 뿌리, 부러진 가지, 줄기, 부러진 끝, 이끼의 순서로 그린다. a는 뿌리목, b는 건너편 둑에 걸친 끝이다."""
    dark, mid, lit = (Material(BARK, base=k) for k in (0.2, 0.45, 0.72))
    at = lambda t, rise=0.0: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 5 * np.sin(np.pi * t) + rise)
    half = lambda t: 9.5 - 4 * t
    for turn, far, r in ((100, 21, 3), (62, 17, 2.4), (140, 19, 2.6), (176, 15, 2.6), (214, 17, 2.4), (252, 13, 2.2), (30, 13, 2)):
        q = np.radians(turn)
        end = (a[0] - 3 + np.cos(q) * far * 0.75, a[1] - 2 - np.sin(q) * far)
        s.paint(stem((a[0] - 1, a[1]), end, ((a[0] + end[0]) / 2 + 3, (a[1] + end[1]) / 2 - 2), (r + 1.4, 0.9)), dark if turn > 150 else mid, z=8, plane=True)
    for t, dx, dy, r, bark in ((0.68, 13, -19, 2.6, mid), (0.44, -7, 15, 2.2, dark)):
        x, y = at(t)
        s.paint(limb(x, y, x + dx, y + dy, r + 1, r * 0.55), bark, z=9, plane=True)
    ts = np.linspace(0, 1, 15)
    for up, share, bark in ((0, 1, dark), (0.22, 0.76, mid), (0.56, 0.36, lit)):  # 밑면, 옆면, 해를 받는 등
        thick = lambda t: share * half(t) * (1 + 0.1 * np.sin(t * 17))
        parts = [limb(*at(p, -up * half(p)), *at(q, -up * half(q)), thick(p), thick(q)) for p, q in zip(ts, ts[1:])]
        shape = parts[0]
        for part in parts[1:]:
            shape = shape | part
        s.paint(shape, bark, z=10, plane=True)
    x, y = at(1)
    s.paint(polygon((x - 1, y - 6), (x + 7, y - 7), (x + 4, y - 3), (x + 10, y - 1), (x + 4, y + 2), (x + 7, y + 5), (x - 1, y + 5)), Material(WOOD, base=0.72), z=10.5, plane=True)
    for p, q, seed in ((0.10, 0.30, 51), (0.47, 0.60, 52), (0.80, 0.93, 53)):
        xs = np.arange(int(at(p)[0]), int(at(q)[0]))
        t = (xs - a[0]) / (b[0] - a[0])
        grass(s, at(t, -half(t) - 1)[1], int(xs[0]), Material(MOSS, base=0), thick=6, clump=(1.8, 3), blade=0, z=11, seed=seed)


def buried(s, stones, seed):
    """흙에 박힌 바위. (x, y, 폭, 높이, 기울기, 깎은 면의 수, 앞면의 크기)를 뒤에서 앞 순서로 준다."""
    for k, (x, y, w, h, lean, sides, face) in enumerate(stones):
        boulder(s, x, y, w, h, Material(ROCK, base=0), lean, sides, face, z=2 + k * 0.4, seed=seed + k)


def earth(s, line):
    """흙도 큰 덩어리로 나눈다. 풀 바로 아래는 그늘지고, 벼랑은 해를 향한 쪽이 밝고 등진 쪽이 어둡다."""
    def field(x, y):
        at = np.floor(x).astype(int)
        deep = y - line[at % W]
        lump = 0.7 * s.noise(x + y * 0.6, 48, 41, y / 20) + 0.3 * s.noise(x - y * 0.8, 27, 43, y / 13)  # 비스듬히 섞어 네모난 얼룩을 막는다
        v = np.where(deep < 9, 0.3, lump)
        v = np.where(y < line[(at + 8) % W], 0.2, v)
        v = np.where(y < line[(at - 7) % W], 0.9, v)
        return np.where(deep > 3, v, np.nan)

    s.paint(below(line + 3, H), Material(SOIL, base=0.33), seed=1)
    patches(s, field, (0, line.min(), W, H), Material(SOIL, base=0), clump=(3.5, 6), cuts=(0.32, 0.56, 0.74), z=0, seed=200)


def hillside(s, line):
    """풀로 덮인 둔덕. 등성이는 밝고 아래로 갈수록 그늘진다."""
    def field(x, y):
        deep = (y - line[np.floor(x).astype(int) % s.width]) / 46
        return np.where(deep >= 0, 1.12 - 0.95 * np.clip(deep, 0, 1) + 0.7 * (s.noise(x, 46, 11, y / 16) - 0.5), np.nan)

    s.paint(below(line + 2, H), Material(RISE, base=0.33), seed=1)
    patches(s, field, (0, line.min(), s.width, H), Material(RISE, base=0), cuts=(0.42, 0.74, 1.02), z=1, seed=11)


def trail(s, points):
    """둔덕을 감아 오르는 길. (x, y, 폭의 반)을 아래에서 위로 준다. 멀수록 좁다."""
    p = np.array(points, float)
    slope = np.gradient(p, axis=0)
    t = np.linspace(0, len(p) - 1, 60)
    k = np.minimum(t.astype(int), len(p) - 2)
    f = (t - k)[:, None]
    mid = (2 * f**3 - 3 * f**2 + 1) * p[k] + (f**3 - 2 * f**2 + f) * slope[k] + (3 * f**2 - 2 * f**3) * p[k + 1] + (f**3 - f**2) * slope[k + 1]
    side = lambda share: [(x + w * share, y) for x, y, w in mid]
    s.paint(polygon(*side(-1), *side(1)[::-1]), Material(PATH, base=0.5), z=1, plane=True)
    s.paint(polygon(*side(-1), *side(-0.45)[::-1]), Material(PATH, base=1.0), z=1, plane=True)  # 해를 향한 가장자리


def gatepost(s, x, way, seed):
    """맨 앞에서 화면의 틀이 되는 나무. 줄기는 바탕, 해를 향한 면, 가장 밝은 면으로만 나눈다. way는 가지가 뻗는 쪽(-1이나 1)이다."""
    bark = lambda level: Material(FRONT_BARK, base=level / 2)
    s.paint(stem((x + way * 8, 58), (x + way * 54, 2), (x + way * 18, 24), (6, 2.5)), bark(1), z=8, plane=True)
    ys = np.arange(-4, H + 4)
    middle = x + way * 5 * np.sin((ys - 20) / 70) + 3 * (value_noise(ys / 40, 0, seed) - 0.5)
    half = 13 * (0.82 + 0.3 * value_noise(ys / 23, 5, seed)) * (1 + 1.1 * np.exp((ys - H - 4) / 13))  # 밑동은 벌어진다
    xs = np.arange(x - 44, x + 45)[None, :] + 0.5
    edge = lambda share, k: (middle + share * half + 2.4 * (value_noise(ys / 9, k, seed) - 0.5))[:, None]
    for level, (a, b) in enumerate(((-1, 1), (-0.82, 0.30), (-0.62, -0.12))):
        face = (xs >= edge(a, 1 + level)) & (xs <= edge(b, 7 + level))
        if level == 2:  # 가장 밝은 면은 군데군데 끊긴다
            face &= (value_noise(ys / 17, 20, seed) > 0.42)[:, None]
        s.paint(Shape(x - 44, -4, face), bark(level), z=8, plane=True)
    crown = ((-60, -6, 14), (-36, -2, 20), (-28, 12, 12), (-10, 6, 22), (58, 2, 14), (14, -4, 22), (38, 8, 15), (78, -4, 11), (-4, 26, 11))
    skirt = ((-34, 184, 16), (-10, 176, 20), (44, 184, 15), (20, 180, 18), (66, 188, 13))
    for k, (balls, sway) in enumerate(((crown, 1.2), (skirt, 0.8))):
        thicket(s, [(x + way * dx, y, r) for dx, y, r in balls], seed * 10 + k, sway)


def thicket(s, balls, seed, sway=1.0):
    """맨 앞의 어두운 잎."""
    foliage(s, balls, Material(FRONT, base=0), z=10, clump=(2.6, 4.4), cuts=(0.34, 0.74, 1.1), whole=0.2, seed=seed, wind=lambda x: s.wind(x, sway))


def build(clock):
    scene = Scene(
        W, H, view=VIEW, wrap=True, clock=clock, seed=3,
        sky=Sky(stops=((0.0, "#4a7ab0"), (0.3, "#86b0c8"), (0.5, "#d8d4b8"), (0.66, "#ffe0a8")),
                sun=(92, 62, 9, "#fffbe4"), halo=("#ffd890", 0.4), rings=5, seed=5),
        light=Light(sky="#86a8c8", ground="#4c5048", key="#ffdca0", key_intensity=0.95, azimuth=142, elevation=34,
                    ambient=0.62, fog="#b4d0dc", bloom=0.4, bands=9))

    sky = scene.layer("clouds", scroll=0.25, depth=1200)
    with sky.thing("clouds"):  # 셋은 크기만 다르다. 저마다 다르게도 그려 봤지만 이 그림을 골랐으므로, 한 덩어리로 묶어 닮음 검사에서 뺀다
        for k, (x, y, w) in enumerate(((58, 40, 1.0), (176, 26, 0.7), (256, 54, 1.25))):
            balls = [(x + dx * w, y + dy * w, r * w) for dx, dy, r in ((-22, 3, 7), (24, 3, 8), (-10, -3, 10), (9, -5, 12), (0, 4, 9), (17, 5, 7), (-16, 6, 6))]
            foliage(sky, balls, Material(CLOUD, base=0), clump=(2.5, 4.5), cuts=(0.05, 0.4, 0.85), whole=0.3, gap=0.3, seed=k, z=-6)

    far = scene.layer("mountains", scroll=0.25, depth=900, fog=0.5, mist=0.4)
    far.paint(below(ridge(far, 118, 48, 64, 8), H), Material(HILL, facets(24, 0.9)), seed=2)

    mid = scene.layer("forest-far", scroll=0.5, depth=500, fog=0.34, mist=0.22)
    line = ridge(mid, 138, 18, 80, 9)
    mid.paint(below(line, H), Material(PINE, base=0.33), seed=3)
    for k in sorted(range(mid.width // 10), key=lambda k: hash2(k, 2, 5)):
        x, size = k * 10 + int(hash2(k, 0, 5) * 7), 18 + 20 * hash2(k, 1, 5)
        conifer(mid, x, line[x % mid.width] + 5, size, size * 0.55, Material(PINE, base=0), clump=(1.4, 2.2), seed=k)

    near = scene.layer("forest-near", scroll=0.75, depth=250, fog=0.1, mist=0.1)
    line = ridge(near, 150, 12, 90, 15)
    near.paint(below(line, H), Material(PINE, base=0.33), seed=3)
    for k in range(22):
        x, size = int(near.width * (k + 0.8 * hash2(k, 0, 8)) / 22), 48 + 34 * hash2(k, 1, 8)
        if hash2(k, 3, 8) > 0.3:
            conifer(near, x, line[x % near.width] + 5, size, size * 0.52, Material(PINE, base=0), clump=(2, 3.4), seed=40 + k)

    rise = scene.layer("rise", scroll=0.9, depth=90, fog=0.1)
    line = contour(rise, ((0, 98), (48, 102), (110, 124), (190, 147), (235, 146), (290, 114), (357, 118), (417, 132), (497, 124), (570, 122), (660, 146),
                          (730, 142), (810, 126), (890, 132), (960, 147), (1040, 144), (1110, 106), (1152, 98)), 5, 3)
    for x, height, spread, seed in ((62, 40, 24, 9), (786, 44, 27, 5), (880, 36, 22, 12)):
        tree(rise, x, line[x] + 5, height, spread, Material(LEAF, base=0), Material(SHADE, base=0), TRUNK, seed=seed, clump=(2.2, 3.6), wind=lambda x: rise.wind(x, 0.5))
    hillside(rise, line)
    trail(rise, ((168, 174, 15), (134, 158, 9.5), (150, 148, 6.6), (112, 139, 4.6), (121, 131, 3.2), (97, 122, 1.8)))
    trail(rise, ((399, 184, 17), (427, 164, 10), (409, 151, 6.5), (431, 141, 4), (425, 135, 2.6)))
    for k, (x, dy, rx, ry) in enumerate(((42, 8, 13, 8), (178, 3, 12, 7), (385, 6, 13, 7), (451, 8, 12, 7), (610, 6, 14, 8), (840, 7, 13, 7), (1000, 5, 13, 7))):
        bush(rise, x, line[x] + dy, rx, ry, Material(RISE, base=0), seed=31 + k)

    s = scene.layer("play")
    line = contour(s, ((0, 155), (110, 157), (150, 150), (206, 122), (250, 116), (310, 113), (362, 111), (390, 117), (400, 170), (418, 190), (500, 190), (514, 172),
                       (522, 135), (562, 127), (620, 131), (668, 131), (722, 121), (786, 146), (1014, 146), (1060, 138), (1118, 118), (1170, 122), (1240, 148), (1280, 155)), 3, 4)
    bed = smoothstep(RIVER, RIVER + 26, np.arange(W)) * (1 - smoothstep(BANK - 26, BANK, np.arange(W)))
    line = line * (1 - bed) + (H + 4) * bed
    river = rect(RIVER, LEVEL, BANK - RIVER, H - LEVEL)
    s.paint(river, Material(WATER, blotches(8, 0.3)), z=-2, seed=9)
    s.set_mirror(river, LEVEL, 0.8, squash=2.2)
    earth(s, line)
    buried(s, ((216, 170, 48, 36, -14, 7, 0.45), (187, 176, 36, 19, 12, 5, 0.3), (243, 181, 27, 15, -24, 5, 0.0)), 30)
    buried(s, ((286, 141, 15, 12, 0, 7, 0.0), (321, 151, 34, 12, 9, 6, 0.5), (340, 136, 9, 7, 30, 5, 0.0)), 40)
    buried(s, ((374, 168, 38, 34, 16, 6, 0.4), (350, 179, 30, 15, -9, 6, 0.3), (394, 181, 19, 13, 28, 5, 0.0)), 50)
    buried(s, ((549, 157, 30, 16, -34, 6, 0.4), (571, 168, 14, 11, 0, 7, 0.0), (612, 151, 12, 8, 18, 5, 0.0), (650, 172, 44, 14, -5, 6, 0.55)), 60)
    buried(s, ((727, 147, 29, 11, 40, 6, 0.0), (746, 160, 11, 9, 0, 6, 0.0), (1050, 164, 14, 11, 20, 6, 0.0)), 70)
    buried(s, ((1112, 166, 40, 38, 10, 7, 0.4), (1141, 177, 34, 17, -16, 6, 0.3), (1181, 151, 21, 16, -20, 5, 0.35)), 80)
    buried(s, ((1246, 175, 32, 12, 7, 6, 0.4), (1213, 163, 10, 8, 0, 6, 0.0), (50, 173, 27, 13, -12, 6, 0.3), (24, 169, 9, 7, 25, 5, 0.0)), 90)

    grow = lambda x, height, spread, seed: tree(s, x, line[x] + 1, height, spread, Material(LEAF, base=0), Material(SHADE, base=0), TRUNK, seed=seed, wind=s.wind)
    grow(232, 74, 50, 14)
    grow(340, 70, 46, 24)
    grow(726, 82, 50, 3)
    grow(1122, 76, 46, 16)
    ruin(s, 604, int(line[634]))
    bridge(s, RIVER - 14, BANK + 14, int(line[RIVER - 14]) - 1)
    fallen(s, (362, 107), (548, 127))
    for k, x in enumerate((56, 286, 566, 774, 1034)):
        lantern(scene, s, x, int(line[x]) + 1, k / 5)
    for k, (x, rx, ry) in enumerate(((88, 12, 8), (196, 11, 7), (306, 14, 9), (590, 11, 7), (694, 13, 8), (752, 11, 7), (1062, 14, 9), (1164, 17, 10), (1236, 12, 8))):
        bush(s, x, line[x] - ry * 0.4, rx, ry, Material(LEAF, base=0), seed=60 + k, wind=lambda x: s.wind(x, 0.7))
    for k, (x, w, h) in enumerate(((168, 18, 11), (1088, 17, 10), (1202, 12, 8))):
        rock(s, x, line[x] + 4, w, h, Material(ROCK, base=0), seed=20 + k)
    for k, (a, b) in enumerate(TURF):
        grass(s, line[a:b], a, Material(MOSS, base=0), z=2.5, seed=2 + k, wind=lambda x: s.wind(x, 1.2))

    front = scene.layer("front", scroll=1.5, depth=-60)
    for x, way, seed in ((8, 1, 1), (765, -1, 2), (1560, 1, 3)):
        gatepost(front, x, way, seed)
    clumps = (((233, 190, 13), (271, 191, 14), (250, 184, 19)),
              ((424, 189, 12), (478, 187, 17), (446, 178, 22), (462, 190, 14)),
              ((986, 187, 16), (1026, 193, 11), (1006, 184, 18)),
              ((1212, 193, 12), (1264, 194, 14), (1244, 184, 20), (1226, 191, 13)),
              ((1758, 187, 17), (1799, 192, 11), (1780, 186, 18)))
    for k, balls in enumerate(clumps):
        thicket(front, balls, 80 + k)
    return scene
