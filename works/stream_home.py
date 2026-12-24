"""위에서 본 마을 지도. 땅은 글자로 적고, 집과 나무는 발밑 줄이 있는 레이어에 세워 인물이 뒤로 지나갈 수 있게 한다."""
import numpy as np
from dotwright import *
from dotwright.brief import Brief
import moves

LOOP = Loop(seconds=6, fps=10)
PLAN = """
ggggggggggggwwwg
gggggggggggwwwgg
ggggggggggwwwwgg
ggggggggggwwwggg
gggggggggwwwgggg
gggggggggwwwgggg
gggggggggwwwwggg
gggggpggggwwwggg
gggggpppppwwwppp
ggggggggggwwwwgg
ggggggggggwwwwgg
"""
CELL = 16
LAND = Field(PLAN, CELL, wobble=4, seed=5)
W, H = LAND.width, LAND.height
BRIEF = Brief(
    sentence="개울 하나만 건너면 집이다.",
    keep=("길을 끊고 흐르는 개울", "통나무 다리", "연기 나는 집"),
    drop={"풀잎과 꽃": "풀밭은 두 면이면 된다", "울타리와 밭": "집으로 가는 길이 묻힌다", "이웃집": "집은 하나여야 가고 싶다"},
    push="개울을 길의 두 배로 넓게, 집은 사람 키의 세 배로",
    size=(W, H), colors=40,
)
MAP = Topdown(front=H)


LEAF = ramp("#2c6048", "#468a50", "#74b058", "#a8d068", steps=4)
SHADE = ramp("#24504a", "#346a50", steps=2)
PINE = ramp("#23504e", "#34705a", "#5a9a64", "#8cc070", steps=4)
TRUNK = Material(ramp("#6c4440", "#8c5a40", steps=2), base=1)
HOUSE = dict(x=22, y=57, w=78, d=40, h=36, rise=26)
DOOR = 80
WAY = ((W + 20, 32), (104, 32), (DOOR + 8, 34), (DOOR + 8, 54))  # 걷는 길. (오른쪽, 안쪽)


def house(layer):
    x, y, w, d, h, rise = HOUSE.values()
    put = lambda shape, color, **o: layer.paint(shape, paper(color), plane=True, **o)
    put(MAP.wall(x, y, w, h), "#6c4440")
    for k in range(5):  # 통나무 벽. 한 개가 여섯 도트이고 위쪽에 볕을 받는다
        put(MAP.wall(x, y, w, 5, 1 + k * 6.4), "#a87448")
        put(MAP.wall(x, y, w, 2, 4 + k * 6.4), "#c48c50")
        for end in (x - 2, x + w - 3):  # 귀틀 끝
            put(MAP.wall(end, y, 5, 5, 1 + k * 6.4), "#d8a868")
    put(MAP.wall(x, y, w, 3), "#8c8478")
    put(MAP.wall(DOOR - 2, y, 20, 31), "#4a3038")
    put(MAP.wall(DOOR, y, 16, 29), "#ffd878")
    put(MAP.wall(DOOR, y, 16, 6), "#f0a850")
    put(MAP.wall(DOOR + 11, y, 5, 29), "#8c5a40")  # 안으로 열린 문
    put(MAP.wall(38, y, 24, 18, 10), "#4a3038")
    for a in (40, 51):
        put(MAP.wall(a, y, 9, 14, 12), "#ffd878")
    front, *_ = gable(x, y, h, w, d, rise, over=4)
    slope = MAP.face(*front)
    put(slope, "#a86c54")
    rows = 6
    for quad, chance, row in boards(front, rows, 8, seed=4, uneven=0):  # 너와. 아랫단에 그늘이 지고 옆 장과는 한 도트 틈이 난다
        a, b, c, e = quad
        put(MAP.face(*quad), ("#a06650", "#a86c54", "#b47a5c")[int(chance * 3)])
        if e[0] < front[2][0]:
            put(MAP.line(e, c) & slope, "#8c5a40", keep=True)
    for row in range(rows):
        t = row / rows
        low = tuple(p + (q - p) * t for p, q in zip(front[0], front[1])), tuple(p + (q - p) * t for p, q in zip(front[3], front[2]))
        put(MAP.line(*low), "#6c4440", keep=True)
    left, ridge_at = front[0], front[1]
    for px in (left[0] - 1, left[0] + w + 6):  # 박공널
        put(MAP.face((px, *left[1:]), (px + 3, *left[1:]), (px + 3, *ridge_at[1:]), (px, *ridge_at[1:])), "#6c4440")
    put(MAP.wall(ridge_at[0] - 2, ridge_at[1], w + 12, 4, ridge_at[2] - 1), "#7c5040")
    put(MAP.wall(37, y + 24, 14, 21, h + 13), "#948c84")
    put(MAP.wall(37, y + 24, 5, 21, h + 13), "#aca498")
    put(MAP.wall(35, y + 24, 18, 4, h + 33), "#5c5458")


