"""편지를 나르는 마을. 땅은 글자로 적고, 집과 나무는 저마다 발밑 줄이 있는 레이어에 세워 게임에서 앞뒤로 지나가게 한다."""
import numpy as np
from dotwright import *

LOOP = Loop(seconds=4, fps=8)
CELL = 16
# g 풀밭, p 길, w 물, h 윗마을(솟은 땅), q 윗마을의 길, s 모래
PLAN = """
hhhhhhhhhhhhhhhhhhgggggggggggggg
hhhhhhhhhhhhhhhhhhhggggggggggggg
hhhhhhhhhhhhhhhhhhhggggggwwwgggg
hhhhhhhhqqqqhhhhhhhgggggwwwwwggg
hhhhhhhqqqqqqhhhhhggggggwwwwwwgg
hhhhhhhhqqhhhhhhhggggggswwwwwwgg
hhhhhhhhqqhhhhhhggggggggswwwwwgg
ggggggggppggggggggggggggggswwggg
ggggggggppggggggggpppppppgwwgggg
ggggggggppppppppppppppppppwwpppp
gggggggpppppppppppppggggppwwpppp
gggggggppggggggggppggggggggwwggg
gggggggppggggggggppgggggggggwwgg
ggggggpppggggggggpppggggggggwwgg
gggppppppgggggggggpppgggggggwwgg
gggpppppgggggggggggpppppggggwwgg
ggggggggggggggggggggpppppgggwwgg
gggggggggggggggggggggggggggwwwgg
ggggggggggggggggggggggggggwwwwgg
gggggggggggggggggggggggggggwwggg
"""
LAND = Field(PLAN, CELL, wobble=4, seed=7)
W, H = LAND.width, LAND.height
HIGH = 26  # 윗마을의 높이
MAP = Topdown(front=H)
LEAF = ramp("#2c6048", "#468a50", "#74b058", "#a8d068", steps=4)
PINE = ramp("#23504e", "#34705a", "#5a9a64", "#8cc070", steps=4)
RUST = ramp("#7c3838", "#b4543c", "#e08844", "#f8b860", steps=4)
TRUNK = Material(ramp("#6c4440", "#8c5a40", steps=2), base=1)
ROCK = Material(ramp("#78625c", "#8a7064", "#9a806e", "#aa907a", steps=4), base=0)
STAIR = (145, 118)  # 계단의 가운데와 발밑 줄
BRIDGE = (412, 156, 48, 24)  # 다리의 왼쪽 끝, 위쪽 줄, 길이, 폭
# (이름, 가운데 x, 발밑 줄, 폭, 벽 높이, 지붕 높이, 지붕 색, 벽 색, 문의 자리)
HOUSES = (("post", 82, 250, 60, 34, 24, ("#c4483c", "#a4383c", "#dc6450"), ("#f0e0c0", "#d8c0a0"), 0),
          ("blue", 236, 142, 54, 33, 22, ("#4c70a8", "#3c5888", "#6890c0"), ("#f0e4d0", "#d0bca8"), -8),
          ("green", 356, 250, 58, 33, 24, ("#5c8c5c", "#48704c", "#78a870"), ("#e8d0a8", "#c8a880"), 8))
TREES = (("a", 30, 300, 50, 52, 3, LEAF), ("b", 196, 222, 46, 48, 8, LEAF), ("c", 176, 306, 54, 56, 11, RUST), ("d", 330, 118, 44, 46, 5, LEAF),
         ("e", 300, 318, 48, 50, 14, LEAF), ("f", 494, 132, 44, 46, 21, LEAF), ("g", 24, 214, 40, 42, 17, LEAF), ("h", 484, 300, 48, 50, 26, RUST), ("i", 390, 316, 40, 42, 30, LEAF))
PINES = (("a", 24, 66, 48, 2), ("b", 50, 46, 42, 5), ("c", 256, 60, 46, 7), ("d", 232, 36, 40, 9), ("e", 346, 56, 46, 12), ("f", 372, 30, 38, 15), ("g", 498, 66, 46, 19), ("h", 200, 44, 38, 23))
ROCKS = ((214, 268, 26, 18), (268, 276, 22, 15), (236, 292, 18, 12))  # 이끼 낀 이웃이 섞여 있는 바위들


