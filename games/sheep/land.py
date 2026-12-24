"""판의 풍경. 글자 지도 하나를 하늘에 뜬 작은 섬으로 그린다.

칸은 규칙에만 있다. 그림에서는 칸의 윤곽을 녹이고 흔들어 풀밭이 되게 하고, 칸이 만나는 모서리에만 작은 풀포기를 두어 은은하게 알린다.
나무와 울타리는 하나씩 다른 레이어에 그린다. 게임이 깊이 순서대로 겹쳐 양과 목동을 제대로 가린다.
"""
import json
import re
from pathlib import Path

import numpy as np

from dotwright import *
from dotwright.color import from_oklab, to_linear, to_oklab, to_srgb
from dotwright.noise import hash2, value_noise
from dotwright.palette import tidy

HERE = Path(__file__).resolve().parent
W, H = 320, 200
C = 16          # 한 칸. 화면에서는 폭 32, 높이 16의 마름모가 된다
HIGH = 10       # 한 단의 높이
WAYS = {"up": (0, 1), "right": (1, 0), "down": (0, -1), "left": (-1, 0)}
BACK = {"up": "down", "right": "left", "down": "up", "left": "right"}
LEVELS = json.loads(re.search(r"/\* 판 \*/(.*?)/\* 끝 \*/", (HERE / "rules.js").read_text(encoding="utf-8"), re.S)[1])


class Board:
    """글자 지도에서 칸을 읽는다. rules.js의 read와 같은 일을 한다."""

    def __init__(self, level):
        rows = level["map"]
        self.h, self.w = len(rows), max(map(len, rows))
        self.cells, self.high = {}, {}
        for j, row in enumerate(rows):
            for x, c in enumerate(row):
                if c != " ":
                    y = self.h - 1 - j
                    self.cells[x, y] = "." if c in "@s" else "c" if c == "S" else c
                    self.high[x, y] = int(level["high"][j][x]) if "high" in level else 0
        self.walls = set()
        for (x, y), c in self.cells.items():
            for way, (dx, dy) in WAYS.items():
                if c == "p" and self.cells.get((x + dx, y + dy)) != "p" and [x, y, way] not in level.get("gates", []):
                    self.walls.add(self.edge(x, y, way))
        self.walls |= {self.edge(*f) for f in level.get("fence", [])}
        # 가운데를 화면의 가운데에 놓는다. 발밑의 (0, 0)이 놓이는 자리
        mid = [(x + y + 1, (x - y) / 2) for x, y in self.cells]
        left, right = min(m[0] for m in mid) - 1, max(m[0] for m in mid) + 1
        top, low = min(m[1] for m in mid) - 0.5, max(m[1] for m in mid) + 0.5
        dx, dy = level.get("shift", [0, 0])
        self.view = Iso(round(W / 2 - (left + right) / 2 * C) + dx, round(104 - (top + low) / 2 * C) + dy)

    @staticmethod
    def edge(x, y, way):
        """칸의 변 하나를 (x, y, 방향)으로. 방향 x는 x를 따라가는 변(뒤쪽 변), y는 y를 따라가는 변(오른쪽 변)이다."""
        return {"up": (x, y + 1, "x"), "down": (x, y, "x"), "right": (x + 1, y, "y"), "left": (x, y, "y")}[way]

    def spot(self, x, y):
        """칸의 한가운데가 놓이는 화면의 자리."""
        return self.view.at((x + 0.5) * C, (y + 0.5) * C, self.high.get((x, y), 0) * HIGH)


XS, YS = np.meshgrid(np.arange(W), np.arange(H))


def slide(a, down):
    out = np.zeros_like(a)
    if down >= 0:
        out[down:] = a[:len(a) - down]
    else:
        out[:down] = a[-down:]
    return out


def cover(view, cells, z=0, wobble=2.0, seed=0, share=0.5):
    """칸들이 화면에서 덮는 땅. 모서리는 둥글고 윤곽은 자리마다 흔들린다. share가 작을수록 칸 밖으로 넓게 번진다."""
    shake = lambda s: (0.7 * value_noise(XS / 15, YS / 11, seed + s) + 0.3 * value_noise(XS / 6, YS / 5, seed + s + 9) - 0.5) * 2 * wobble
    gx, gy = view.ground(XS + 0.5 + shake(1), YS + 0.5 + z + shake(2))
    u, v = gx / C, gy / C
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    weigh = lambda f: (0.5 * (0.5 - f) ** 2, 0.75 - f ** 2, 0.5 * (0.5 + f) ** 2)
    across, along = weigh(u - iu - 0.5), weigh(v - iv - 0.5)
    grid = np.zeros((64, 64))
    for x, y in cells:
        grid[y + 20, x + 20] = 1
    total = np.zeros((H, W))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            total += grid[np.clip(iv + dy + 20, 0, 63), np.clip(iu + dx + 20, 0, 63)] * across[dx + 1] * along[dy + 1]
    return total > share


