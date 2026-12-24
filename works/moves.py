"""검사의 동작과 시점. 머리, 눈, 색은 swordsman.py의 것을 그대로 쓰고 몸짓만 새로 찍는다.

    python moves.py [저장할 폴더]
"""
import sys
from pathlib import Path

from beasts import BEASTS, beast
from dotwright.stamp import OUTLINE, outline, paint, save, side_by_side
from dotwright.stamp import stamp
from effects import draw
from swordsman import COLORS, EYES, HEAD, SWORD, TAIL

COLORS = {**COLORS, "w": "#ffffff"}
WIDE, HIGH = 62, 42
LEFT, TOP = 14, 10  # swordsman.py의 좌표에 더하는 여백. 발바닥은 늘 같은 줄에 온다

TORSO = """
...tTTTTTTt.....
..RRtTTTTtRR....
...rRRttRRr.....
...rRRgRRRr.....
...rRRgRRRr.....
...rkkgkkkr.....
...rRRRRRRr.....
..rRRRrRRRRr....
..ggggrggggg....
"""

# 왼팔 (7, 17)
ARM = {
    "down": """
RR
RR
rR
SS
""",
    "back": """
.RR
RRr
RR.
SS.
""",
    "front": """
RR..
rRR.
.rRR
..SS
""",
}

# 검을 쥔 팔 (17, 17)
GRIP = """
RRR..
.RrSS
...SS
"""

# 치켜든 팔 (18, 9), 내뻗은 팔 (17, 17)
GRIP_UP = """
.SS
.SS
.RR
rRR
rRR
rR.
RR.
RR.
"""
GRIP_LOW = """
RRR...
rRRRSS
..rRSS
"""

# 머리 뒤에서 올라온 손 (17, 0). 팔은 머리카락에 가려 보이지 않는다.
GRIP_OVER = """
SS.
SS.
.RR
.RR
.rR
"""

SWORD_LEVEL = """
.g..............
.gg.............
..gCCCCCCCCCC...
..gCCCCCCCCCCCC.
..gcccccccccc...
.gg.............
.g..............
"""
SWORD_LOW = """
...g............
..gg............
..gCCC..........
.gcCCCCCC.......
.g.cccCCCCCC....
g.....cccCCCCC..
.........cccCCC.
............ccC.
"""

# 다리 (6, 24). 먼 쪽 장화는 어둡다. 늘 세 줄이라 서 있을 때보다 길어지지 않는다. 몸이 오르면 발도 땅에서 떨어진다.
LEGS = {
    "stand": """
....pp..pp......
....KK..KK......
....kKK.kKK.....
""",
    "low": """
....KK..KK......
....kKK.kKK.....
""",
    "step_a": """
...pp...pp......
.kkk.....KK.....
.kkk.....kKK....
""",
    "pass_a": """
....ppppp.......
...kk.KK........
...k..kKK.......
""",
    "step_b": """
...pp...pp......
.KKK.....kk.....
.kKK.....kkk....
""",
    "pass_b": """
....ppppp.......
...KK.kk........
...K..kkk.......
""",
    "lunge": """
..ppp...ppp.....
.kk.......KK....
kkk.......kKK...
""",
    "run_a": """
...ppp.ppp......
.kkp....KK......
.kk.....KKK.....
""",
    "run_b": """
....pppp........
..kkpppKK.......
..k...kKKK......
""",
    "run_c": """
...ppp.ppp......
.KKp....kk......
.KK.....kkk.....
""",
    "run_d": """
....pppp........
..KKpppkk.......
..K...kkkk......
""",
    "tuck": """
...ppp.ppp......
..KKK..KKK......
...kK...kK......
""",
    "dangle": """
....pp..pp......
....KK..KK......
....kK..kK......
""",
}

TAILS = {
    "rest": TAIL,
    "lift": """
......TT
...TTTTt
.TTTTTt.
TTTttt..
tt......
""",
    "wave": """
T.....TT
TT..TTTt
tTTTTTt.
.tTTtt..
""",
    "fly": """
..............TT
.TTT....TTTTTTTt
TTTTTTTTTTTTTtt.
tt.tTTTTTttt....
....tttt........
""",
    "fly2": """
..............TT
.....TTTT.TTTTTt
..TTTTTTTTTTTTt.
TTTTTttttTTtt...
ttt.............
""",
}


