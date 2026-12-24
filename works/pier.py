"""해 질 녘 부두 끝에서 낚시꾼이 꾸벅꾸벅 조는데, 하필 지금 찌가 움직인다."""
import numpy as np
from dotwright import *
from dotwright.shape import Shape

W, H = 240, 160
LOOP = Loop(seconds=4.8, fps=10)
NIBBLE, BITE, POP = 1.3, 2.0, 3.4  # 톡 건드리는 때, 끌고 들어가는 때, 놓치는 때
SEA, DECK, BASE = 78, 106, 134  # 수평선, 앉은 높이, 앞 기둥이 물에 닿는 줄
FLOAT = (184, 124)  # 찌와 수면이 만나는 자리
SUN = (207, 67)
BRIEF = Brief(
    sentence="낚시꾼이 꾸벅꾸벅 조는데 하필 지금 찌가 쑥 들어간다. 고양이만 안다.",
    keep=("고개를 떨군 낚시꾼", "끌려 들어가는 빨간 찌와 휜 대", "찌를 보는 고양이"),
    drop={"마을과 배": "눈이 찌로 가지 않는다", "물고기": "그림자면 된다", "낚시 가방": "부두 끝이 어수선하다", "얼굴 주름과 수염": "감은 눈과 콧방울이면 존다"},
    push="찌를 실제의 세 배로, 대를 화면의 3분의 1까지 길게",
    light="오른쪽 수평선의 낮은 해가 물길과 얼굴 앞쪽에만 닿고, 부두 밑과 화면 아래는 푸른 보라로 어둡다.",
    size=(W, H), colors=80,
)
SHADES = 80
APART = 1  # 콧방울
RIM = ((1.0, "#c4604c"),)  # 해를 마주 보는 테두리
FACE = ("#f0907c", "#fff0c0")

C = {"s": "#f8cca4", "S": "#e8a884", "b": "#f0907c", "e": OUTLINE, "h": "#6c4438",
     "y": "#f0cc78", "Y": "#ffe8a4", "d": "#c8944c", "n": "#7c4c50",
     "t": "#3c8c8c", "T": "#64b0a0", "k": "#2c6478", "c": "#fff0dc", "g": "#e0c4c0",
     "p": "#58548c", "q": "#444070", "o": "#e49c44", "O": "#f8c468", "w": "#a86838",
     "a": "#fff4e4", "r": "#9890a8", "u": "#dcc8c8", "z": "#f4a090"}