def away(mask):
    """땅에서 떨어진 거리. 화면의 세로는 땅에서 두 배로 멀다."""
    inner = np.pad(mask, 1)
    rim = mask & ~(inner[:-2, 1:-1] & inner[2:, 1:-1] & inner[1:-1, :-2] & inner[1:-1, 2:])
    ys, xs = np.indices(mask.shape)
    out = np.full(mask.shape, 1e9)
    for y, x in zip(*np.nonzero(rim)):
        out = np.minimum(out, (xs - x) ** 2 + 4.0 * (ys - y) ** 2)
    return np.where(mask, 0, np.sqrt(out))


REACH = 150  # 이만큼 큰 공이 못 들어가는 홈은 메운다


def spread(mask, most, seed):
    """섬의 가장자리를 칸 밖으로 넓힌다. 자리마다 넓이가 달라 칸의 줄이 윤곽에 드러나지 않는다. 좁게 팬 곳은 메운다."""
    wide = mask | (away(mask) < most * np.clip(1.5 * value_noise(XS / 26, YS / 17, seed) - 0.25, 0, 1))
    grown = away(np.pad(wide, REACH + 4)) < REACH
    return (away(~grown) >= REACH)[REACH + 4:-REACH - 4, REACH + 4:-REACH - 4] | wide


def drop(mask, deep):
    """땅의 앞쪽 가장자리에서 아래로 드러난 벽. deep은 칸마다의 깊이다."""
    deep = np.broadcast_to(np.rint(deep), (W,))
    out = np.zeros_like(mask)
    for k in range(1, int(deep.max()) + 1):
        out |= slide(mask, k) & (deep >= k)
    return out & ~mask


def right_side(mask):
    """앞쪽 가장자리가 오른쪽 위로 올라가는 칸들. 그 밑의 벽은 오른쪽을 본다."""
    on = np.nonzero(mask.any(0))[0]
    low = np.interp(np.arange(W), on, H - 1 - mask[::-1].argmax(0)[on])
    wide = np.pad(low, 10, mode="edge")
    behind, ahead = (np.mean([wide[10 + k * way:10 + k * way + W] for k in range(1, 10)], 0) for way in (-1, 1))
    return ahead < behind


