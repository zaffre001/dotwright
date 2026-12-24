"""위에서 본 절벽 섬. 층마다 땅을 따로 들어 올리고, 배달부는 두 번째 계단의 한가운데에 있다. 이 저장소만 읽은 새 에이전트가 그렸다."""
import numpy as np
from dotwright import *
from dotwright.brief import Brief
from dotwright.stamp import OUTLINE, blank, outline, paint as dots

LOOP = Loop(seconds=4, fps=8)
CELL = 16
# w 바다, s 모래밭, a 아랫단, b 윗단, p q r은 차례로 모래밭, 아랫단, 윗단의 길
PLAN = """
wwwwwwwwwwwwwwww
wwwwwwwwwwwwwwww
wwwwwwwwwwwwwwww
wwwwwwwwwwwwwwww
wwwwwwwwwwwwwwww
wwwwwwwwwwwwwwww
wwwwwwwwwwbbbbbb
wwwwwwwbbbbbbbbb
wwwwwwwbbbbbbbbb
wwwwaabbbbbbbbbb
wwwaaabbrrbrbbbb
wwaaaaabrrrrbbbb
waaqqqqqqaaaaaaa
wsspaaaaaaaaaaaa
wsspsswwwwwwwwww
"""
LAND = Field(PLAN, CELL, wobble=4, seed=5)
W, H = LAND.width, LAND.height
LOW, HIGH = 30, 80  # 두 단의 높이. 사람은 28도트다
BRIEF = Brief(
    sentence="편지 한 통 때문에 이 절벽을 다 올라간다.",
    keep=("높이 든 편지", "두 단으로 솟은 절벽과 계단", "꼭대기의 등대"),
    drop={"배와 부두": "어떻게 왔는지는 문장에 없다", "등대지기의 집": "목적지는 하나여야 한다", "꽃과 풀잎": "편지보다 먼저 눈에 띈다", "배달부의 얼굴": "등을 보여야 올라가는 것으로 읽힌다"},
    push="편지를 배달부의 얼굴만 하게",
    size=(W, H), colors=48,
)
MAP = Topdown(front=H)
TOWER = dict(x=184, y=H - 173, z=HIGH)
STAIRS = ((57, "abqr", 0, LOW, 5), (136, "br", LOW, HIGH, 8))  # (가운데 x, 파고 들어갈 땅, 아래, 위, 단 수)
DEEP = 2  # 단 하나가 안으로 들어가는 깊이
STEP = 1  # 배달부가 디딘 단. 편지가 밝은 길이 아니라 갈색 절벽 앞에 온다
PINE = ramp("#23504e", "#34705a", "#5a9a64", "#8cc070", steps=4)


def edge(letters, x):
    """x에서 땅이 끝나는 앞쪽 가장자리의 y. 윤곽이 흔들려서 자리마다 다르다."""
    return H - 1 - int(np.flatnonzero(LAND.mask(letters)[:, x]).max())


def tread(k, x, letters, low, high, count):
    """k번째 단에서 발을 디디는 자리."""
    return x, edge(letters, x) + k * DEEP + 1, low + (k + 1) * (high - low) / count


def stairs(put, x, letters, low, high, count, half=10, seed=0):
    """절벽을 V자로 파고 들어간 돌계단. 해가 왼쪽에 있어 왼쪽 벽은 그늘이고, 그 그림자가 깊은 단일수록 넓게 덮인다."""
    front, rise, rng = edge(letters, x), (high - low) / count, np.random.default_rng(seed)
    back = front + count * DEEP
    for side, color in ((-1, "#5c4c58"), (1, "#c0a080")):
        put(MAP.face((x + side * (half - 1), front, low), (x + side * (half - 1), back, high), (x + side * (half + 6), front, high)), color)
    for k in reversed(range(count)):
        z = low + k * rise
        a, b = x - half - rng.integers(0, 2) - (k == 0), x + half + rng.integers(0, 2) + 2 * (k == 0)  # 손으로 쪼아서 폭이 조금씩 다르다
        shade = round((high - z) * 0.16) + 1
        for shape, light, dark in ((MAP.wall(a, front + k * DEEP, b - a, rise, z), "#8a7064", "#6c5a58"), (MAP.floor(a, front + k * DEEP, b - a, DEEP + 1, z + rise), "#d4bc98", "#9a806e")):
            put(shape, light)
            put(shape & rect(a, 0, shade, H), dark)