HAT = """
.............yyyyyyyy.............
..........yyyyyyyyyyyYYY..........
.........yyyyyyyyyyyyyYYY.........
........dyyyyyyyyyyyyyyYYY........
........dyyyyyyyyyyyyyyYYY........
.......ddyyyyyyyyyyyyyyyYY........
.......nnnnnnnnnnnnnnnnnnn........
.......nnnnnnnnnnnnnnnnnnn........
...yyyyyyyyyyyyyyyyyyyyyyyyyY.....
.yyyyyyyyyyyyyyyyyyyyyyyyyyyYYYY..
ddyyyyyyyyyyyyyyyyyyyyyyyyyyyYYYYY
.dddddyyyyyyyyyyyyyyyyydddddddddd.
......ddddddddddddddddddd.........
"""
HEAD = """
........hhhhhhh........
......hhhhhhhhhhh......
....hhhhhhhhhhhhhhh....
...hhhhhhhhhhhhhhhhh...
..hhhhhhhhhhhhhhhhhhh..
..hhhhhhhhhhhhhhhhhhh..
...hhhhsssssssssssss...
..hhhhsssssssssssssss..
.hhhhhssssssssssssssss.
hhhhhsssssssssssssssss.
hhhhhsssssssssssssssss.
hhhhssssssssssssssssss.
hhhSSssssssssssssssssss
hhSSSSsssssssssssssssss
hhhSSssssssssssssssssss
.hhhssssssssssssssssss.
.hhhssssssssssssssssss.
..hhsssssssssssssssss..
...hssssssssssssssss...
....ssssssssssssssss...
......ssssssssssss.....
"""
ASLEEP = """
e...e...e..e
.eee.....ee.
............
bbb.......bb
bbb.......bb
"""
PEEK = """
.ee......ee.
.ee......ee.
............
bbb.......bb
bbb.......bb
"""
TOWEL = """
..ccccccccccc..
.ccccccccccccc.
cccccccccccccc.
gcccccccccccgg.
.gggcccccggg...
"""
# 앉은 몸은 뼈대부터: 골반은 널에 붙고, 등은 어깨까지 한 줄로 휘고, 팔꿈치와 무릎은 꺾인다
BODY = """
..ttttttttttt..
.ttttttttttttt.
tttttttttttttt.
tttttttttttttt.
tttttttttttttt.
tttttttttttttt.
tttttttttttttt.
ttttttttttttttt
ttttttttttttttt
ttttttttttttttt
ttttttttttttttt
.kkkkkkkkkkkkkk
"""
ARM = """
..ttt.........
.kttt.........
.kttt.........
.kttttt.......
.ktttttttt....
..kttttttttc..
...kkkkkkkkc..
"""
FARARM = """
kkk...
kkkkSS
kkkkSS
.kkk..
"""
LEG = """
pppppppppppppp....
pppppppppppppppp..
ppppppppppppppppp.
ppppppppppppppppp.
.qqqqqqqqqppppppp.
..........ooooooo.
..........ooooooo.
..........ooooooOO
..........wooooooO
..........wwwwwwww
"""
FAR = LEG.translate(str.maketrans("poOw", "qwww"))
HAND = """
sss
sss
Sss
"""
BUBBLE = {1: "vv\nvv", 2: ".vv.\nviiv\nviiv\n.vv.", 3: "..vvv..\n.vjjiv.\nvjjiiiv\nviiiiiv\nviiiiiv\n.viiiv.\n..vvv..",
          4: "...vvv...\n.vvjjivv.\n.vjjiiiv.\nvjjiiiiiv\nviiiiiiiv\nviiiiiiiv\n.viiiiiv.\n.vviiivv.\n...vvv..."}
B = {"v": "#7cb4c8", "i": "#c8e8e4", "j": "#ffffff"}

CAT_HEAD = """
.a.........a..
.aa.......aaa.
.aza.....aaza.
.rrraaaaaaaaaa
rrrraaaaaaaaaa
rrraaaaaaaaaaa
raaaaaaaaaaaaa
aaaaaaaaaaaaaa
.aaaaaaaaaaaaa
..aaaaaaaaaaa.
"""
CAT_BODY = """
...aaaaaaaa..
..aaaaaaaaaa.
.raaaaaaaaaa.
.rraaaaaaaaaa
rrraaaaaaaaaa
rraaaaaaaaaaa
raaaaaaaaaaaa
uaaaaaaaaaaaa
uaaaaaauaaaaa
uuaaaaauaauaa
.uuaaaaaaauaaa
"""
CAT_SLEEPY = "ee..ee"
CAT_AWAKE = "ee...ee\nee...ee\nee...ee"
TAIL = {"down": """
.....rr
...rrrr
.rrrr..
rrr....
.rr....
""", "up": """
.rr....
rrr....
rr.....
rrr....
.rrr...
..rrr..
...rrr.
....rrr
.....rr
"""}