# 때와 철마다의 빛깔 ----------------------------------------------------------------
# 재질의 색은 흰 빛 아래의 색이고, 해와 그늘의 색이 그것을 물들인다. 하늘과 구름만 보이는 색 그대로다.
SUMMER = dict(
    toward=(1.0, 0.3, -1.15), sun="#fff0c4", power=0.85, shade="#a8b8e4", dim=0.5,
    grass="#8cbc58", blot="#7cb054", edge="#b4d46c", lip="#5c9448", mark="#6ea04a", straw="#dcc084", straw2="#ccac70",
    soil=("#a87450", "#7c5448"), rock=("#5c5468", "#7c7080", "#a09098", "#bcaca8"), stone=("#94785c", "#b4946c", "#dcc090"), boulder=("#746c7c", "#9c949c", "#ccc4bc"),
    leaf=("#1f5a50", "#2f7f4c", "#5ea83e", "#a9d154"), pine=("#23504e", "#34705a", "#5a9a64", "#8cc070"), trunk="#7c4c3c",
    water=("#80d0c8", "#54b0c4", "#3c90b4"), foam="#e8f8f0", wood="#d0a06c", bloom=("#fff8e8", "#f8c84c"),
    sky=((0, "#58acd8"), (0.5, "#84c8e0"), (1, "#b4e0e4")), far=("#8cccE4", "#a4d8e8", "#c4e8ec"), cloud=("#a8d4e8", "#d4ecf0", "#fcfcf4"),
)
TIMES = {
    "noon": SUMMER,
    "spring": {**SUMMER, "toward": (1.2, 0.45, -1.1), "sun": "#fff0d4", "power": 0.75, "shade": "#b8b8ec", "dim": 0.56,
               "grass": "#a0cc68", "blot": "#90c060", "edge": "#d0e884", "lip": "#68a458", "mark": "#7cb054", "leaf": ("#a85484", "#dc84a8", "#f8b4cc", "#fee0e4"), "trunk": "#7c5048",
               "bloom": ("#fcc4d8", "#fff4e0"), "sky": ((0, "#98d0e4"), (0.5, "#c8e4e4"), (1, "#fce8d8")), "far": ("#bcdce4", "#d0e4e4", "#ece8e0"), "cloud": ("#e0c8d8", "#f8e0e0", "#fffaf0")},
    "stream": {**SUMMER, "toward": (1.3, 0.1, -1.0), "sun": "#ffe4a4", "power": 0.95, "shade": "#a8b0dc", "dim": 0.48,
               "grass": "#98b850", "blot": "#88ac4c", "edge": "#c8d468", "lip": "#648c40", "mark": "#789c44", "leaf": ("#2c5c4c", "#4c8444", "#8cac3c", "#d0d058"),
               "bloom": ("#ffe07c", "#f09040"), "sky": ((0, "#64b4b8"), (0.5, "#a4d0b8"), (1, "#f4e4a8")), "far": ("#94c8b8", "#b8d8b4", "#dce0b0"), "cloud": ("#dcc898", "#f4e0a8", "#fff8d8")},
    "autumn": {**SUMMER, "keep": 0.54, "wood": "#8c5c50", "toward": (1.4, 0.35, -0.95), "sun": "#ffc078", "power": 1.0, "shade": "#b498c8", "dim": 0.5,
               "grass": "#c4a850", "blot": "#b4944c", "edge": "#e8cc6c", "lip": "#8c7444", "mark": "#a08444", "straw": "#f8e4a8", "straw2": "#e8cc8c", "leaf": ("#84343c", "#c04c34", "#e88438", "#fcc45c"), "trunk": "#6c4040",
               "stone": ("#8c6c6c", "#b08c80", "#e0bca0"), "bloom": ("#f8e0c0", "#d0503c"), "sky": ((0, "#9c80a4"), (0.5, "#c4a0b0"), (1, "#ecc8b8")), "far": ("#b494ac", "#c4a4b4", "#d4b4b8"), "cloud": ("#a884a4", "#d8b0b4", "#f8dcc8")},
    "night": {**SUMMER, "toward": (0.9, 0.4, -1.2), "sun": "#a8bcf4", "power": 0.34, "shade": "#7c8cd8", "dim": 0.34,
              "grass": "#74a478", "blot": "#689870", "edge": "#98c494", "lip": "#4c7460", "mark": "#548464", "leaf": ("#18344c", "#24505c", "#3c7470", "#6ca48c"), "trunk": "#5c4850",
              "bloom": ("#f4f4ff", "#ffe08c"), "sky": ((0, "#1c2250"), (0.5, "#2c3870"), (1, "#4c5c98")), "far": ("#242c5c", "#303c74", "#3c4a88"), "cloud": ("#3c4884", "#5464a0", "#8494c8")},
    "snow": {**SUMMER, "toward": (1.2, 0.4, -1.0), "sun": "#ffe0d0", "power": 0.62, "shade": "#b4bcf0", "dim": 0.6,
             "grass": "#d4dcf0", "blot": "#c4d0ec", "edge": "#fcfcff", "lip": "#a8b4dc", "mark": "#b0bce0", "straw": "#dcc49c", "straw2": "#ccb08c", "soil": ("#94746c", "#705c68"),
             "leaf": ("#4c6c84", "#7ca0a8", "#ccdcec", "#ffffff"), "pine": ("#34606c", "#5c8c8c", "#ccdcec", "#ffffff"), "trunk": "#6c4c50", "boulder": ("#7c7890", "#a8a8c0", "#fcfcff"),
             "water": ("#d8f0f8", "#b4dcf0", "#98cce8"), "bloom": ("#e8505c", "#e8505c"), "sky": ((0, "#a4a8dc"), (0.5, "#d0c0e0"), (1, "#fcd8d0")), "far": ("#b8b4e0", "#ccc0e0", "#e0cce0"), "cloud": ("#ccb8dc", "#ecd4e0", "#fff4ec")},
}
BLOSSOM = ("..ff...\n.ffff..\n..ff...", "ff..\nff..", ".ff.\n.ff.")
CLOVER = """
......LLLL...LLLL.....
..LLLLLLLLl.LLLLLLl...
.LLLLLLwwLllLLLLLLll..
.lLLLLLwwLllLLwwLLll..
..llLLLLLllLLLwwLLLLL.
.LLLLlllllLLLLLLlLLLLl
LLLwwLLlLLLLLlllLwwLLl
lLLwwLLlLwwLLLllLwwLll
.llLLLllLwwLLLlgllllg.
..gllllglLLLllgggggg..
....ggg..gllllg.......
"""
STUBBLE = """
.....gg.....gg........
....gggg...gggg..gg...
..gg............gggg..
.gggg...gg............
.......gggg...gg......
.............gggg.....
"""