def house(layer, x, base, w, h, rise, roof, wall, door, lit=False):
    """회벽에 나무 기둥, 너와지붕. 지붕이 벽보다 네 도트씩 나와 그 밑이 그늘진다."""
    left, y, glass = x - w // 2, H - base, "#ffd878" if lit else "#a8d4e0"
    put = lambda shape, color, **o: layer.paint(shape, paper(color), plane=True, **o)
    put(MAP.wall(left - 1, y, w + 2, h), "#5c3c3c")
    put(MAP.wall(left + 1, y, w - 2, h - 1, 1), wall[0])
    put(MAP.wall(left + 1, y, w - 2, 7, h - 7), wall[1])
    put(MAP.wall(left - 1, y, w + 2, 4), "#8c8478")
    for a in (left, left + w - 4):
        put(MAP.wall(a, y, 4, h), "#8c5a40")
    d = x + door - 6
    put(MAP.wall(d - 2, y, 16, 25), "#5c3c3c")
    put(MAP.wall(d, y, 12, 23), "#a86c48")
    put(MAP.wall(d, y, 4, 23), "#c08454")
    put(MAP.wall(d + 9, y, 2, 2, 8), "#f8cc50")
    for a in (left + 8, left + w - 20):
        if abs(a + 6 - (d + 6)) < 15:
            continue
        put(MAP.wall(a, y, 13, 14, 10), "#5c3c3c")
        put(MAP.wall(a + 1, y, 5, 12, 11), glass)
        put(MAP.wall(a + 7, y, 5, 12, 11), glass)
        put(MAP.wall(a - 1, y, 15, 3, 8), "#8c5a40")
    front, *_ = gable(left, y, h, w, 18, rise, over=3)
    slope = MAP.face(*front)
    put(slope, roof[0])
    for quad, chance, row in boards(front, 5, 7, seed=x, uneven=0):
        put(MAP.face(*quad), roof[0] if chance < 0.7 else roof[2])
    for row in range(6):
        t = row / 5
        low = tuple(p + (q - p) * t for p, q in zip(front[0], front[1])), tuple(p + (q - p) * t for p, q in zip(front[3], front[2]))
        put(MAP.line(*low), roof[1], keep=True)
    a, b = front[0], front[1]
    for px in (a[0] - 1, a[0] + w + 6):
        put(MAP.face((px, *a[1:]), (px + 3, *a[1:]), (px + 3, *b[1:]), (px, *b[1:])), roof[1])
    put(MAP.wall(b[0] - 2, b[1], w + 12, 4, b[2] - 1), roof[1])