def bridge(put, water):
    a, b, y, d = 152, 214, 29, 21
    put(MAP.floor(a, y - 7, b - a, 8) & water, "#2c6484")  # 물에 드리운 그늘
    put(MAP.wall(a, y, b - a, 5), "#4a3038")
    for quad, chance, k in boards(((a, y, 5), (b, y, 5), (b, y + d, 5), (a, y + d, 5)), 9, 1, seed=7):
        (x0, *_), (x1, *_) = quad[0], quad[1]
        put(MAP.floor(x0, y, x1 - x0, d, 5), "#7c5040")
        put(MAP.floor(x0, y, x1 - x0 - 1, d, 5), "#b88454" if chance > 0.5 else "#a87448")


def build(clock):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#7cb05c"), (1, "#7cb05c"))),
                  light=Light(sky="#a8c8f0", ground="#6c7c70", key="#fff0c8", key_intensity=1.0, azimuth=125, elevation=48, ambient=0.75, occlusion=0.3, bloom=0, bands=8))
    g = scene.layer("ground")
    put = lambda shape, color, **o: g.paint(shape, paper(color), plane=True, **o)
    xs, ys = np.meshgrid(np.arange(W), np.arange(H))
    grass_land = LAND.area("g")
    put(grass_land, "#84b45c")
    put(grass_land & Shape(0, 0, fbm(xs / 44, ys / 26, 8, 2) > 0.55), "#78a854")
    put(LAND.area("p"), "#e0c088")
    put(LAND.rim("p", 2), "#c49c68")
    water, bank = LAND.sunken("w", 6)
    put(bank, "#8c6c4c")
    put(water, "#4c98b8")
    put(Shape(0, 4, bank.mask[:-4]) & water, "#3c80a4")
    river = LAND.mask("w")
    t = clock.cycle()
    for k in range(7):  # 물살. 흐르는 쪽으로 내려가며 길어졌다 짧아진다
        at = (k * 0.37 + t) % 1
        y = int(-8 + at * (H + 16))
        inside = [x for x in range(W) if 0 <= y < H and river[y, x]]
        if len(inside) > 20:
            x = inside[0] + 6 + int((len(inside) - 24) * hash2(k, 0, 3))
            put((rect(x, y, 11, 1) | rect(x + 3, y + 1, 9, 1)) & water, "#84c4d4")
    bridge(put, water)
    for x, y, rx, ry in ((63, 57, 46, 5), (124, 6, 20, 6), (18, 3, 26, 7), (222, 110, 15, 5), (242, 84, 17, 5)):
        put(MAP.pool((W, H), x, y, rx, ry, seed=x) & grass_land, "#5c8c4c")

    house(scene.layer("home", base=H - HOUSE["y"]))
    for name, x, base, w, h, seed in (("tree a", 124, H - 4, 36, 38, 3), ("tree b", 20, H - 2, 46, 46, 8)):
        crown(scene.layer(name, base=base), x, base, w, h, Material(LEAF, base=0), TRUNK, seed=seed)
    for name, x, base, high, seed in (("pine a", 222, H - 110, 46, 2), ("pine b", 242, H - 82, 54, 5)):
        conifer(scene.layer(name, base=base), x, base, high, high * 0.6, Material(PINE, base=0), clump=(1.8, 2.8), seed=seed)
    wisp(scene.layer("smoke", depth=-10), 44, MAP.at(0, HOUSE["y"] + 24, HOUSE["h"] + 38)[1], 30, "#e8ece8", thick=4, sway=2.5, wave=18, times=2)
    return scene


def act(stage):
    legs = np.cumsum([0] + [np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(WAY, WAY[1:])])
    gone = stage.clock.cycle() * 1.25 * legs[-1]  # 집에 들어간 뒤 잠깐 비어 있다
    if gone >= legs[-1]:
        return
    x, y = MAP.at(*(np.interp(gone, legs, [p[k] for p in WAY]) for k in (0, 1)))
    step = int(stage.clock.time * 8) % 4
    up = gone > legs[-2]
    stage.put(moves.view("back") if up else moves.MOVES["walk"][1][step], x, y - (step % 2 if up else 0), flip=not up)
