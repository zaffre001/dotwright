"""처음 그리는 주제 셋: 눈 오는 밤 골목의 포장마차.

색을 먼저 나눈다. 골목은 모두 푸른 면이고 따뜻한 색은 포장마차와 그 앞의 눈에만 쓴다.
"""
import numpy as np
from dotwright import *
from dotwright.brief import Brief
from dotwright.stamp import rows

W, H = 224, 126
LOOP = Loop(seconds=4, fps=12)
BRIEF = Brief(
    sentence="이 골목에서 여기만 따뜻하다.",
    keep=("안에서 빛나는 주황 천막", "천막에 비친 두 사람의 등", "내리는 눈"),
    drop={"간판과 메뉴": "글자는 다 읽히거나 하나도 없어야 한다", "불 켜진 창": "여기만 따뜻하다는 말이 깨진다", "벽돌과 창틀": "골목은 어두운 면이면 된다"},
    push="건물은 더 어둡고 높게, 천막은 등불보다 밝게",
    size=(W, H), colors=63,
)
WALL = ramp("#2c3468", "#3a4480", steps=2)
CITY = ramp("#46528e", steps=1)
PANE = ramp("#1e2450", "#8494cc", steps=2)
TARP = ramp("#b8402c", "#d8542c", "#f0703a", steps=3)
ROOF = ramp("#a03038", "#c84438", steps=2)
WOOD = ramp("#2a1c30", "#5a3426", "#a86c3c", steps=3)
POLE = ramp("#181c40", "#7484bc", steps=2)
paper = lambda color: Material(ramp(color, steps=1), base=0, unlit=True)  # 빛을 따지지 않고 이 색 그대로
PAIR = """
...........................................
.........................................##
............######......................###
...........########.........######.......###
...........########........########......##.
...........########........########.....###.
...........########........########.....###.
............######........########....###..
.........##########........######.....###..
......###############.....########...####..
....##################..###########.####...
...####################################....
..####################################.....
..###################################......
.###################################.......
.##################..###############.......
.##################...##############.......
.##################...##############.......
.##################...##############.......
..#################...##############.......
..#################....#############.......
..#################....#############.......
...################....############........
...###############.....############........
....#############.......##########.........
...###############.....############........
.....##.......##.........##.....##.........
.....##.......##.........##.....##.........
"""  # 어깨를 맞대고 한 덩어리가 된 두 사람. 따로 떼면 항아리로 보인다


def cut(art, x, y):
    lines = rows(art)
    return Shape(x, y, np.array([[c == "#" for c in row.ljust(max(map(len, lines)), ".")] for row in lines]))


def snowcap(points, thick, seed):
    """지붕을 덮은 눈. 두께가 자리마다 다르고 끝이 처마 밖으로 조금 넘친다."""
    xs = np.arange(points[0][0], points[-1][0] + 1)
    top = np.interp(xs, *zip(*points))
    lump = thick * (0.45 + 1.1 * value_noise(xs / 11, 0, seed)) * np.minimum(1, np.minimum(xs - xs[0] + 1, xs[-1] - xs + 1) / 8)
    y0 = int((top - lump).min()) - 1
    ys = np.arange(y0, int(top.max()) + 4)[:, None]
    hang = 1.2 * (value_noise(xs / 6, 0, seed + 3) > 0.55)
    return Shape(int(xs[0]), y0, (ys >= np.rint(top - lump)) & (ys <= np.rint(top + hang)))