def build(clock, lit=False):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#84b45c"), (1, "#84b45c"))),
                  light=Light(sky="#a8c8f0", ground="#6c7c70", key="#fff0c8", key_intensity=1.0, azimuth=125, elevation=48, ambient=0.75, occlusion=0.3, bloom=0, bands=8))
    g = scene.layer("ground")
    put = lambda shape, color, **o: g.paint(shape, paper(color), plane=True, **o)
    xs, ys = np.meshgrid(np.arange(W), np.arange(H))
    blot = lambda seed, much: Shape(0, 0, fbm(xs / 44, ys / 26, seed, 2) > much)
    put(rect(0, 0, W, H), "#84b45c")
    put(blot(8, 0.55), "#78a854")
    put(LAND.area("s").grown(3), "#ecd8a0")
    put(LAND.area("p"), "#e0c088")
    put(LAND.rim("p", 2), "#c49c68")
    water, bank = LAND.sunken("w", 6)
    put(bank, "#8c6c4c")
    put(water, "#4c98b8")
    put(Shape(0, 4, bank.mask[:-4]) & water, "#3c80a4")
    river, t = LAND.mask("w"), clock.cycle()
    for k in range(9):
        at = (k * 0.37 + t) % 1
        y = int(118 + at * (H - 110))
        inside = [x for x in range(380, W) if 0 <= y < H and river[y, x]]
        if len(inside) > 20:
            x = inside[0] + 5 + int((len(inside) - 22) * hash2(k, 0, 3))
            put((rect(x, y, 10, 1) | rect(x + 3, y + 1, 8, 1)) & water, "#84c4d4")
    top, wall = LAND.raised("hq", HIGH)
    crag(g, wall, ROCK, size=26, squash=0.7, slope=(0.4, 0.85), cuts=(0.3, 0.55, 0.85), seed=4)
    put(wall - wall.moved(0, -4), "#5c4c58")
    put(top, "#94bc64")
    put(top & blot(12, 0.55), "#88b05c")
    put(top - top.moved(0, -3), "#b4d078")
    put(LAND.area("q", HIGH), "#e8cc94")
    put(LAND.rim("q", 2, high=HIGH), "#c49c68")
    sx, foot = STAIR
    for k in range(6):  # 돌계단. 위 단부터 칠한다
        z = 5 - k
        put(rect(sx - 13, foot - 6 - z * 5, 26, 7), "#8a7064")
        put(rect(sx - 13, foot - 6 - z * 5, 26, 3), "#d4bc98")
        put(rect(sx - 13, foot - 6 - z * 5, 3, 7), "#6c5a58")
    bx, by, bw, bd = BRIDGE
    put(rect(bx, by + bd, bw, 6) & water, "#2c6484")
    put(rect(bx, by, bw, bd + 4), "#5c3c3c")
    for k in range(bw // 5 + 1):
        put(rect(bx + k * 5, by + 1, 4, bd) & rect(bx, by, bw, bd + 4), "#b88454" if hash2(k, 1, 7) > 0.5 else "#a87448")
    for x, base, rx, ry in ((82, 250, 38, 6), (236, 142, 34, 6), (356, 250, 36, 6), *((x + 3, b - 1, w * 0.4, 5) for _, x, b, w, *_ in TREES), *((x + 2, b - 1, 12, 4) for _, x, b, *_ in PINES), *((x + 1, y + h / 2, w * 0.6, 4) for x, y, w, h in ROCKS)):
        put(MAP.pool((W, H), x, H - base, rx, ry, seed=int(x)), "#5c8c4c")
    for k, (x, y) in enumerate(LAND.spots("g", 26, 44, seed=3)):  # 꽃은 셋씩 모여 핀다
        color = ("#fff4dc", "#f8a0a8", "#f8cc50")[k % 3]
        for dx, dy in ((0, 0), (5, 3), (-3, 5)):
            put(rect(x + dx, y + dy, 2, 2), color, keep=True)

    for name, x, base, w, h, rise, roof, wall_, door in HOUSES:
        house(scene.layer(f"house {name}", base=base), x, base, w, h, rise, roof, wall_, door, lit)
    for name, x, base, w, h, seed, leaf in TREES:
        crown(scene.layer(f"tree {name}", base=base), x, base, w, h, Material(leaf, base=0), TRUNK, seed=seed)
    for name, x, base, high, seed in PINES:
        conifer(scene.layer(f"pine {name}", base=base), x, base, high, high * 0.6, Material(PINE, base=0), clump=(1.8, 2.8), seed=seed)
    for k, (x, y, w, h) in enumerate(ROCKS):
        boulder(scene.layer(f"rock {k}", base=y + h / 2), x, y, w, h, Material(ramp("#6c6468", "#8c8480", "#aca498", "#c8c0b0", steps=4), base=0), seed=40 + k)
    return scene


def solid(scene):
    """걸을 수 없는 자리. 화면의 도트로 잰다: 물, 절벽, 그리고 물건들의 밑동."""
    ys, xs = np.mgrid[0:H, 0:W]
    top, wall = LAND.raised("hq", HIGH)
    out = LAND.mask("w").copy()
    cliff = np.zeros((H, W), bool)
    cliff[wall.y:wall.y + wall.h, wall.x:wall.x + wall.w] = wall.mask[:H, :W]
    out |= cliff | np.roll(cliff, -2, 0)
    sx, foot = STAIR
    out[foot - 40:foot + 2, sx - 12:sx + 12] = False
    bx, by, bw, bd = BRIDGE
    out[by + 2:by + bd, bx - 4:bx + bw + 4] = False
    out[by - 3:by + 2, bx:bx + bw] = out[by + bd:by + bd + 5, bx:bx + bw] = True
    for _, x, base, w, *_ in HOUSES:
        out[base - 20:base, x - w // 2 - 2:x + w // 2 + 2] = True
    for spots, rx, ry in (([(x, b) for _, x, b, *_ in TREES], 7, 4), ([(x, b) for _, x, b, *_ in PINES], 7, 4)):
        for x, b in spots:
            out |= ((xs - x) / rx) ** 2 + ((ys - b + 2) / ry) ** 2 < 1
    for x, y, w, h in ROCKS:
        out |= ((xs - x) / (w * 0.55)) ** 2 + ((ys - y - h * 0.2) / (h * 0.42)) ** 2 < 1
    return out