def tower(layer):
    x, y, z = TOWER.values()
    put = lambda shape, color, **o: layer.paint(shape, paper(color), plane=True, **o)
    cx, foot = MAP.at(x, y, z)
    up = lambda h: foot - h
    body = polygon((cx - 17, up(0)), (cx + 17, up(0)), (cx + 11, up(56)), (cx - 11, up(56))) | ellipse(cx, up(0), 17, 5)
    put(ellipse(cx, up(-1), 21, 7), "#8c8478")
    put(body, "#f4ecdc")
    band = polygon((cx - 20, up(26)), (cx + 20, up(26)), (cx + 20, up(41)), (cx - 20, up(41))) & body
    put(band, "#3c6c94")
    dark = polygon((cx + 7, up(-6)), (cx + 20, up(-6)), (cx + 20, up(57)), (cx + 4, up(57)))
    put(dark & body, "#c8c0c4")
    put(dark & band, "#2c4c74")
    put(rect(cx - 8, up(23), 15, 27), "#4a3844")
    put(rect(cx - 6, up(21), 11, 25), "#8c5a40")
    put(rect(cx - 3, up(50), 6, 8), "#4a3844")
    put(rect(cx - 15, up(60), 30, 5), "#4a3844")
    put(rect(cx - 9, up(74), 18, 14), "#ffd868")
    put(rect(cx - 9, up(74), 5, 14), "#fff0b0")
    for a in (-10, -1, 8):
        put(rect(cx + a, up(74), 2, 14), "#4a3844", keep=True)
    put(polygon((cx - 13, up(73)), (cx + 13, up(73)), (cx + 4, up(84)), (cx - 4, up(84))), "#2c4c74")
    put(rect(cx - 2, up(88), 4, 5), "#2c4c74")


