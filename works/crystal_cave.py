"""수정이 빛나는 폐광. 햇빛 없이 등불과 수정만으로 밝힌다. 등이 흔들리면 그림자도 따라 움직인다."""
from dotwright import *
import numpy as np

W, H = 320, 180
LOOP = Loop(seconds=4, fps=10)

ROCK = ramp("#12131f", "#262a3c", "#464c5e", "#767a82", steps=7)
CLIFF = ramp("#1c2033", "#363c50", "#565c70", "#848892", steps=4)
DEEP = ramp("#0e1424", "#1a2740", "#2c4460", "#40607c", steps=4)
WOOD = ramp("#1a1214", "#3e281e", "#6c462c", "#a27244", steps=6)
IRON = ramp("#14161c", "#30343c", "#5c6066", "#a0a09a", steps=6)
STEEL = ramp("#141a28", "#303c54", "#64789a", "#b0c0d0", steps=6)  # 등불 아래에서도 나무와 구별되게 푸르다
CRYSTAL = ramp("#1c5a8a", "#38a8d0", "#8cecf0", "#e8ffff", steps=4)
PANE = ramp("#ffb04a", "#ffe6a0", steps=3)


def crystals(scene, s, x, base, size, seed, up=1, fan=1.0, shine=1.0):
    """한 뿌리에서 부챗살처럼 자란 수정. 기둥마다 길쭉한 면 셋과 뾰족한 끝이 보인다. 밑동은 나중에 칠하는 바위에 묻힌다.

    shine을 낮추면 빛이 둘레로 덜 번지고, 캐릭터도 비추지 않는다."""
    rng = np.random.default_rng(seed)
    pulse = 1 + 0.28 * scene.clock.wave(1, seed / 3)  # 셋이 차례로 숨 쉬듯 밝아진다
    leans = np.array((-0.12, 0.42, -0.62, 0.16, -0.34, 0.74)) + rng.uniform(-0.1, 0.1, 6)
    leans *= fan
    for k, (lean, tall) in enumerate(zip(leans, (1.0, 0.8, 0.62, 0.55, 0.45, 0.42))):  # 뒤의 긴 것부터
        length, r = size * tall * rng.uniform(0.9, 1.1), size * (0.09 + 0.07 * tall)
        ax, ay = np.sin(lean), -up * np.cos(lean)
        at = lambda side, along: (x + lean * size * 0.35 - ay * side * r * up + ax * along, base + ax * side * r * up + ay * along)
        neck, tip = length - r * 2.1, at(0.15, length)
        for tone, a, b in ((2, -1, -0.35), (1, -0.35, 0.45), (0, 0.45, 1)):
            for lift, points in ((0, (at(a, -4), at(b, -4), at(b, neck), at(a, neck))), (1, (at(a, neck), at(b, neck), tip))):
                s.paint(polygon(*points), Material(CRYSTAL, base=(tone + lift) / 3), z=5 + k * 0.5, glow=0.5 * pulse * shine, plane=True)
    scene.lamps.append(Lamp(x, base - up * size * 0.6, "#48c8f0", radius=size * 4.2, intensity=2.0 * pulse * shine, z=13, figures=shine == 1))


def timber(s, x, y, w, h, z, cracks):
    """다듬은 나무 기둥이나 보. cracks는 갈라진 틈 (x, y, 폭, 높이)이다."""
    s.paint(rect(x, y, w, h), Material(WOOD, base=0.5), z=z, form=bevel(2))
    for dx, dy, cw, ch in cracks:
        s.paint(rect(x + dx, y + dy, cw, ch), Material(WOOD, base=0.12), z=z + 1)


def cart(scene, s, x, rail):
    """캐낸 수정을 실은 광차. 짓는 순서대로 그린다: 바퀴 → 차대와 고리 → 실은 돌 → 널벽 → 쇠띠 → 테두리.

    x는 가운데, rail은 선로의 윗면이다. 널은 눕혀서 쌓으므로 틈이 곧고, 부재마다 빛을 고르게 받는다.
    """
    def part(shape, material, tone, z, keep=False):
        s.paint(shape, Material(material, base=tone), z=z, keep=keep, face=np.zeros(shape.mask.shape, int))

    top, floor = rail - 29, rail - 11  # 상자의 윗면과 바닥
    side = lambda y: 22 - 5 * (y - top) / (floor - top)  # 가운데에서 옆면까지. 아래로 갈수록 좁다
    for wheel in (x - 11, x + 11):
        part(ellipse(wheel, rail - 5, 5, 5), STEEL, 0.05, 9)
        part(ellipse(wheel, rail - 5, 3.6, 3.6), STEEL, 0.55, 10)
        part(rect(wheel - 1, rail - 6, 2, 2), STEEL, 0.05, 11, keep=True)
    part(rect(x - 24, rail - 10, 48, 2), STEEL, 0.3, 11)
    part(rect(x - 19, floor, 38, 3), WOOD, 0.3, 12)
    crystals(scene, s, x + 4, top + 1, 15, 6, fan=0.8, shine=0.45)
    for dx, w, h, k in ((-6, 18, 10, 3), (12, 16, 7, 5), (-14, 14, 7, 9), (3, 13, 5, 12)):
        rock(s, x + dx, top + 2, w, h, Material(CLIFF, base=0), z=9, seed=30 + k)
    for k, tone in enumerate((0.62, 0.5, 0.56)):
        a, b = top + 6 * k, top + 6 * k + 6
        part(polygon((x - side(a), a), (x + side(a), a), (x + side(b), b), (x - side(b), b)), WOOD, tone, 12)
        if k:
            part(rect(x - 16, a, 32, 1), WOOD, 0.12, 12, keep=True)
    for lean in (-1, 1):  # 모서리를 감싼 쇠
        part(polygon(*((x + lean * (side(y) - inset), y) for y, inset in ((top, 0), (top, 3), (floor, 3), (floor, 0)))), STEEL, 0.62, 13)
    part(rect(x - 1, top, 3, floor - top), STEEL, 0.62, 13)
    part(rect(x - 24, top - 1, 48, 3), STEEL, 0.75, 14)