def scene_of(level, seed=0, props=True):
    b, tint = Board(level), TIMES[level["time"]]
    V = b.view
    bulbs = ()
    if level["time"] == "night":  # 우리의 뒤쪽 모서리 말뚝에 건 등
        px, py = min((x for x, y in b.cells if b.cells[x, y] == "p")), max((y for x, y in b.cells if b.cells[x, y] == "p"))
        b.lamp = (px * C, (py + 1) * C)
        bulbs = (Bulb(px * C + 14, (py + 1) * C - 12, 40, "#ffb868", 96, 1.15),)
    rays = Rays(V, toward=tint["toward"], sun=tint["sun"], power=tint["power"], shade=tint["shade"], dim=tint["dim"], bulbs=bulbs, step=0.1)
    s = Scene(W, H, sky=Sky(stops=((0, "#000000"), (1, "#000000"))), rays=rays)
    land = s.layer("land")
    put = lambda mask, color, z=0, **o: land.paint(V.lay(Shape(0, 0, mask), z), matte(color), plane=True, **o)
    raw = lambda mask, color, **o: land.paint(Shape(0, 0, mask), matte(color), plane=True, **o)
    blot = lambda k, much, a=44, d=20: fbm(XS / a, YS / d, seed + k, 2) > much

    every, kinds = set(b.cells), lambda letters: {c for c, k in b.cells.items() if k in letters}
    # 섬의 밑동. 가운데로 갈수록 깊다
    top = spread(cover(V, every, 0, 1.6, seed, share=0.2), 13, seed + 60)
    top = np.maximum.accumulate(top, 0) & np.maximum.accumulate(top[::-1], 0)[::-1]  # 옆구리가 패어 흙이 끼어 보이지 않게 세로로 메운다
    cols, x = np.nonzero(top.any(0))[0], np.arange(W)
    a, e = cols.min(), cols.max()
    u = np.abs((x - (a + e) / 2) / ((e - a) / 2))
    deep = 9 + 22 * np.clip(1 - u ** 1.5, 0, 1) * (0.55 + 0.9 * value_noise(x / 13, 3, seed)) + 5 * value_noise(x / 5, 9, seed)
    body = drop(top, deep)
    side = np.broadcast_to(right_side(top), body.shape)
    crag(land, Shape(0, 0, body), Material(ramp(*tint["rock"], steps=4), base=0), size=24, squash=0.8, slope=(0.45, 0.9), cuts=(0.3, 0.58, 0.86), seed=seed + 4)
    soil = drop(top, 9 + 4 * value_noise(x / 11, 1, seed) + 2 * value_noise(x / 4, 1, seed + 1))
    raw(soil & ~side, tint["soil"][0])
    raw(soil & side, tint["soil"][1])

    levels = sorted(set(b.high.values()))
    for h in levels:
        up, z = {c for c in every if b.high[c] >= h}, h * HIGH
        here = top if h == 0 else cover(V, up, z, 1.6, seed + h, share=0.42) | (slide(top, -z) & cover(V, up, z, 1.6, seed + h, share=0.3) & ~cover(V, every - up, z, 0, 0, share=0.4))
        if h:
            wall = drop(here, HIGH)
            turn = np.broadcast_to(right_side(here), wall.shape)
            raw(wall & ~turn, tint["stone"][1])
            raw(wall & turn, tint["stone"][0])
            put(drop(here, HIGH + 3) & ~wall & top, tint["lip"], z - HIGH)
        raw(drop(here, 2 + 3.4 * value_noise(x / 3.1, 2, seed + h)), tint["lip"])
        put(here, tint["grass"], z)
        put(here & blot(5 + h, 0.55), tint["blot"], z)
        put(here & ~slide(here, -2), tint["edge"], z)

    pen = cover(V, kinds("p"), b.high[min(kinds("p"))] * HIGH, 1.2, seed + 40, share=0.55)
    b.pen = slide(pen, -b.high[min(kinds("p"))] * HIGH)  # 우리의 짚. 채도를 낮출 때 빼놓는다
    put(pen, tint["straw"])
    put(pen & blot(50, 0.52, 13, 7), tint["straw2"])

    wet = kinds("w=")
    if wet:
        flow = wet | {(x, y - 1) for x, y in wet if (x, y - 1) not in b.cells and y == 0}
        pool = cover(V, flow, 0, 2.2, seed + 21, share=0.44) & top
        put(pool, tint["water"][0])
        for k, (r, w) in enumerate(((3, 1.5), (7, 3))):
            land.paint(V.lay(Shape(0, 0, pool).inner(r, w, 3 + k)), matte(tint["water"][1 + k]), plane=True)
        raw(pool & ~slide(pool, 4) & slide(top, 4), tint["soil"][1])
        b.brim = pool & ~slide(top, -1)  # 물이 섬 끝에 닿은 곳. 여기서 떨어진다
        b.brim[:-1] &= ~b.brim[1:]
    ice = kinds("i")
    if ice:
        pond = cover(V, ice, 0, 2.0, seed + 21, share=0.5)
        put(pond, tint["water"][0])
        land.paint(V.lay(Shape(0, 0, pond).inner(2, 1, 3)), matte(tint["water"][1]), plane=True)
        land.paint(V.lay(Shape(0, 0, pond & (((XS + YS * 1.2 + 6 * value_noise(XS / 20, YS / 9, 3)) % 46) < 9)).inner(1)), matte(tint["water"][0]), plane=True)
        raw(pond & ~slide(pond, 2), tint["water"][2])
    for x, y in kinds("="):
        bridge(land, V, tint, x, y)

    # 칸이 만나는 모서리의 풀포기
    walk = every - wet
    for x in range(b.w + 1):
        for y in range(b.h + 1):
            four = [(x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y)]
            if all(c in walk for c in four) and len({b.high[c] for c in four}) == 1 and not all(b.cells[c] == "p" for c in four):
                z, icy = b.high[x, y] * HIGH, all(b.cells[c] == "i" for c in four)
                px, py = (int(np.floor(v)) for v in V.at(x * C, y * C, z))
                land.paint(V.lay(rect(px - 2, py - 1, 4, 1) | rect(px - 1, py, 2, 1), z), matte(tint["water"][2] if icy else tint["mark"]), plane=True, keep=True)
    flowers(land, b, tint, seed)
    if props:
        dress(s, b, tint, seed)
    return s, b