def angler(nod=0, awake=False, tug=0, puff=0, brim=None, front=None):
    """nod: 떨군 고개의 도트 수(0~7). tug: 끌려가는 손. puff: 콧방울의 크기. front를 주면 쥔 손과 콧방울은 그 캔버스에 그린다(낚싯대보다 앞에 놓으려고). 골반과 다리는 어느 때도 움직이지 않는다."""
    brim = nod if brim is None else brim
    bow = (0, 0, 1, 1, 1, 2, 2, 2)[nod]                         # 골반은 두고 어깨가 숙는 만큼
    fall = (0, 0, 1, 1, 2, 3, 3, 4)                             # 고개는 목에서 떨어진다
    hx, hy, slope = 10 + bow + (nod + 1) // 3, 22 + fall[nod], min(nod // 2, 2)
    parts = [("far_leg", FAR, 18, 45), ("far_arm", FARARM, 27 + tug, 39), ("leg", LEG, 14, 46), ("body", lean(BODY, bow), 14, 35),
             ("arm", lean(ARM, bow - tug, 3), 18 + min(bow, tug), 38), ("towel", TOWEL, 14 + bow, 34 + fall[nod] // 2),
             ("head", tilt(HEAD, slope), hx, hy - 6),
             ("face", PEEK if awake else ASLEEP, hx + 10, hy + 6 + slope // 2),
             ("hat", tilt(HAT, slope), hx - 5, 12 + fall[int(np.clip(brim, nod - 1, min(nod + 1, 7)))])]
    canvas = sheets.compose((60, 68), parts, C, holes="#2c5468")
    paint(canvas if front is None else front, HAND, 29 + tug, 42, C)
    if puff:
        paint(canvas if front is None else front, BUBBLE[puff], hx + 18, hy + 9 + slope, B)
    return canvas


PAIL = """
...mmmmmmm...
..m.......m..
.m.........m.
MMMMMMMMMMMLL
.uvvvvvvvvvu.
.mmmmmmmmmLL.
.mmmmmmmmmLL.
.lmmmmmmmmLL.
..lmmmmmmLL..
..lmmmmmmLL..
..llmmmmmmL..
"""
PC = {"m": "#7c8cb0", "M": "#a8b4cc", "L": "#c0c4d0", "l": "#5c6894", "u": "#7c8cb0", "v": "#3c4470"}


def cat(alert):
    lines = CAT_BODY.strip("\n").split("\n")
    body = "\n".join(lines[:5] + lines[4:]) if alert else CAT_BODY  # 목을 한 도트 뺀다
    canvas_parts = [("tail", TAIL["up" if alert else "down"], 1, 13 if alert else 21), ("body", body, 6, 15 - alert),
                    ("head", CAT_HEAD, 7 + 2 * alert, 5 - alert)]
    canvas = sheets.compose((28, 28), canvas_parts, C)
    paint(canvas, CAT_AWAKE if alert else CAT_SLEEPY, 7 + 2 * alert + 6, 5 - alert + (4 if alert else 6), C)
    paint(canvas, "z", 7 + 2 * alert + 10, 12 - alert + alert, C)
    return canvas


FLOATER = """
....m....
....m....
....m....
...rrr...
..RRrrr..
.RRrrrrr.
.Rrrrrrr.
.nnnnnnn.
.aaaaagg.
..aaagg..
...agg...
"""
TIPPED = """
........m.
.......mm.
......mm..
...rrrr...
..RRrrrr..
.RRrrrrrr.
.Rrrrrrrr.
.nnnnnnnn.
..aaaaagg.
...aaagg..
....agg...
"""
FC = {"m": "#fff0c0", "n": OUTLINE, "r": "#e03838", "R": "#ff7858", "a": "#fff8ec", "g": "#d8c0cc"}


def drift(top, cell, amp, seed, x=np.arange(W)):
    """가로로 누운 면의 윗선. 자로 긋지 않는다."""
    return top + amp * (value_noise(x / cell, seed * 3.7, seed) - 0.5) * 2


def bank(layer, x, y, wide, thick, body, lit, seed):
    """옆으로 누운 구름. 해가 낮아 밑면이 빛난다."""
    xs = np.arange(wide)
    t = np.sin(np.pi * (xs + 0.5) / wide) ** 0.7
    n = 4 + wide // 24
    lumps = [((k + 0.2 + 0.6 * hash2(k, 1, seed)) / n * wide, wide / n * (0.7 + 0.7 * hash2(k, 2, seed)), thick * (0.55 + 0.75 * hash2(k, 3, seed))) for k in range(n)]
    puff = lambda slide, sink: np.rint(np.max([np.sqrt(np.clip(1 - ((xs - slide - c) / w) ** 2, 0, 1)) * h * min(1, 0.35 + 2.4 * min(c, wide - c) / wide) for c, w, h in lumps], axis=0) - sink).astype(int)
    up = puff(0, 0)
    down = np.rint(1 + thick * 0.28 * t * value_noise(xs / 17, 3, seed + 5)).astype(int)
    ys = np.arange(-2 * thick, thick)[:, None]
    near = np.minimum(xs, wide - 1 - xs)                       # 끝은 네모로 자르지 않고 한 줄로 여윈다
    up, down = np.where(near < 4, 0, np.minimum(up, np.rint(2.1 * np.sqrt(np.clip(near - 3, 0, None))).astype(int))), np.where(near < 7, 0, np.where(near < 13, np.minimum(down, 1), down))
    whole = (ys >= -up) & (ys <= down)
    glow = whole & (ys >= down - 1 - (value_noise(xs / 9, 1, seed + 9) > 0.45) * 1)
    layer.paint(Shape(int(x), int(y - 2 * thick), whole), paper(body), plane=True)
    mid = whole & (ys >= -puff(3, thick * 0.32))
    layer.paint(Shape(int(x), int(y - 2 * thick), mid), paper(mix(body, lit, 0.42)), plane=True)
    layer.paint(Shape(int(x), int(y - 2 * thick), glow), paper(lit), plane=True)


def ripple(layer, x, y, born, life, reach, sea, color="#ffe4c4", first=4):
    """한 번 번지는 고리. 앞과 뒤의 호가 저마다 다른 곳에서 끊긴다."""
    t = layer.clock.within(born, born + life)
    if t is None:
        return
    t = int(t * life * 5) / (life * 5)  # 두 장씩 붙든다
    rad = first + (reach - first) * t ** 0.8
    ring = ellipse(x + 0.5, y + 0.5, rad, rad * 0.32) - ellipse(x + 0.5, y + 0.5, rad - 1.6, rad * 0.32 - 1)
    xs, ys = ring.grid()
    turn = np.arctan2((ys - y) / 0.32, xs - x)
    keep = np.ones(turn.shape, bool)
    for k in range(2):
        away = np.abs((turn - (0.25 + 2.9 * k + 0.5 * np.sin(born * 5 + k)) + np.pi) % (2 * np.pi) - np.pi)
        keep &= away > 0.35 + 0.5 * t
    layer.paint(Shape(ring.x, ring.y, ring.mask & keep) & sea, paper(color), plane=True)


def build(clock):
    scene = Scene(W, H, clock=clock, light=Light(key_intensity=0, occlusion=0, bloom=0.25),
                  sky=Sky(stops=((0, "#263468"), (0.14, "#4a4c8e"), (0.27, "#a46498"), (0.38, "#f08c7c"), (0.45, "#fcb868"), (0.5, "#ffdc90")),
                          sun=(*SUN, 12, "#fff4c4"), halo=("#ffb060", 0.34), rings=2, reach=2.3))
    x = np.arange(W)
    slow = 2 * clock.wave(1)
    dusk = scene.layer("dusk", depth=600)
    bank(dusk, 128 + slow, 24, 104, 9, "#8c649c", "#f49c90", 3)
    bank(dusk, 6 + slow, 38, 84, 8, "#9c689c", "#f8a48c", 8)
    bank(dusk, 150 - slow, 45, 78, 5, "#c87494", "#ffc080", 12)
    bank(dusk, -30, 60, 74, 5, "#d07c90", "#ffc484", 21)
    bank(dusk, 176, 63, 70, 3, "#e08878", "#fff0b0", 31)
    flock(dusk, 22, 3, "#4c4880", spread=18, crossings=0, x=86, flap=4, seed=4)

    far = scene.layer("far", depth=300)
    far.paint(below(SEA - 1 - 15 * smoothstep(150, 40, x) - 3 * value_noise(x / 21, 0, 2) + 3, SEA), paper("#a8709c"), plane=True)
    far.paint(below(SEA - 9 * smoothstep(196, 240, x) - 2.4 * value_noise(x / 13, 0, 5) + 2, SEA), paper("#c07890"), plane=True)
    far.paint(below(SEA + 1 - 24 * smoothstep(74, -14, x) - 4 * value_noise(x / 12, 0, 9), SEA), paper("#5a4a84"), plane=True)

    water = scene.layer("water")
    sea = rect(0, SEA, W, H - SEA)
    water.paint(sea, paper("#e89c88"))
    for top, cell, amp, color in ((82, 30, 1.5, "#cc8094"), (90, 34, 3, "#9c7099"), (102, 40, 4, "#74649c"), (118, 44, 5, "#484c8c"), (138, 40, 6, "#30376f")):
        water.paint(below(drift(top + 5 * smoothstep(120, 210, x), cell, amp, top), H), paper(color), plane=True)
    water.set_mirror(sea, SEA, strength=0.34)
    swell(water, rect(0, 92, W, 26), "#6c5e96", "#a8789c", top=SEA)
    swell(water, rect(0, 118, W, 42), "#2e3468", "#52569a", top=SEA, seed=4)
    glitter(water, SUN[0], SEA + 1, 158, colors=("#ffe8a0", "#f8a470"), narrow=16, wide=50, within=sea)
    shade(water, clock)
    bite = clock.within(BITE - 0.7, POP + 0.7)
    if bite is not None:  # 물고기의 그림자. 와서 물고, 놓치고 간다
        fx = FLOAT[0] + 34 - 38 * smoothstep(0, 0.34, bite) + (3 * np.sin(bite * 40) if 0.3 < bite < 0.7 else 0) - 60 * smoothstep(0.72, 1, bite)
        fy = FLOAT[1] + 15 + 5 * smoothstep(0.75, 1, bite) - 3 * smoothstep(0, 0.3, bite)
        fx += 6
        flick = 1 if int(clock.time * 10) % 4 < 2 else -1
        body = ellipse(fx, fy, 12, 4.4) | limb(fx + 9, fy, fx + 14, fy, 2, 1.2) | polygon((fx + 13, fy - 0.5), (fx + 20, fy - 6 + flick), (fx + 18, fy + flick), (fx + 20, fy + 5 + flick), (fx + 13, fy + 1)) | polygon((fx - 2, fy - 3), (fx + 6, fy - 7), (fx + 6, fy - 2))
        water.paint(body & sea, paper(mix("#2c3068", "#48548f", smoothstep(0.76, 0.98, bite))), plane=True)
    ripple(water, *FLOAT, NIBBLE, 0.8, 14, sea)
    for k in range(4):
        ripple(water, FLOAT[0] + 1, FLOAT[1] + 1, BITE + 0.4 * k, 1.1, 30, sea)
    ripple(water, *FLOAT, POP, 1.1, 34, sea, first=7)
    ripple(water, *FLOAT, POP + 0.4, 0.9, 20, sea)

    pier(scene)
    lantern(scene, clock)
    front = scene.layer("front", depth=-30)
    reeds(front, clock)
    bough(front, clock)
    return scene


def shade(water, clock):
    """부두 밑의 그늘. 물은 자로 긋지 않는다. 위아래가 저마다 다른 곳에서 부풀고, 끝으로 갈수록 누운 조각으로 풀린다."""
    x, y = np.meshgrid(np.arange(116), np.arange(120, 158))
    slide = 1.6 * np.sin(2 * np.pi * (clock.time / LOOP.seconds + y * 0.11))
    top = 127 + 5 * value_noise(x / 19, 0, 31) + 3 * smoothstep(70, 104, x)
    low = 146 + 8 * value_noise(x / 23, 0, 37) - 12 * smoothstep(66, 108, x)
    deep = np.minimum(y - top, low - y) / 7                      # 0이면 가장자리, 1이면 속
    piece = value_noise((x + slide) / 12, y / 1.8, 11)
    water.paint(Shape(0, 120, piece < 0.34 + 0.7 * np.clip(deep, -0.5, 1)), paper("#282c60"), plane=True)


def pier(scene):
    s = scene.layer("pier", depth=10)
    dark, post, lit = "#3c3058", "#6c4c60", "#b87868"
    for px, low in ((24, 125), (62, 125)):  # 뒤 기둥
        s.paint(rect(px, 110, 4, low - 110), paper("#4c3c64"), plane=True)
    s.paint(rect(0, 113, 96, 5), paper(dark), plane=True)      # 널을 받치는 도리
    s.paint(polygon((52, 130), (55, 130), (82, 117), (78, 117)), paper("#4c3c64"), plane=True)  # 버팀목
    for px, low in ((5, BASE), (45, BASE), (85, BASE)):        # 앞 기둥
        s.paint(rect(px, 112, 7, low - 112), paper(post), plane=True)
        s.paint(rect(px + 5, 114, 2, low - 114), paper(lit), plane=True)
        s.paint(rect(px, 112, 7, 3), paper(dark), plane=True)
        swing = scene.layers[-1].clock.wave(1, px * 0.013)
        for rad, side in ((6.5 + swing, 1), (10.5 + swing, -1)):   # 기둥을 돌아 나가는 물. 한쪽씩만 남긴다
            ring = ellipse(px + 3.5, low, rad, rad * 0.34) - ellipse(px + 3.5, low, rad - 1.2, rad * 0.34 - 1)
            xs, ys = ring.grid()
            s.paint(Shape(ring.x, ring.y, ring.mask & (ys >= low) & ((xs - px - 3.5) * side > -2)), paper("#7a74b0" if side > 0 else "#4c4f90"), plane=True, keep=True)
        for k, (dx, w, dy) in enumerate(((0, 7, 1), (1, 6, 3), (-1, 5, 6), (2, 5, 9), (0, 4, 13))):  # 물에 비친 기둥
            sway = int(np.rint(1.4 * scene.layers[-1].clock.wave(1, k * 0.23 + px * 0.01)))
            s.paint(rect(px + dx + sway, low + dy - 1, w, 2 if k < 3 else 1), paper("#23244e"), plane=True)
    tones = ("#a87074", "#b87c70", "#a0707c", "#b47870", "#98687c")
    edge, k = 0, 0
    while edge < 97:                                            # 가로로 깐 널. 온전한 널을 하나씩
        wide = (11, 9, 12, 10, 11, 9, 10, 12, 10, 11, 11)[k % 11]
        a, b = edge, min(edge + wide, 97)
        up = (0, 0, 1, 0, 0, -1, 0, 0, 1, 0, 0)[k % 11]
        top = polygon((a + 3, 100 + up), (b + 3, 100 + up), (b, 110 + up), (a, 110 + up))
        s.paint(top, paper(tones[k % 5]), plane=True)
        s.paint(rect(a, 110 + up, b - a, 1), paper("#e8a484"), plane=True)   # 앞 모서리의 볕
        s.paint(rect(a, 111 + up, b - a, 3), paper("#7c5468" if k % 2 else "#84586c"), plane=True)
        s.paint(limb(b + 2.5, 100.5 + up, b - 0.5, 109.5, 0.5, 0.5), paper("#6c4864"), plane=True)
        s.paint(rect(b - 1, 110 + up, 1, 4), paper("#543c5c"), plane=True)
        edge, k = b, k + 1
    planks = rect(0, 100, 100, 10)
    for cx, half in ((13, 13), (46, 15), (74, 15)):              # 해가 낮아 그늘이 왼쪽으로 눕는다
        s.paint((ellipse(cx, 106, half, 2.6) | ellipse(cx + half * 0.5, 105, half * 0.6, 3.4)) & planks, paper("#7c5068"), plane=True)


def reeds(layer, clock):
    for k, (px, tall, lean, head) in enumerate(((228, 44, -7, 1), (235, 62, -5, 1), (221, 27, -9, 0), (239, 50, -12, 0), (232, 30, 5, 0), (3, 30, 8, 0), (-1, 40, 7, 1), (9, 20, 9, 0))):
        blow = int(clock.wind(px * 1.0, 1.6, times=1))
        canvas = blank(W, H)
        tip = (px + lean + blow, H - tall)
        stroke(canvas, [(px, H - 1), (px + lean * 0.25, H - tall * 0.5), tip], "#201c40", 3, 1)
        layer.paint(Shape(0, 0, np.array([[bool(c) for c in row] for row in canvas])), paper("#1e1a3c" if k % 2 else "#2a264e"), plane=True, keep=True)
        if head:
            layer.paint(limb(tip[0], tip[1], tip[0] + lean * 0.12, tip[1] - 9, 2.1, 1.4), paper("#3a2848"), plane=True, keep=True)
    x = np.arange(W)
    layer.paint(below(H + 3 - 15 * smoothstep(200, 246, x) - 13 * smoothstep(34, -8, x) - 4 * value_noise(x / 9, 0, 13), H), paper("#1e1a3c"), plane=True)


def bough(layer, clock):
    """왼쪽 위에서 드리운 가지. 화면의 가장자리를 어둡게 두른다. 뒤쪽 잎, 가지, 앞쪽 잎의 차례로 겹치고, 해 쪽으로 부푼 자리에만 노을이 든다."""
    x, y = np.meshgrid(np.arange(-24, 130), np.arange(-24, 80))
    def puffs(balls, turn):
        out = np.zeros(x.shape, bool)
        for k, (cx, cy, r) in enumerate(balls):
            cx, cy = cx + int(clock.wind(cx, 1.2, times=1, phase=0.05 * k)), cy
            way = np.arctan2(y - cy, x - cx)
            edge = r * (1 + 0.09 * np.sin(5 * way + 2.1 * k + turn) + 0.05 * np.sin(9 * way + k))   # 윤곽의 굴곡이 잎이다
            out |= np.hypot(x - cx, (y - cy) * 1.12) <= edge
        return out
    draw = lambda mask, color: layer.paint(Shape(-24, -24, mask), paper(color), plane=True)
    draw(puffs(((30, 13, 13), (54, 7, 11), (8, 36, 12), (74, 5, 9), (22, 27, 8)), 1.0), "#3c3468")
    limbs = limb(-8, 22, 30, 17, 3.2, 2.0) | limb(30, 17, 62, 13, 2.0, 1.2) | limb(62, 13, 84, 10, 1.2, 0.8) | limb(4, 21, 14, 38, 1.8, 0.8) | limb(44, 15, 58, 22, 1.2, 0.6)
    layer.paint(limbs, paper("#1a1634"), plane=True)
    near = ((-6, 2, 21), (17, -1, 17), (41, -4, 14), (62, 9, 8), (-9, 30, 13), (4, 47, 8), (34, 22, 7), (82, 9, 6))
    whole = puffs(near, 0)
    draw(whole, "#1e1a3c")
    for k, (cx, cy, r) in enumerate(near):                          # 덩어리마다 해 쪽 아래가 한 단계 밝다
        lit = puffs(near[k:k + 1], 2.1 * k) & ~puffs(((cx - r * 0.42, cy - r * 0.34, r * 1.02),), 0.7 * k)
        ahead = puffs(near[k + 1:], 0) if near[k + 1:] else np.zeros(x.shape, bool)
        draw(lit & whole & ~ahead, "#322b58")


def lantern(scene, clock):
    """부두 끝의 등. 해의 반대쪽에 작은 따뜻함을 하나 둔다."""
    s = scene.layer("lantern", depth=8)
    s.paint(rect(9, 66, 3, 42), paper("#3c3058"), plane=True)
    s.paint(rect(11, 66, 1, 42), paper("#a8646c"), plane=True)
    s.paint(rect(10, 64, 10, 2), paper("#3c3058"), plane=True)
    s.paint(rect(17, 66, 1, 3), paper("#3c3058"), plane=True, keep=True)
    s.paint(rect(14, 69, 7, 2) | rect(14, 78, 7, 1), paper("#3c3058"), plane=True)
    s.paint(rect(14, 71, 7, 7), paper("#ffc868"), plane=True)
    s.paint(rect(16, 72, 3, 5), paper("#fff4c8"), plane=True)


def act(stage):
    c = stage.clock
    # 버티고, 조금씩 떨구고, 낚아채인 순간에 흠칫했다가 다시 존다
    nod = c.pick((0, 2), (0.4, 3), (0.7, 5), (1.1, 6), (1.3, 3), (1.4, 2), (1.8, 3), (2.1, 4), (2.3, 5), (2.6, 6), (POP, 7), (POP + 0.1, 1), (POP + 0.2, 0), (POP + 0.8, 1), (POP + 1.2, 2))
    brim = c.pick((0, 2), (0.6, 3), (0.9, 5), (1.3, 6), (1.5, 3), (1.6, 2), (2.0, 3), (2.3, 4), (2.5, 5), (2.8, 6), (POP + 0.1, 3), (POP + 0.2, 1), (POP + 0.4, 0), (POP + 1.0, 1), (POP + 1.3, 2))
    awake = c.within(POP + 0.1, POP + 0.8) is not None
    puff = c.pick((0, 1), (0.4, 2), (0.9, 3), (1.3, 2), (1.8, 3), (2.4, 4), (2.8, 3), (3.0, 4), (POP, 0), (POP + 1.1, 1))
    tug = c.pick((0, 0), (BITE, 1), (BITE + 0.2, 2), (POP, 0))
    bend = c.pick((0, 0), (NIBBLE, 2), (NIBBLE + 0.2, 0), (BITE, 6), (BITE + 0.2, 13), (BITE + 0.6, 11), (BITE + 0.8, 14), (POP, -4), (POP + 0.2, 2), (POP + 0.4, 0))
    sunk = c.pick((0, 0), (0.6, 1), (NIBBLE, 3), (NIBBLE + 0.2, -1), (NIBBLE + 0.4, 0), (BITE, 1), (BITE + 0.1, 3), (BITE + 0.3, 1), (BITE + 0.6, 2), (BITE + 0.9, 0), (BITE + 1.0, 3), (POP, -6), (POP + 0.1, -7), (POP + 0.2, -3), (POP + 0.3, 1), (POP + 0.5, -1), (POP + 0.7, 0))
    alert = c.within(NIBBLE, POP + 0.8) is not None
    stage.put(still(PAIL, PC, holes=False), 24, 107, light=1, fire=SUN, reach=300, tones=RIM, order=0)
    breath = blank(60, 68)
    man = angler(nod, awake, tug, puff, brim, front=breath)
    stage.put(cat(alert), 60, 107, light=1, fire=SUN, reach=300, tones=RIM, order=1)
    stage.put(man, 101, 126, light=1, fire=SUN, reach=300, tones=RIM, water=BASE - 2, order=2)

    if c.within(BITE + 0.1, POP - 0.2) is not None:           # 고양이만 알아챘다
        stage.put(still("""\nvvv\nvvv\nvvv\nvvv\n.v.\n...\nvvv\nvvv\n""".strip("\n"), {"v": "#fff0c0"}), 65, 78 - (c.within(BITE + 0.1, BITE + 0.3) is not None) * 2, light=1, order=7)

    gear = blank(W, H)
    hand = (101 + tug, 101)
    tip = (178 + bend // 3, 46 + bend)
    middle = ((hand[0] + tip[0]) / 2 + 4, (hand[1] + tip[1]) / 2 - 5 - max(bend, 0) * 0.55)
    stroke(gear, [(hand[0] - 9, hand[1] + 5), hand], "#4c3040", 2)
    stroke(gear, [hand, middle, tip], "#4c3040", 2, 1)
    stage.put(breath, 101, 126, light=1, order=5)
    pull = c.within(BITE, POP) is not None
    fx, fy = FLOAT[0] + (3 if pull else 0), FLOAT[1] + sunk
    sag = 0 if pull else (-3 if c.within(POP, POP + 0.4) is None else 4)
    line = blank(W, H)
    stroke(line, [tip, ((tip[0] + fx) / 2 + sag, (tip[1] + fy - 9) / 2 + 4), (fx + 3 * pull, fy - 9)], "#7c5070", 1)
    for y in range(SEA + 1, H):
        for x in range(W):
            if line[y][x]:
                line[y][x] = "#ffdcc4"
    stage.put(line, W // 2, H, light=1, order=3)
    stage.put(gear, W // 2, H, light=1, order=4)
    stage.put(still(TIPPED if pull else FLOATER, FC, bare="m"), fx, fy + 4, light=1, sink=FLOAT[1], order=5)
    for born, size in ((BITE, 1.0), (BITE + 0.6, 0.6), (BITE + 1.0, 0.7), (POP, 1.5)):               # 튀는 물
        t = c.within(born, born + 0.6)
        if t is None:
            continue
        drops = blank(W, H)
        for vx, vy in ((-11, 13), (-6, 20), (7, 18), (12, 11)):
            dx, dy = int(FLOAT[0] + 2 + np.sign(vx) * 6 + vx * size * t), int(FLOAT[1] - (vy * 2.6 * t - 34 * t * t) * size)
            for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
                if dy < FLOAT[1]:
                    drops[dy + b][dx + a] = "#fff0d8"
        stage.put(drops, W // 2, H, light=1, order=6)


def draw():
    return [angler(0, True), angler(2, puff=2), angler(6, puff=4, tug=2, brim=6), cat(False), cat(True)]