VIEWS = {
    "side": {
        "head": """
.......HH.......
....HHHHHHHH....
..HHHiiHHHHHH...
.HHHiiHHHHHHHH..
HHHiiHHHHHHHHHH.
.HHiHHHHHHHHHHH.
HHHHHHHHHHHHHHH.
hHHHHHHHHHHHHHH.
.HHHHHHHHHHHSHH.
HHHHHHHHhHHSSSH.
.hHHHHhHHSSSSSS.
hhHHHHhHSSSSSSS.
.hhHHhhSSSSSSSS.
...hhhhSSSSSbb..
.....hhSSSSSS...
""",
        "eyes": """
......e.
......e.
""",
        "body": """
....tTTTTTt.....
....RtTTTRR.....
....RRrrrRR.....
....RRrRRrR.....
....RRrRRRrr....
....kkrrRRRSS...
....RRRrrrrSS...
...RRRrRRRRr....
...ggggggggg....
....pppp........
....KKKK........
....kKKKK.......
""",
    },
    "back": {
        "head": """
.......HH.......
....HHHHHHHH....
...HHHHHHiiHHH..
..hHHHHHHHiiHHH.
.hHHHHHHHHHiiHHH
.hHHHHHHHHHHiHH.
.hHHHHHHHHHHHHHH
.hhHHHHHHHHHHHHH
.hHHHHHHHHHHHHH.
.hHHHHHHHHHHHHHH
.hHHhHHHHHHHhHH.
.hhHhHHHhHHHhHhh
..hhhHHhhHHhhhh.
...hhhHhhHhhhh..
....hhh.hhhh....
""",
        "body": """
.....tTTTTTTt...
....RRTTTTTTRR..
..RRRrRTTTtRrRR.
SSrR.rRtTTtRrRR.
SS...rRRTTtRrRr.
.....rkktTtkrSS.
.....rRRRTtRr...
....rRRRrRRRRr..
....ggggrgggg...
......pp..pp....
......KK..KK....
......KK..KK....
""",
    },
}


MORE_EYES = {
    "hurt": """
e.......e
.e.....e.
e.......e
""",
    "focus": """
.........
.ee...ee.
..e...e..
""",
}


def view(side):
    """돌아선 모습. 앞모습은 swordsman.py의 기준 그림이다."""
    canvas, art = [[None] * WIDE for _ in range(HIGH)], VIEWS[side]
    put = lambda a, x, y: paint(canvas, a, x + LEFT, y + TOP, COLORS)
    flip = lambda a: "\n".join(row[::-1] for row in a.strip("\n").split("\n"))
    if side == "side":
        put(TAIL, 2, 15)
        put(SWORD_LEVEL, 17, 17)
        put(art["body"], 6, 15)
        put(art["head"], 5, 1)
        put(art["eyes"], 11, 11)
    else:
        put(flip(SWORD), -5, 8)
        put(art["body"], 4, 15)
        put(art["head"], 5, 1)
    outline(canvas)
    return canvas


def shift(p, d):
    return p[0] + d[0], p[1] + d[1]


def pose(eyes="normal", tail="rest", tail_at=(0, 0), arm="down", grip=(0, 0), sword=SWORD, sword_at=(0, 0), legs="stand", lean=(0, 0), body=(0, 0), hand=(GRIP, (17, 17)), over=False, air=False, effects=()):
    """몸은 body만큼, 머리는 거기에 lean을 더한 만큼 옮긴다. 다리는 발바닥 줄에 두고, air일 때만 몸에 붙인다.

    effects는 (이름, 번호, x, y) 목록이다. 몸의 테두리를 두른 뒤에 얹는다.
    """
    canvas = [[None] * WIDE for _ in range(HIGH)]
    put = lambda art, at, d=(0, 0): paint(canvas, art, at[0] + d[0] + LEFT, at[1] + d[1] + TOP, COLORS)
    put(TAILS[tail], (9 - len(TAILS[tail].strip("\n").split("\n")[0]), 15), shift(body, tail_at))
    if sword and not over:
        put(sword, (18, 8), shift(shift(body, grip), sword_at))
    legs = LEGS[legs]
    put(legs, (6, 24 if air else 27 - len(legs.strip("\n").split("\n"))), (body[0], body[1] if air else 0))
    put(TORSO, (6, 15), body)
    if arm:
        put(ARM[arm], (6 if arm == "back" else 7, 17), body)
    put(*hand, shift(body, grip))
    put(HEAD, (5, 1), shift(body, lean))
    put({**EYES, **MORE_EYES}[eyes], (9, 11), shift(body, lean))
    if sword and over:  # 머리보다 앞에 오는 검
        put(sword, (18, 8), shift(shift(body, grip), sword_at))
        put(*hand, shift(body, grip))
    outline(canvas)
    for name, k, x, y in effects:
        stamp(canvas, draw(name, k), x + LEFT, y + TOP)
    return canvas


