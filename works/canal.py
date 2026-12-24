"""운하 옆 작은 찻집의 하루. 8초에 아침, 낮, 노을, 밤이 한 바퀴 돈다."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent)) if "__file__" in globals() else None
from boatman import boatman
from dotwright import *
from dotwright import letters
from dotwright.brief import Brief
from dotwright.stamp import OUTLINE, blank, outline, paint, still

LOOP = Loop(seconds=8, fps=10)
W, H = 224, 144
INK = "#34243c"  # 배경에 놓은 얼굴의 눈. 테두리와 다른 색이라야 옅어지지 않는다
SHADES = 150
BRIEF = Brief(
    sentence="운하 옆 작은 찻집은 하루 종일 열려 있고, 사공은 다리 밑에서 손님을 기다린다.",
    keep=("배를 탄 사공", "사공을 감싼 돌다리의 아치", "열린 찻집과 등"),
    drop={"다른 손님": "아직 아무도 안 왔다", "난간의 무늬": "아치가 묻힌다", "다른 배": "사공이 묻힌다"},
    push="아치를 배보다 훨씬 크게 벌려 사공의 액자로 쓴다",
    size=(W, H), colors=150,
    light="앞쪽 하늘의 해가 다리와 찻집 앞면에 닿고 물에서 튀어 아치 밑에 그물로 되비친다. 다리 뒤와 건물 옆면은 어둡게 남는다.",
)
VIEW = Perspective(cx=100, horizon=86, front=138, far=120)
QUAY, EAST, NEAR, DEEP = 84, 208, 72, 132          # 운하의 왼쪽과 오른쪽, 다리의 앞과 뒤
MID, WIDE, SPRING = 146, 62, 32                     # 아치의 한가운데, 반지름, 반원이 시작하는 높이
FRONT = 20                                          # 찻집 앞벽

MORNING = dict(toward=(-0.4, 0.62, -0.75), sun="#ffe0b0", power=1.15, shade="#a8b4e0", dim=0.54)
DAY = dict(toward=(0.4, 0.75, -1.0), sun="#fff2d0", power=1.45, shade="#a0b4e0", dim=0.5)
DUSK = dict(toward=(0.85, 0.7, -0.6), sun="#ffa060", power=1.2, shade="#a07cb0", dim=0.46)
GONE = dict(toward=(1.0, 0.6, -0.55), sun="#c07890", power=0.04, shade="#6c6cac", dim=0.4)
NIGHT = dict(toward=(0.35, 0.7, -1.0), sun="#8098d8", power=0.3, shade="#5468a8", dim=0.32)
DAWN = dict(toward=(-0.4, 0.6, -0.7), sun="#b098b8", power=0.04, shade="#7884b8", dim=0.42)

SKY = {"morning": ("#7cb4dc", "#b4d4e0", "#f8dcc0"), "day": ("#58a8dc", "#88c8e8", "#c8e8ec"), "dusk": ("#7868a8", "#e88880", "#ffc478"),
       "night": ("#1c2450", "#2c3868", "#48548c")}


def arc(y, r=WIDE, n=18):
    turn = np.linspace(np.pi, 0, n + 1)
    return [(MID + r * np.cos(t), y, SPRING + r * np.sin(t)) for t in turn.tolist()]


def hours(clock):
    """때에 따라 바뀌는 것 모두."""
    four = lambda a, b, c, d: clock.blend((0.0, a), (0.06, a), (0.2, b), (0.36, b), (0.47, c), (0.54, c), (0.66, d), (0.86, d))
    light = clock.blend((0.0, MORNING), (0.06, MORNING), (0.2, DAY), (0.36, DAY), (0.47, DUSK), (0.54, DUSK), (0.61, GONE), (0.67, NIGHT), (0.86, NIGHT), (0.93, DAWN))
    on = clock.blend((0.0, 0.0), (0.42, 0.0), (0.52, 1.0), (0.88, 1.0), (0.97, 0.0))
    return four, light, on


KEEPER = """
....kkkk....
...kkkkkk...
..kkkkkkkk..
..kssssssk..
..ksessesk..
..ssessess..
...pssssp...
..wwssssww..
.wwwggggwww.
.wwggggggww.
.wwggggggww.
"""
POT = """
...h.....
..ttt....
tttttt.t.
ttttttt..
.ttttt...
"""
CATTAIL = """
..g...g..
.ggg.gg.g
gGgggGggg
.gGggGgg.
..ggGgg..
..rrrrr..
..rrrrr..
...rrr...
"""

CAT = """
.w..w.........
wwwwww..oooo..
wewwewwwwoooo.
wwppwwwwwwwwoo
.wwwwwwwwwwwwo
..wwwwwoooooo.
"""
CAT_UP = """
.w..w.........
wwwwww........
wewwew..oooo..
wwppwwwwwoooo.
wwwwwwwwwwwwoo
.wwwwwwwwwwwwo
..wwwwwoooooo.
"""


def build(clock):
    four, light, on = hours(clock)
    glow = flicker(clock, 16, 0.06)
    lamp = (QUAY + 6, 8, 66)
    under = (MID - 35, NEAR + 12, 71)
    bulbs = (Bulb(lamp[0] - 8, lamp[1] - 14, lamp[2] + 4, "#ffc070", 110, 1.5 * on * glow), Bulb(under[0], under[1], under[2], "#ffb868", 100, 1.5 * on * glow),
             Bulb(30, FRONT - 20, 62, "#ffd890", 70, 0.8 * on))
    pond = ((QUAY, 34, 0), (EAST, 34, 0), (EAST, DEEP + 40, 0), (QUAY, DEEP + 40, 0))
    rays = Rays(VIEW, bulbs=bulbs, shines=(Shine(pond, four(1.2, 1.4, 1.1, 0.3), clock, lamps=0.0),), step=0.11, bounce=0.8, **light)
    tones = [four(*(SKY[k][i] for k in SKY)) for i in range(3)]
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, tones[0]), (0.22, tones[0]), (0.24, tones[1]), (0.4, tones[1]), (0.42, tones[2]), (1, tones[2])), stars=0.0), rays=rays)
    far = scene.layer("far", depth=300)
    layer = scene.layer("town")
    put = lambda shape, color, **o: layer.paint(shape, matte(color), plane=True, **o)
    ink = lambda shape, color, **o: layer.paint(shape, paper(color), plane=True, **o)

    # 하늘과 먼 것
    cloud = four("#fff0e0", "#f4fcfc", "#ffa888", "#38447c")
    drift = int(round(4 * clock.wave(1)))
    for cx, cy, r in ((136, 20, 1.0), (206, 33, 0.8)):
        far.paint(ellipse(cx + drift, cy, 20 * r, 4 * r) | ellipse(cx - 7 + drift, cy - 4, 9 * r, 5 * r) | ellipse(cx + 6 + drift, cy - 3, 7 * r, 4 * r), paper(cloud), plane=True)
    late = four(0.0, 0.0, 0.0, 1.0)
    if late > 0.4:
        for sx, sy in ((104, 8), (121, 30), (150, 9), (172, 21), (188, 7), (214, 15), (98, 26)):
            far.paint(rect(sx, sy, 1, 1), paper(mix(tones[0], "#e8ecff", (late - 0.4) / 0.6)), plane=True, keep=True)
    if 0.12 < clock.cycle(1) < 0.55:
        flock(far, 24, 3, four("#586c90", "#4c7898", "#683c60", "#1c2450"), flap=16, seed=3)
    hill = four("#8cb0b8", "#78b0a8", "#a06484", "#283460")
    wood = four("#6c9c90", "#5c9c80", "#7c4c70", "#202c54")
    x = np.arange(W)
    far.paint(below(76 - 48 * np.exp(-((x - 156) / 34) ** 2) - 14 * np.exp(-((x - 78) / 26) ** 2) + 3 * value_noise(x / 9, 0, 3), 100) & rect(0, 0, W, 52), paper(hill), plane=True)
    far.paint(below(85 - 4 * value_noise(x / 5, 0, 8) - 6 * smoothstep(118, 134, x), 100), paper(wood), plane=True)

    # 물과 둑
    water = VIEW.floor(-400, -60, 1200, 1400)
    put(water, "#4c8c98")
    put(VIEW.floor(QUAY, -60, EAST - QUAY, 90) , "#44809c")
    ink(VIEW.floor(-400, DEEP + 6, 1200, 1400), four("#7cb0b4", "#70b4bc", "#b07c90", "#30407c"))     # 다리 너머의 밝은 물
    # 다리 너머의 둑과 집들
    bank = four("#a8bc94", "#94bc88", "#a87078", "#2c3868")
    ink(VIEW.floor(EAST, DEEP, 600, 150, 16), bank)
    ink(VIEW.floor(-600, DEEP, 600 + QUAY, 150, 16), bank)
    put(VIEW.side(EAST, DEEP, 150, 16), "#a89c94")
    put(VIEW.side(QUAY, DEEP, 150, 16), "#a89c94")
    VIEW.box(layer, EAST + 10, 250, 16, 80, 30, 56, "#c8a890")
    VIEW.box(layer, EAST + 6, 160, 16, 60, 84, 70, "#a4ac98")
    ink(VIEW.side(EAST + 6, 188, 18, 20, 42), mix("#5c6c80", "#ffd078", on), keep=True)
    VIEW.box(layer, 20, 170, 16, 64, 90, 60, "#d0b490")

    # 다리: 안쪽 둥근 면, 앞면, 테돌, 갓돌
    near, back = arc(NEAR), arc(DEEP)
    put(VIEW.side(EAST, NEAR, DEEP - NEAR, SPRING), "#a89480")
    put(VIEW.side(QUAY, NEAR, DEEP - NEAR, SPRING), "#a89480")
    for k in range(18):
        a, b, c, d = near[k], near[k + 1], back[k + 1], back[k]
        put(VIEW.face(a, b, c, d), "#b8a088")
    hole = VIEW.face((QUAY, NEAR, -4), *near, (EAST, NEAR, -4))
    TOP = 112
    wall = VIEW.wall(QUAY - 60, NEAR, 500, TOP) - hole
    put(wall, "#bca48c")
    for k, (z, n) in enumerate(((14, 0), (30, 1), (46, 0), (62, 1), (78, 0), (94, 1))):
        put(VIEW.line((QUAY - 60, NEAR, z), (EAST + 200, NEAR, z)) & wall, "#a48c7c", keep=True)
        for j in range(16):
            sx = QUAY - 50 + j * 26 + 13 * n
            put(VIEW.line((sx, NEAR, z), (sx, NEAR, z + 16)) & wall, "#a48c7c", keep=True)
    outer = arc(NEAR, WIDE + 9)
    ringed = VIEW.face((QUAY - 9, NEAR, 0), *outer, (EAST + 9, NEAR, 0)) - hole
    put(ringed, "#d8c4a4")
    for k in range(1, 18):
        put(VIEW.line(near[k], outer[k]) & ringed, "#a48c7c", keep=True)
    VIEW.rail(layer, upright(QUAY - 60, NEAR - 2, 500, 8, TOP), "#dcc4a0")
    for k in range(QUAY - 60, EAST + 100, 8):   # 돌다리가 드리우는 그늘. 아치만큼 비운다
        inside = [z for x0, _, z in arc(NEAR, WIDE, 60) if k - 1 <= x0 <= k + 9]
        low = max(inside) + 1 if inside else 0
        layer.solids.append((k, NEAR + 0.5, low, 8, DEEP - NEAR - 1, TOP + 6 - low))

    # 다리 밑의 등
    hang = lambda shape, color, **o: ink(VIEW.stand(shape, *under[:2]), color, **o)    # 자리를 알려야 물에 제자리로 비친다
    ux, uy = (int(v) for v in VIEW.at(*under))
    top = int(VIEW.at(under[0], under[1], SPRING + (WIDE ** 2 - (under[0] - MID) ** 2) ** 0.5)[1])
    hang(rect(ux, top - 1, 1, uy - top), four("#5c4840", "#5c4840", "#4c3040", "#2c2440"), keep=True)
    hang(rect(ux - 2, uy - 3, 5, 6), mix("#e0c8a0", "#ffe090", on), keep=True, glow=0.8 * on)
    hang(rect(ux - 2, uy - 4, 5, 1) | rect(ux - 2, uy + 3, 5, 1), "#4c3438", keep=True)

    # 오른쪽 집. 덧창과 저녁에 켜지는 창 하나
    VIEW.box(layer, EAST, 28, 0, 120, 44, 14, "#8c8484")
    VIEW.box(layer, EAST, 28, 14, 120, 44, 92, "#949c84")
    VIEW.rail(layer, upright(EAST - 2, 27, 124, 7, 104), "#f0dcb8")
    VIEW.rail(layer, upright(EAST, 27.5, 120, 5, 12), "#e0c8a8")
    put(VIEW.wall(EAST + 13, 27, 22, 34, 48), "#f0dcb8")
    ink(VIEW.wall(EAST + 16, 27, 16, 28, 51), mix(four("#7098a8", "#6c9cb0", "#a87880", "#34406c"), "#ffc468", on), glow=0.5 * on)
    put(VIEW.wall(EAST + 23, 27, 2, 28, 51), "#f0dcb8", keep=True)
    VIEW.panels(layer, upright(EAST + 3, 27, 10, 34, 48), 2, "#8c5c50")
    VIEW.panels(layer, upright(EAST + 35, 27, 10, 34, 48), 2, "#8c5c50")
    layer.stamp(still(CATTAIL, {"g": "#6cac58", "G": "#f08ca0", "r": "#a85c44"}), *(int(v) for v in VIEW.at(EAST + 24, 24, 42)))
    ink(VIEW.side(EAST, 40, 13, 24, 50), mix(four("#5c7888", "#587c90", "#805c70", "#2c3860"), "#f0a858", on), glow=0.4 * on)

    # 찻집
    put(VIEW.floor(-200, -70, 200 + QUAY, 90, 16), "#b8a490")
    for a in (-46, -30, -12, 6):
        put(VIEW.line((-200, a, 16), (QUAY, a, 16)), "#a08c80", keep=True)
    put(VIEW.side(QUAY, -70, 142, 16), "#988478")
    VIEW.rail(layer, ((QUAY, -70, 13), (QUAY, 72, 13), (QUAY, 72, 17), (QUAY, -70, 17)), "#e0ccac", foot=False)
    layer.solids.append((-200, -70, 0, 200 + QUAY, 142, 16))
    VIEW.box(layer, -100, FRONT, 16, 100 + QUAY - 4, 46, 74, "#e4dcb8")
    VIEW.panels(layer, upright(-100, FRONT, 100 + QUAY - 4, 24, 16), 24, "#3c7c78")
    VIEW.rail(layer, upright(-100, FRONT, 100 + QUAY - 4, 4, 40), "#a86848")
    inside = mix(four("#7c6858", "#806c5c", "#8c5c50", "#584048"), "#ffd488", on)
    ink(VIEW.wall(-8, FRONT, 52, 30, 44), inside, glow=0.5 * on)
    ink(VIEW.wall(-8, FRONT, 52, 3, 62), mix("#584440", "#c88450", on), keep=True)      # 찬장
    for k, c in enumerate(("#d85c4c", "#f0e4c8", "#5c9c98", "#f0e4c8", "#d8a048")):
        sx, sy = (int(v) for v in VIEW.at(-4 + k * 6 + (k > 2) * 14, FRONT, 65))
        ink(rect(sx, sy - 3, 3, 4), mix(mix(c, "#584440", 0.35), c, on), keep=True)
    kx, ky = (int(v) for v in VIEW.at(17, FRONT, 43))
    skin = {k: mix(mix(c, "#806468", 0.22), c, on) for k, c in {"k": "#4c3440", "s": "#f0c098", "p": "#f0a088", "w": "#f4ead0", "g": "#5c8c6c"}.items()}
    layer.stamp(still(KEEPER, {**skin, "e": INK}), kx + (1 if clock.wave(2) > 0.6 else 0), ky, shine=(*skin.values(), INK))  # 안에 있어 등을 켜면 밝다
    put(VIEW.line((-8, FRONT, 44), (-8, FRONT, 74)) | VIEW.line((44, FRONT, 44), (44, FRONT, 74)), "#a86848", keep=True)
    VIEW.box(layer, -12, FRONT - 7, 38, 60, 7, 5, "#c08458")                           # 내다 놓은 판매대
    px, py = (int(v) for v in VIEW.at(36, FRONT - 6, 43))
    layer.stamp(still(POT, {"h": "#4c3c40", "t": "#788c98"}), px, py)
    ink(VIEW.wall(52, FRONT, 22, 54, 16), mix(four("#5c4c48", "#64544c", "#744848", "#443444"), "#f0b468", on), glow=0.4 * on)
    put(VIEW.wall(49, FRONT, 3, 58, 16) | VIEW.wall(74, FRONT, 3, 58, 16) | VIEW.wall(49, FRONT, 28, 4, 70), "#a86848")
    a, b = VIEW.at(52, FRONT, 70), VIEW.at(74, FRONT, 50)                                  # 발
    nx, ny, wide = int(a[0]), int(a[1]), int(b[0]) - int(a[0])
    put(rect(nx, ny, wide, 15), "#3c6c94")
    for k in range(3):
        sway = int(round(0.8 * clock.wave(3, -k * 0.12)))
        put(rect(nx + k * 6 + sway, ny + 15, 6, 5 - (k == 1)), "#3c6c94")
        if k:
            put(rect(nx + k * 6, ny + 14, 1, 4), "#284c70", keep=True)
    word = blank(16, 16)
    letters.write(word, "차", 2, 2, "#f4ead0")
    layer.stamp(word, nx + wide // 2 + 1, ny + 16, shine=("#f4ead0",))
    sign = [["#7c5044"] * 26 for _ in range(15)]                                          # 글자 속의 작은 틈이 메워지지 않게 바탕까지 찍는다
    letters.write(sign, "찻집", 2, 1, "#fff0c8")
    slope, _, _, right = gable(-100, FRONT, 90, 100 + QUAY - 4, 46, 34, 7)
    layer.solids.extend(attic(-100, FRONT, 90, 100 + QUAY - 4, 46, 34))
    layer.solids.append((-106, FRONT - 7, 84, 200, 7, 5))
    put(VIEW.face(*right), "#d8cca8")
    roof = VIEW.face(*slope)
    put(roof, "#5c7488")
    for k in range(1, 5):                                                                 # 기와의 줄
        t = k / 5
        a = [slope[0][i] + (slope[1][i] - slope[0][i]) * t for i in range(3)]
        b = [slope[3][i] + (slope[2][i] - slope[3][i]) * t for i in range(3)]
        put(VIEW.line(a, b) & roof, "#48607c", keep=True)
    VIEW.rail(layer, upright(-106, FRONT - 7, 113 + QUAY - 4, 4, 78), "#7c5444")
    VIEW.rail(layer, upright(-106, FRONT + 23, 113 + QUAY - 4, 6, 122), "#48607c")
    VIEW.box(layer, 0, FRONT - 11, 70, 38, 3, 21, "#7c5044")
    layer.stamp(sign, *(int(v) for v in VIEW.at(19, FRONT - 11, 71)), shine=("#fff0c8",))
    # 처마 끝의 둥근 종이등
    hang = lambda shape, color, **o: ink(VIEW.stand(shape, *lamp[:2]), color, **o)
    lx, ly = (int(v) for v in VIEW.at(*lamp))
    hang(rect(lx, ly - 13, 1, 7), "#4c3438", keep=True)
    hang(ellipse(lx + 0.5, ly, 6, 7), mix("#8c4c3c", "#c86c3c", on), keep=True)
    hang(ellipse(lx + 0.5, ly, 5, 6), mix(four("#f0b058", "#f4b860", "#f0a050", "#f0a050"), "#ffe49c", on), keep=True, glow=0.9 * on)
    hang(rect(lx - 2, ly - 7, 5, 1) | rect(lx - 2, ly + 6, 5, 1), "#4c3438", keep=True)
    hang(rect(lx - 4, ly - 2, 9, 1) | rect(lx - 4, ly + 2, 9, 1), mix("#d08c40", "#ffc460", on), keep=True)
    # 부둣가의 긴 걸상
    VIEW.box(layer, 6, -14, 24, 44, 9, 3, "#c08458")
    for a in (9, 44):
        VIEW.box(layer, a, -13, 16, 3, 7, 8, "#8c5c44", edge=False)
    cx, cy = (int(v) for v in VIEW.at(24, -10, 27))
    layer.stamp(still(CAT_UP if clock.wave(1, 0.55) > 0.8 else CAT, {"w": "#f4ece0", "o": "#e0a060", "e": INK, "p": "#f0a088"}), cx, cy, shine=(INK,))
    # 김
    wisp(layer, px - 4, py - 5, 13, four("#f4ece0", "#e8f0f0", "#ffd8b8", "#e8d0b0"), thick=2.6, sway=1.6, times=3)
    pool = VIEW.floor(QUAY, -60, EAST - QUAY, 1300)
    layer.set_water(Shape(0, 0, _seen(layer, pool)), strength=0.5, ripple=0.9)
    bx, by = (int(v) for v in VIEW.at(167, 84))
    seen = Shape(0, 0, _seen(layer, pool)) - rect(bx - 23, by - 3, 46, 9)
    rings(layer, bx, by + 2, mix(tones[2], "#ffffff", 0.2), reach=52, times=2, count=2, flat=0.2, within=seen)
    # 등과 창에서 물로 길게 늘어진 불빛. 아래로 갈수록 끊긴다
    if on > 0.15:
        for sx, y0, y1, wide in ((ux, 104, 141, 5), (int(VIEW.at(EAST + 24, 27)[0]), 129, 144, 9)):
            for y in range(y0, y1):
                far_down = (y - y0) / (y1 - y0)
                n = float(clock.noise(sx, y / 2.6, 8, 0, 41))
                if n < 0.22 + 0.28 * far_down:                      # 아래로 갈수록 성기다
                    continue
                w = int(round(wide * (0.55 + 0.9 * (n - 0.3)) * (1 - 0.3 * far_down)))
                x0 = sx - w // 2 + int(round(1.4 * np.sin(y / 2.3 + 2 * np.pi * clock.cycle(3)) * (0.3 + far_down)))
                dash = rect(x0, y, w, 1) & seen
                tone = mix(four("#5c8c98", "#5c8c98", "#a87c84", "#3c5890"), "#ffcc78", on * (0.95 if far_down < 0.45 else 0.6))
                layer.paint(Shape(dash.x, dash.y, dash.mask), paper(tone), plane=True, keep=True, glow=0.4 * on)
    return scene


def _seen(layer, pool):
    """물이 드러난 도트. 위에 칠한 것은 뺀다."""
    out = np.zeros((H, W), bool)
    y0, y1, x0, x1 = max(pool.y, 0), min(pool.y + pool.h, H), max(pool.x, 0), min(pool.x + pool.w, W)
    out[y0:y1, x0:x1] = pool.mask[y0 - pool.y:y1 - pool.y, x0 - pool.x:x1 - pool.x]
    level = (np.abs(layer.spot[..., 2]) < 0.05) & (layer.turned[..., 2] > 0.9)
    return out & level


def act(stage):
    clock = stage.clock
    state = clock.beat((13, "stand"), (3, "sit"), (24, "doze"), (4, "sit"), (13, "stand"), (3, "sit"), (28, "tea"), (3, "sit"), (9, "stand"))
    nod = {"doze": 1 if clock.wave(4) > 0.3 else 0, "tea": 1 if clock.wave(3) > 0.75 else 0, "stand": 0, "sit": 0}[state]
    stage.stand(boatman(state, nod), 167, 84, 1.7 * (clock.wave(2) > 0), gain=stage.clock.blend((0.0, 1.14), (0.86, 1.14), (0.93, 1.35)))