def flowers(land, b, tint, seed):
    """섬의 가장자리에 모여 핀 꽃. 칸의 한가운데를 비켜 난다."""
    V, rng = b.view, np.random.default_rng(seed + 77)
    edge = [c for c, k in sorted(b.cells.items()) if k == "." and sum((c[0] + dx, c[1] + dy) in b.cells for dx, dy in WAYS.values()) < 4]
    for k in rng.permutation(len(edge))[:5]:
        x, y = edge[k]
        out = [(dx, dy) for dx, dy in WAYS.values() if (x + dx, y + dy) not in b.cells][0]
        for j in range(3):
            u, v = x + 0.5 + out[0] * 0.5 + rng.uniform(-0.45, 0.45) * abs(out[1]) * 1.6, y + 0.5 + out[1] * 0.5 + rng.uniform(-0.45, 0.45) * abs(out[0]) * 1.6
            sx, sy = V.at(u * C, v * C, b.high[x, y] * HIGH)
            land.stamp(still(BLOSSOM[1 + j % 2], {"f": tint["bloom"][j % 2]}, edge=False), int(sx), int(sy))


def bridge(land, V, tint, x, y):
    """물을 건너는 널다리. 양 끝이 땅에 걸친다."""
    x0, y0, long, wide = x * C - 5, y * C + 1, C + 10, C - 2
    V.box(land, x0, y0, 0, long, wide, 2, tint["wood"], edge=False)
    for k, (quad, luck, _) in enumerate(boards(rug(x0, y0, long, wide, 2), 7, seed=3)):
        land.paint(V.face(*quad), matte(hues(tint["wood"], 3)[k % 3]), plane=True)
        land.paint(V.line(quad[0], quad[3]), matte(lift(tint["wood"], -0.14)), plane=True, keep=True)