def build(clock):
    scene = Scene(W, H, seed=2, clock=clock, sky=Sky(stops=((0, "#0a0f1e"), (1, "#122036"))),
                  light=Light(sky="#3a4a78", ground="#202438", key="#7090c8", key_intensity=0.3, azimuth=100, elevation=40,
                              ambient=0.75, fog="#2c5070", bloom=0.7),
                  figures=Figures(dark="#9088b0"))

    far = scene.layer("far", depth=120, fog=0.34, mist=0.2)
    x = np.arange(W)
    hole = below(40 + 26 * np.abs(x - 170) ** 1.5 / 900 + 10 * fbm(x / 14, 0, 3), H)
    crag(far, rect(0, 0, W, H) - hole, Material(DEEP, base=0), size=26, seed=4)
    for cx, top, r in ((150, 64, 9), (214, 52, 13)):  # 안쪽 돌기둥
        crag(far, limb(cx, top, cx + 6, 150, r, r + 5).rough(4, 9, cx), Material(DEEP, base=0), size=14, z=4, form=cylinder(8), seed=cx)
    crag(far, below(ridge(far, 150, 34, 40, 6), H), Material(DEEP, base=0), size=20, z=6, seed=5)

    wall = scene.layer("wall", depth=24, fog=0.12)
    arch = ellipse(168, 104, 112, 70).rough(9, 20, 2)
    crag(wall, rect(0, 0, W, H) - arch, Material(CLIFF, base=0), size=26, form=bevel(8), seed=6)

    s = scene.layer("play")
    roof = 22 + 12 * fbm(x / 26, 0, 8) + 22 * smoothstep(0.62, 1, value_noise(x / 9, 0, 9))
    level = smoothstep(84, 96, x) * (1 - smoothstep(204, 216, x))  # 선로를 깐 곳은 평평하게 골랐다
    floor = (146 - 8 * smoothstep(210, 250, x) + 3 * fbm(x / 20, 0, 12)) * (1 - level) + 147 * level
    crystals(scene, s, 36, 148, 34, 1)
    crystals(scene, s, 266, 142, 38, 2)
    crystals(scene, s, 226, int(roof[216:237].max()), 26, 3, up=-1, fan=0.7)
    crag(s, rect(0, 0, W, H) - below(roof, H), Material(CLIFF, base=0), size=28, z=4, form=bevel(4), seed=7)
    crag(s, below(floor, H), Material(CLIFF, base=0), size=25, squash=2, z=2, form=bevel(5), seed=8)
    for k, (rx, w, h) in enumerate(((62, 22, 13), (240, 20, 9), (298, 28, 16), (8, 26, 15), (30, 14, 7), (276, 16, 6))):
        rock(s, rx, floor[rx] + 3, w, h, Material(CLIFF, base=0), seed=k)
    # 갱도 받침목. 기둥 둘이 보를 받치고, 기둥과 보 사이에 쐐기를 박았다
    for px, cracks in ((92, ((5, 22, 1, 17), (3, 70, 1, 12))), (176, ((3, 38, 1, 21), (6, 84, 1, 9)))):
        timber(s, px, 49, 9, 100, 7, cracks)
    timber(s, 80, 40, 118, 9, 12, ((14, 4, 22, 1), (71, 5, 15, 1)))
    for px in (90, 184):
        s.paint(rect(px, 49, 3, 5), Material(WOOD, base=0.7), z=11)
    # 선로와 수레. 침목은 바닥에 반쯤 묻혀 있다
    for k in range(8):
        s.paint(rect(98 + k * 14, 146, 8, 3), Material(WOOD, base=0.35), z=6, form=bevel(1))
    s.paint(rect(94, 144, 114, 2), Material(IRON, base=0.8), z=8, form=bevel(1))
    cart(scene, s, 132, 144)
    # 매달린 등
    swing = 0.42 * clock.wave(2)
    lx, ly = 142 + 16 * np.sin(swing), 46 + 16 * np.cos(swing)
    s.paint(limb(142.5, 48, lx + 0.5, ly, 0.6, 0.6), Material(IRON), z=10, keep=True)
    lx, ly = round(lx), round(ly)
    s.paint(rect(lx - 4, ly, 9, 11), Material(IRON, base=0.25), z=11, form=bevel(1))
    s.paint(rect(lx - 2, ly + 2, 5, 7), Material(PANE, base=0.6), z=12, glow=1.2)
    scene.lamps.append(Lamp(lx, ly + 6, "#ffa850", radius=150, intensity=3.4, z=26))

    front = scene.layer("front", depth=-40)
    crag(front, below(ridge(front, 178, 14, 30, 21), H), Material(ROCK, base=0.15), size=22, seed=2)
    return scene