MOVES = {
    # 이름: (초당 장수, 그림들)
    "idle": (5, [pose(), pose(tail="lift"), pose(tail="wave", legs="low", body=(0, 1)), pose(legs="low", body=(0, 1), tail="lift")]),
    "walk": (8, [
        pose(legs="step_a", body=(0, 1), arm="back", tail="lift"),
        pose(legs="pass_a", tail="wave"),
        pose(legs="step_b", body=(0, 1), arm="front", tail="lift"),
        pose(legs="pass_b", tail="rest")]),
    "run": (10, [
        pose(legs=legs, body=(1, up), lean=(2, 0), tail=tail, arm=arm, sword=SWORD_LEVEL, sword_at=(3, 8), hand=(GRIP_LOW, (17, 17)), air=up < 0)
        for legs, up, tail, arm in (("run_a", -2, "fly", "front"), ("run_b", 0, "fly2", "down"), ("run_c", -2, "fly", "back"), ("run_d", 0, "fly2", "down"))]),
    "slash": (12, [
        pose(eyes="focus", body=(-1, 1), lean=(-1, 0), legs="low", tail="lift", sword="\n".join(r[::-1] for r in SWORD_LEVEL.strip("\n").split("\n")), sword_at=(-16, -11), hand=(GRIP_OVER, (17, -1))),
        pose(eyes="focus", body=(3, 1), lean=(2, 0), legs="lunge", tail="fly", sword=SWORD_LOW, sword_at=(3, 10), hand=(GRIP_LOW, (17, 17)), effects=[("slash", 0, 15, -6)]),
        pose(eyes="focus", body=(3, 1), lean=(2, 1), legs="lunge", tail="fly2", sword=SWORD_LOW, sword_at=(3, 10), hand=(GRIP_LOW, (17, 17)), effects=[("slash", 1, 15, -6)]),
        pose(body=(1, 1), lean=(1, 0), legs="low", tail="wave", sword=SWORD_LEVEL, sword_at=(3, 8), hand=(GRIP_LOW, (17, 17))),
        pose(tail="lift")]),
    "jump": (6, [
        pose(body=(0, 1), legs="low", tail="rest"),
        pose(body=(0, -6), legs="tuck", tail="rest", air=True, effects=[("dust", 0, 8, 23)]),
        pose(body=(0, -5), legs="dangle", tail="wave", tail_at=(0, -4), arm="back", air=True),
        pose(body=(0, 1), lean=(0, 1), legs="low", tail="wave", tail_at=(0, -3), effects=[("dust", 1, -3, 23), ("dust", 1, 18, 23)])]),
    # 공중의 두 장. 뛰는 높이는 게임과 필름이 정하므로 제자리에 그리고 먼지도 넣지 않는다.
    "leap": (6, [pose(legs="tuck", tail="rest", air=True), pose(legs="dangle", tail="wave", tail_at=(0, -4), arm="back", air=True)]),
    "hurt": (8, [
        pose(eyes="hurt", body=(-2, 0), lean=(-2, 0), legs="lunge", tail="wave", tail_at=(1, -1), arm="front", grip=(1, -2)),
        pose(eyes="hurt", body=(-3, 0), lean=(-1, 0), legs="stand", tail="lift", arm="front", grip=(1, -1))]),
    "cheer": (6, [
        pose(eyes="smile", body=(0, 1), legs="low"),
        pose(eyes="smile", body=(0, -5), legs="tuck", tail="wave", sword_at=(-1, -9), hand=(GRIP_UP, (18, 9)), arm="back", over=True, air=True),
        pose(eyes="smile", body=(0, -3), legs="dangle", tail="lift", sword_at=(-1, -9), hand=(GRIP_UP, (18, 9)), arm="back", over=True, air=True)]),
}


def trot(name):
    """네발짐승의 걸음 네 장. 막대 다리를 대각선으로 둘씩 한 도트 든다. 든 순간에는 몸도 한 도트 뜬다."""
    colors, art = BEASTS[name]
    rows = art.strip("\n").split("\n")
    wide = max(map(len, rows))
    rows = [row.ljust(wide, ".") for row in rows]
    low = rows[-1]
    starts = [x for x in range(wide) if low[x] != "." and (x == 0 or low[x - 1] == ".")]
    frames = []
    for lifted in ((), (0, 3), (), (1, 2)):
        canvas = [[None] * (wide + 3) for _ in range(len(rows) + 3)]
        up = bool(lifted)
        paint(canvas, "\n".join(rows[:-1]), 1, 2 - up, {**colors, "e": OUTLINE})
        for leg, x in enumerate(starts):
            end = low.find(".", x)
            foot = low[x:end if end > 0 else wide]
            y = len(rows) + 1
            if leg in lifted:  # 든 다리는 한 도트 앞으로 나간다
                for i in range(len(foot)):
                    canvas[y - 2][x + 1 + i] = canvas[y - 3][x + 1 + i] = None
                paint(canvas, foot, x + 2, y - 2, colors)
                paint(canvas, rows[-2][x:x + len(foot)], x + 2, y - 3, colors)
            else:
                paint(canvas, foot, x + 1, y, colors)
                if up:
                    paint(canvas, rows[-2][x:x + len(foot)], x + 1, y - 1, colors)
        outline(canvas)
        frames.append(canvas)
    return frames


def cut(canvases):
    """그림이 있는 만큼만 남긴다. 모두 같은 자리를 자르므로 움직임은 그대로다."""
    on = [(x, y) for c in canvases for y, row in enumerate(c) for x, v in enumerate(row) if v]
    xs, ys = [x for x, _ in on], [y for _, y in on]
    return [[row[min(xs):max(xs) + 1] for row in c[min(ys):max(ys) + 1]] for c in canvases]


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
    rows = [side_by_side(cut(frames), gap=3) for _, frames in MOVES.values()] + [side_by_side(cut([pose(), view("side"), view("back")]), gap=3)]
    wide = max(len(row[0]) for row in rows)
    save(out / "moves@4x.png", [line + [None] * (wide - len(line)) for row in rows for line in row + [[]] * 4], 4)