def dress(s, b, tint, seed):
    """섬 위에 선 것들. 하나에 레이어 하나."""
    V = b.view
    for (x, y), c in sorted(b.cells.items(), key=lambda q: q[0][0] - q[0][1]):
        z = b.high[x, y] * HIGH
        sx, sy = V.at((x + 0.5) * C, (y + 0.5) * C, z)
        k, name = seed * 7 + x * 13 + y * 5, f"{x},{y}"
        if c == "T":
            layer = s.layer("tree " + name)
            crown(layer, sx, int(sy) + 2, 32, 36, Material(ramp(*tint["leaf"], steps=4), base=0), Material(ramp("#5c3830", tint["trunk"], steps=2)), seed=k)
            layer.solids[:] = [Ball((x + 0.5) * C, (y + 0.5) * C, z + 21, (12, 10, 13)), ((x + 0.5) * C - 1.5, (y + 0.5) * C - 1.5, z, 3, 3, 12)]
        elif c == "P":
            layer = s.layer("tree " + name)
            layer.paint(rect(int(sx) - 2, int(sy) - 6, 4, 8), Material(ramp("#5c3830", tint["trunk"], steps=2)), plane=True)
            conifer(layer, sx, int(sy) - 1, 40, 25, Material(ramp(*tint["pine"], steps=4), base=0), clump=(1.8, 2.8), seed=k)
            layer.solids.append(Ball((x + 0.5) * C, (y + 0.5) * C, z + 16, (8, 8, 17)))
        elif c == "R":
            layer = s.layer("rock " + name)
            rock(layer, sx, int(sy) + 5, 23, 15, Material(ramp(*tint["boulder"], steps=3), base=0), seed=k)
            layer.solids.append(((x + 0.22) * C, (y + 0.22) * C, z, C * 0.56, C * 0.56, 9))
        elif c == "c":
            green = {"L": "#6cb858", "l": "#4c9450", "g": "#38784c", "w": "#fff4f8"}
            s.layer("clover " + name).stamp(still(CLOVER, green, edge=False), int(sx), int(sy) + 6)
            s.layer("stubble " + name).stamp(still(STUBBLE, {"g": tint["lip"]}, edge=False), int(sx), int(sy) + 4)
    for x, y, way in sorted(b.walls, key=lambda e: (e[0] - e[1], e)):
        fence(s, b, tint, x, y, way)
    if hasattr(b, "lamp"):  # 뒤쪽 모서리 말뚝에 걸린 등
        layer, (x, y) = s.layer("lamp"), b.lamp
        V.box(layer, x - 1.5, y - 1.5, 0, 3, 3, 17, tint["wood"], edge=False, keep=True)
        sx, sy = (int(np.floor(v)) for v in V.at(x, y, 17))
        layer.paint(rect(sx - 1, sy - 2, 9, 2), paper("#5c4048"), plane=True, keep=True)
        layer.paint(rect(sx + 4, sy, 5, 2) | rect(sx + 4, sy + 7, 5, 1), paper("#5c4048"), plane=True, keep=True)
        layer.paint(rect(sx + 4, sy + 2, 5, 5), paper("#ffc868"), plane=True, keep=True)
        layer.paint(rect(sx + 5, sy + 3, 3, 3), paper("#fff4c0"), plane=True, keep=True)


def fence(s, b, tint, x, y, way):
    """변 하나의 울타리. 말뚝 둘과 가로대 둘."""
    V, layer = b.view, s.layer(f"fence {x},{y},{way}")
    near = [(x, y), (x, y - 1)] if way == "x" else [(x, y), (x - 1, y)]
    z = max(b.high.get(c, 0) for c in near if b.cells.get(c) == "p") * HIGH
    x, y = x * C, y * C
    put = lambda shape, color: layer.paint(shape, matte(color), plane=True, keep=True)
    for up in (3, 7):
        put(V.wall(x, y, C, 2, z + up) if way == "x" else V.side(x, y, C, 2, z + up), tint["wood"])
        layer.solids.append((x, y, z + up, C, 1, 2) if way == "x" else (x, y, z + up, 1, C, 2))
    for px, py in ((x, y), (x + C, y)) if way == "x" else ((x, y + C), (x, y)):
        V.box(layer, px - 1, py - 1, z, 2, 2, 11, tint["wood"], edge=False, keep=True)


def flats(stops, n):
    """하늘의 빛깔을 n장의 면으로 나눈다."""
    at, tones = [t for t, _ in stops], np.array([[int(c[k:k + 2], 16) for k in (1, 3, 5)] for _, c in stops], float)
    return [[int(round(np.interp((k + 0.5) / n, at, tones[:, i]))) for i in range(3)] for k in range(n)]


def hexed(color):
    return [int(color[k:k + 2], 16) for k in (1, 3, 5)]


def puff(size, balls, tones, floor=None, seed=0):
    """구름 하나. 부푼 공을 뒤에서 앞으로 겹치고, 공마다 밝은 면과 그늘진 가장자리로만 나눈다. floor에서 반듯하게 잘려 바닥이 된다."""
    w, h = size
    xs, ys = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    ball = lambda x, y, r: ((xs - x) / r) ** 2 + ((ys - y) / (r * 0.9)) ** 2 < 1
    out = np.zeros((h, w, 4), np.uint8)
    for x, y, r in balls:
        out[ball(x, y, r)] = [*hexed(tones[1]), 255]
        out[ball(x, y, r) & ball(x - r * 0.2, y - r * 0.24, r)] = [*hexed(tones[2]), 255]
    if floor is not None:
        line = floor - 3 - 3 * value_noise(xs / 11, 0, seed)
        out[ys >= floor] = 0
        out[(out[..., 3] > 0) & (ys > line)] = [*hexed(tones[0]), 255]
    return clean(out, small=9)