def build(clock):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#3c88a8"), (1, "#3c88a8"))),
                  light=Light(sky="#a8c8f0", ground="#6c7c70", key="#fff0c8", key_intensity=1.0, azimuth=125, elevation=48, ambient=0.75, occlusion=0.3, bloom=0, bands=8))
    g = scene.layer("ground")
    put = lambda shape, color, **o: g.paint(shape, paper(color), plane=True, **o)
    xs, ys = np.meshgrid(np.arange(W), np.arange(H))
    blot = lambda seed, much: Shape(0, 0, fbm(xs / 44, ys / 26, seed, 2) > much)

    put(rect(0, 0, W, H), "#3c88a8")
    put(blot(3, 0.55), "#347c9c")
    low_top, low_wall = LAND.raised("abqr", LOW)
    high_top, high_wall = LAND.raised("br", HIGH, LOW)
    island = LAND.area("sp") | low_top | low_wall | high_top | high_wall
    put(island.grown(7), "#5cacbc")
    put(island.grown(3), "#d8f0e8")
    t = clock.cycle()
    for k, (x, y, w) in enumerate(((22, 28, 13), (74, 18, 17), (46, 66, 12), (12, 108, 14), (92, 44, 12), (8, 164, 10), (56, 100, 9))):
        x += round(2 * np.sin(2 * np.pi * (t + k * 0.37)))
        put(rect(x, y, w, 1) | rect(x + 4, y + 1, w - 3, 1), "#84c8d0")

    put(LAND.area("sp"), "#ecd8a0")
    put(LAND.area("p"), "#d4b47c")
    rock = Material(ramp("#78625c", "#8a7064", "#9a806e", "#aa907a", steps=4), base=0)
    for top, wall, high, path, seed in ((low_top, low_wall, LOW, "q", 4), (high_top, high_wall, HIGH, "r", 9)):
        crag(g, wall, rock, size=30, squash=0.7, slope=(0.4, 0.85), cuts=(0.3, 0.55, 0.85), seed=seed)
        put(wall - wall.moved(0, -5), "#5c4c58")
        put(top, "#84b45c")
        put(top & blot(seed + 4, 0.55), "#78a854")
        put(top - top.moved(0, -3), "#a8cc6c")
        put(LAND.area(path, high), "#e0c088")
        put(LAND.rim(path, 2, high=high), "#c49c68")
        if high == LOW:
            shade = high_wall.moved(0, 6) & top
            put(shade, "#5c8c4c")
            put(shade & LAND.area(path, high), "#c49c68")
    x, land, low, *_ = STAIRS[1]
    foot = int(MAP.at(x, edge(land, x), low)[1])
    put(MAP.pool((W, H), x + 1, edge(land, x) + low, 19, 9, seed=6, wobble=0.2) & rect(0, foot, W, H), "#e0c088")  # 계단이 트여 있어 그 앞의 길은 그늘지지 않는다
    for k, s in enumerate(STAIRS):
        stairs(put, *s, seed=k)
    put(ellipse(*MAP.at(*tread(STEP, *STAIRS[1])), 9, 2.4), "#6c5a58")
    put(MAP.pool((W, H), TOWER["x"] + 6, TOWER["y"] + HIGH - 1, 27, 8, seed=4), "#5c8c4c")
    tower(scene.layer("tower", base=MAP.at(*TOWER.values())[1] + 4))
    for name, x, y, z, high, seed in (("pine a", 236, 74, HIGH, 44, 2),):
        base = MAP.at(x, y, z)[1]
        put(MAP.pool((W, H), x + 2, y + z, 13, 4, seed=x), "#5c8c4c")
        conifer(scene.layer(name, base=base), x, base, high, high * 0.6, Material(PINE, base=0), clump=(1.8, 2.8), seed=seed)
    return scene


C = {"B": "#34508c", "b": "#22345c", "h": "#6c4030", "s": "#f8d0a8", "C": "#4468a8", "c": "#34508c", "k": "#5c3430",
     "R": "#d8503c", "r": "#a83438", "o": "#f08058", "t": "#7c3838", "W": "#fffaec", "v": "#b8b0b8", "L": "#2c3454"}
LETTER = """
WWWWWWWWWWWW
WvWWWWWWWWvW
WWvvWWWWvvWW
WWWWvRRvWWWW
WWWWWRRWWWWW
WWWWWWWWWWWW
WWWWWWWWWWWW
"""
HEAD = """
....BBBBBB....
..BBBBBBBBBB..
.BBBBBBBBBBBB.
.BBBBBBBBBBBB.
.bbbbbbbbbbbb.
.hhhhhhhhhhhh.
shhhhhhhhhhhhs
shhhhhhhhhhhhs
..hhhhhhhhhh..
...hhshhshh...
....ssssss....
"""
BODY = """
...CCCCCCCtC..
..CCCCCCCtCC..
.CCCCCCCtCCC..
.CcCCCCtCCCC..
.CRRRRRRRCCC..
.RRRRRRRRRCC..
.RrrrrrrrRCC..
.RRRRooRRRcc..
.RRRRRRRRRLL..
..rrrrrrr.LL..
...LL.....kk..
...LL.........
...kk.........
"""


def postman():
    c = blank(30, 37)
    dots(c, BODY, 1, 23, C)
    dots(c, ".....CC\n...CCCC\nCCCCCC.\nCCCCC..\n", 12, 20, C)
    dots(c, "ss\nss\nCC\nCC\nCC\nCC\nCC\n", 18, 13, C)
    dots(c, HEAD, 1, 12, C)
    dots(c, LETTER, 14, 6, C)
    outline(c)
    return c


def act(stage):
    foot = MAP.at(*tread(STEP, *STAIRS[1]))
    stage.put(postman(), foot[0] + 6, foot[1] + 1)