def build(clock):
    flicker = 1 + 0.06 * (clock.noise(1, 0, 6, seed=4) - 0.5)
    scene = Scene(W, H, seed=3, clock=clock,
                  sky=Sky(stops=((0.0, "#3a4684"), (1.0, "#3a4684"))),
                  light=Light(sky="#8c9ce0", ground="#8c9ce0", key_intensity=0, ambient=1.0, occlusion=0, fog="#4a5890", bloom=0.3, bands=12))

    far = scene.layer("far", depth=500, fog=0.1)
    for x, w, top in ((60, 26, 52), (84, 20, 38), (102, 30, 58), (130, 22, 46), (150, 30, 62)):
        far.paint(rect(x, top, w, H), Material(CITY, base=0), plane=True)
    air = scene.layer("air", depth=300)
    snow(air, 46, "#8c9cd0", 1, falls=1, seed=1)

    back = scene.layer("back", depth=120)
    back.paint(polygon((0, 0), (52, 0), (52, 92), (0, 96)), Material(WALL, base=0), plane=True)
    back.paint(polygon((52, 0), (72, 14), (72, 88), (52, 92)), Material(WALL, base=1), plane=True)
    back.paint(polygon((166, 30), (W, 18), (W, 96), (166, 90)), Material(WALL, base=0), plane=True)
    back.paint(polygon((150, 40), (166, 30), (166, 90), (150, 86)), Material(WALL, base=1), plane=True)
    back.paint(snowcap(((164, 30), (W + 4, 17)), 5, 8), paper("#8090cc"), plane=True)
    back.paint(snowcap(((149, 41), (166, 30)), 3, 9), paper("#6272b4"), plane=True)
    for x, y, w, h in ((9, 12, 12, 16), (30, 15, 11, 15), (10, 46, 11, 15), (186, 42, 13, 14), (207, 38, 12, 15)):
        back.paint(rect(x, y, w, h), Material(PANE, base=0), plane=True)
        back.paint(rect(x - 1, y + h, w + 2, 2), Material(PANE, base=1), plane=True)

    s = scene.layer("play")
    x = np.arange(W)
    line = 91 + 2.5 * value_noise(x / 34, 0, 5) - 4 * smoothstep(40, 0, x) - 3 * smoothstep(190, W, x)
    ground = below(line, H)
    s.paint(ground, paper("#7484c4"), plane=True)
    s.paint(spill((W, H), (30, 112, 46, 7), (196, 116, 44, 6), seed=12) & ground, paper("#5f70b2"), plane=True)

    # 포장마차. 기둥 넷이 지붕을 받치고 천은 지붕에서 늘어진다
    scene.lamps.append(Lamp(104, 60, "#ffb050", radius=86, intensity=3.0 * flicker, z=6))
    inside = polygon((64, 56), (150, 54), (148, 99), (66, 100))
    for shape, color in ((((100, 106, 60, 8), (140, 108, 32, 10)), "#b890c0"), (((104, 102, 44, 5), (138, 106, 22, 8)), "#f4ac8c"), (((137, 102, 13, 5),), "#ffd89c")):
        s.paint(spill((W, H), *shape, seed=14) & ground, paper(color), z=0.2, plane=True)  # 눈에 고인 불빛
    for px, py in ((158, 121), (150, 116), (154, 111), (146, 107)):  # 여기로 온 발자국
        s.paint(rect(px, py, 4, 2), paper("#a87498"), z=0.3, plane=True)
    s.paint(inside, paper("#ffd070"), z=0, plane=True)
    s.paint(polygon((120, 54), (150, 54), (149, 64), (120, 66)), paper("#f0a048"), z=1, plane=True)
    s.paint(rect(120, 86, 29, 14), paper("#c86c38"), z=8, plane=True)
    s.paint(rect(120, 84, 29, 3), paper("#fff0b8"), z=8, plane=True)
    folds = ((62, 71, 0), (71, 91, 1), (91, 95, 0), (95, 117, 2), (117, 123, 0))
    hem = lambda at: 97 + 2.2 * value_noise(at / 7, 0, 31)
    ys = np.arange(H)[:, None]
    for a, b, tone in folds:
        at = np.arange(a, b)
        fold = Shape(a, 0, (ys >= 54) & (ys < np.rint(hem(at))))
        s.paint(fold, Material(TARP, base=tone / 2, through=0.7), z=20, plane=True, face=(fold.grid()[1] > 68 + tone * 3).astype(int))
    pair = cut(PAIR, 70, 68)
    s.paint(pair, Material(TARP, base=0, through=0.12), z=21, plane=True, face=flat(pair))
    s.paint(polygon((121, 54), (132, 54), (128, 66), (125, 76), (126, 93), (121, 96)), Material(TARP, base=0.5, through=0.2), z=22, plane=True)  # 걷어 놓은 천
    for px in (63, 149):
        s.paint(rect(px, 52, 2, 48), Material(WOOD, base=0), z=24, plane=True)
    eaves = ((56, 57), (64, 54), (88, 56.5), (106, 55), (128, 57), (149, 53), (158, 56))
    ridge_line = ((70, 41), (86, 42), (106, 39.5), (126, 41), (143, 39))
    roof = polygon(*ridge_line, *eaves[::-1])
    s.paint(roof, Material(ROOF, base=0, through=0.2), z=28, plane=True, face=flat(roof))
    for k, (a, b) in enumerate(zip(eaves, eaves[1:])):  # 처마 끝의 늘어진 천
        flap = polygon(a, b, (b[0], b[1] + 5), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 8), (a[0], a[1] + 5))
        s.paint(flap, Material(ROOF, base=k % 2, through=0.3), z=30, plane=True, face=flat(flap))
    drift = snowcap(((62, 48), (86, 46), (106, 43.5), (126, 45), (152, 47)), 9, 25)
    s.paint(drift, paper("#a4b4e4"), z=32, plane=True)
    s.paint(drift & drift.moved(-1, -3), paper("#e4eafc"), z=32, plane=True)
    wisp(s, 138, 77, 17, "#fffaf0", thick=3.4, times=1, z=10)
    s.paint(polygon((131, 76), (145, 76), (143, 84), (133, 84)), paper("#6c3c38"), z=12, plane=True)

    # 가로등. 차가운 빛이라야 천막이 더 따뜻해 보인다
    s.paint(polygon((189, 8), (192, 8), (193, 103), (189, 103)), Material(POLE, base=0), z=16, plane=True)
    s.paint(polygon((189, 8), (190, 8), (190, 103), (189, 103)), Material(POLE, base=1), z=16, plane=True, keep=True)
    s.paint(polygon((174, 31), (189, 34), (189, 36), (174, 33)), Material(POLE, base=0), z=16, plane=True)
    s.paint(rect(172, 33, 9, 3), paper("#f0f4ff"), z=16, plane=True, keep=True)
    for a, b, sag in (((190, 11), (0, 2), 12), ((190, 15), (0, 12), 14), ((192, 11), (W + 20, 4), 3)):
        s.paint(rope(a, b, sag)[0], Material(POLE, base=0), z=16, plane=True, keep=True)
    scene.beams += [Beam(polygon((173, 37), (181, 37), (206, 106), (150, 106)), "#a8c0ff", 0.07, "play"),
                    Beam(polygon((175, 37), (179, 37), (190, 106), (164, 106)), "#a8c0ff", 0.07, "play")]

    front = scene.layer("front", depth=-60)
    snow(front, 34, "#dce4fc", 1, falls=2, seed=5)
    snow(front, 14, "#ffffff", 2, falls=3, drift=12, seed=7)
    return scene