def clean(image, small=6):
    """네 도트가 안 되는 조각을 이웃에 붙인다."""
    colors, index = np.unique(image.reshape(-1, 4), axis=0, return_inverse=True)
    index = np.where(image[..., 3] > 0, index.reshape(image.shape[:2]), -1)
    out = tidy(index, np.zeros(index.shape, bool), colors[:, :3] / 255.0, small=small)
    return np.where((out >= 0)[..., None], colors[out], 0).astype(np.uint8)


def cumulus(w, h, tones, seed=0):
    """크게 부푼 구름. 봉우리 하나가 높고 양옆으로 낮아진다. 봉우리의 자리는 가운데를 비킨다."""
    peak, balls, rows = w * (0.34 + 0.32 * hash2(seed, 1, 7)), [], max(2, round(h / 15))
    for row in range(rows):  # 위의 작은 봉우리부터 아래의 넓은 자락까지
        t = row / (rows - 1)
        half, y = w * (0.13 + 0.33 * t), h * (0.26 + 0.6 * t)
        middle = peak + (w / 2 - peak) * t
        n = max(2, int(np.ceil(half / (h * 0.17))))
        for k in np.argsort([hash2(k, row, seed + 4) for k in range(n)]):
            r = h * (0.2 + 0.1 * hash2(k, row, seed + 5)) * (1.1 - 0.1 * t)
            x = middle + half * ((k + 0.5) / n * 2 - 1) + 4 * (hash2(k, row, seed + 6) - 0.5)
            balls.append((float(np.clip(x, r, w - r)), float(max(y + h * 0.1 * (hash2(k, row, seed + 7) - 0.5), r * 0.92)), r))
    return puff((w, h), balls, tones, floor=h - 1, seed=seed)


def sky_of(time, seed=0):
    """섬 뒤의 하늘 한 장. 넓은 면 몇 장과 지평선에 깔린 구름, 먼 섬 두엇."""
    tint = TIMES[time]
    n = 9
    bend = YS + 9 * (value_noise(XS / 70, 0, seed + 2) - 0.5) + 4 * (value_noise(XS / 23, 0, seed + 3) - 0.5)
    out = np.array(flats(tint["sky"], n), np.uint8)[np.clip((bend / H * n).astype(int), 0, n - 1)]
    put = lambda mask, tone: out.__setitem__(mask, hexed(tone))
    if time == "night":
        moon = lambda dx, dy, r: (XS - 268 - dx) ** 2 + (YS - 40 - dy) ** 2 < r * r
        put(moon(0, 0, 15), "#dcdcf0")
        put(moon(-2, -2, 12.5) & moon(0, 0, 15), "#fcf8ec")
        for dx, dy, r in ((-6, -3, 3.4), (3, 4, 2.6), (4, -6, 2)):
            put(moon(dx, dy, r), "#dcdcf0")
    for x, y, r, groves in ((40, 114, 21, ((-0.45, 0.3, 11), (-0.12, 0.2, 7), (0.42, 0.26, 5))), (285, 137, 13, ((0.3, 0.34, 8), (-0.3, 0.24, 4)))):  # 멀리 떠 있는 다른 섬. 하늘빛에 잠겨 윤곽만 보인다
        u = (XS - x) / r
        rise = y - np.max([tall * np.sqrt(np.clip(1 - ((u - at) / wide) ** 2, 0, 1)) for at, wide, tall in groves], axis=0) - 2 * np.clip(1 - u ** 2, 0, 1)
        root = y + r * 0.9 * np.clip(1 - np.abs(u + groves[0][0] * 0.5), 0, 1) ** 0.9 * (0.6 + 0.7 * value_noise(XS / (r * 0.28), 0, seed + x))
        body = (np.abs(u) < 1) & (YS >= rise) & (YS < np.maximum(root, y + 2))
        put(body, tint["far"][0])
        put(body & (YS >= y - 2) & (YS < y + 1), tint["far"][1])
    for row, (level, big) in enumerate(((160, 14), (173, 17))):
        put(bank(level, big, seed + row), blend(tint["sky"][2][1], tint["cloud"][2], (0.3, 0.6)[row]))
    out = clean(np.dstack([out, np.full((H, W), 255, np.uint8)]))
    if time == "night":
        for k in range(44):  # 별은 네 도트보다 작지 않다. 밝은 것은 십자로 빛난다
            x, y = int(W * hash2(k, 0, 31)), 3 + int(112 * hash2(k, 1, 31) ** 1.3)
            if np.hypot(x - 268, y - 40) > 24:
                out[np.abs(XS - x) + np.abs(YS - y) <= 1 if k % 8 == 7 else (XS >= x) & (XS < x + 2) & (YS >= y) & (YS < y + 2)] = [*hexed(("#5c6cb0", "#8c9cdc", "#f4f0ff")[k % 8 // 3]), 255]
    return out


def bank(level, big, seed):
    """아래에 깔린 구름 바다의 한 겹."""
    out = YS > level + 3
    for k in range(-1, W // 15 + 2):
        r = big * (0.55 + 0.75 * hash2(k, 1, seed + 8))
        out |= ((XS - k * 15 - 9 * hash2(k, 2, seed + 9)) / (r * 1.25)) ** 2 + ((YS - level - 3 * hash2(k, 3, seed + 5)) / (r * 0.62)) ** 2 < 1
    return out


def mist_of(time, seed=0):
    """섬의 밑동을 덮는 맨 앞의 구름. 도움말이 여기에 놓인다."""
    tint, out = TIMES[time], np.zeros((H, W, 4), np.uint8)
    front = bank(189, 17, seed + 3)
    out[front] = [*hexed(blend(tint["sky"][2][1], tint["cloud"][2], 0.88)), 255]
    out[front & ~slide(front, 2)] = [*hexed(tint["cloud"][2]), 255]
    return clean(out)


def blend(a, b, t):
    a, b = np.array(hexed(a)), np.array(hexed(b))
    return "#" + "".join(f"{int(round(v)):02x}" for v in a + (b - a) * t)


def clouds_of(time, seed=0):
    """천천히 흘러가는 구름들. (그림, x, y, 흐르는 빠르기)"""
    tint = TIMES[time]
    return [(cumulus(w, h, tint["cloud"], seed + k), x, y, v) for k, (w, h, x, y, v) in enumerate(((118, 46, -18, 44, 0.02), (150, 62, 196, 58, 0.03), (86, 32, 118, 22, 0.012)))]


def falls_of(b, tint, frames=8):
    """섬 끝에서 떨어지는 물. 물줄기의 무늬가 아래로 흐르고 구름에 닿기 전에 흩어진다."""
    xs = np.nonzero(b.brim.any(0))[0]
    lip = np.full(W, -1)
    lip[xs] = H - 1 - b.brim[::-1].argmax(0)[xs]
    x0, x1, out = xs.min(), xs.max(), []
    lanes = [(x, 3 + (k % 3 == 1), int(48 * hash2(k, 1, 5)), 15 + int(12 * hash2(k, 2, 5)), k % 4 == 2) for k, x in enumerate(range(x0, x1, 4))]
    for f in range(frames):
        image = np.zeros((H, W, 4), np.uint8)
        for x in range(x0, x1 + 1):
            image[lip[x] + 1:, x] = [*hexed(tint["water"][1]), 255]
        for x, wide, late, long, bright in lanes:
            for i in range(x, min(x + wide, x1 + 1)):
                ys = np.arange(lip[i] + 1, H)
                flow = (ys - lip[i] - f * 48 // frames - late) % 48
                image[ys[(flow < long) | (flow >= 24) & (flow < 24 + long // 2)], i] = [*hexed(blend(tint["water"][0], tint["foam"], 0.5) if bright else tint["water"][0]), 255]
        for x in range(x0, x1 + 1):
            image[lip[x] + 1:lip[x] + 3 + ((x - x0) // 3 + f // 4) % 2, x] = [*hexed(tint["foam"]), 255]
        out.append(clean(image))
    return out


# 배경의 채도. 풀과 흙과 하늘이 인물만큼 진하면 누가 주인공인지 색으로 다툰다
KEEP, AIR = 0.62, 0.7  # 땅과 물건, 하늘과 구름. 때마다 다르게 하려면 TIMES에 keep을 적는다


def calm(image, spare=None, keep=None):
    """배경만 차분하게 한다. 밝기는 그대로 두고 채도만 낮춘다. spare는 원래의 빛깔로 남길 도트다."""
    flat = image.reshape(-1, image.shape[-1])
    names, index = np.unique(flat[:, :3], axis=0, return_inverse=True)
    lab = to_oklab(to_linear(names / 255))
    lab[:, 1:] *= KEEP if keep is None else keep
    out = flat.copy()
    out[:, :3] = np.clip(np.round(to_srgb(from_oklab(lab)) * 255), 0, 255).astype(np.uint8)[index.ravel()]
    out = out.reshape(image.shape)
    return out if spare is None else np.where(spare[..., None], image, out)


def shot(s, colors=96):
    """확인용 한 장."""
    return render(s, colors)
