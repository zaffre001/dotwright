"""할아버지와 눈사람. 도트를 글자로 찍는다.   python -m dotwright sheet bench_pair.py --out out"""
from dotwright import OUTLINE, Brief, blank, lean, paint, sheets, tilt
from dotwright.stamp import stamp

BRIEF = Brief(
    sentence="할아버지가 제 목도리를 눈사람에게 둘러 주고는 재채기를 한다.",
    keep=("눈사람 목에 둘둘 감긴 붉은 목도리", "흰 콧수염과 납작모자", "튀어 나가는 고개"),
    drop={"할아버지의 턱수염": "붉은 옷과 만나면 산타로 읽힌다", "눈사람의 모자와 양동이": "목도리가 묻힌다", "안경과 코": "점눈과 볼이면 된다"},
    push="목도리가 눈사람의 볼까지 덮도록 굵고 길다",
    size=(122, 80), colors=38,
)
FACE = ("#f08c7c", "#f49848", "#c86438", "#6c4438")
C = {"s": "#f8cca4", "S": "#e0a080", "b": "#f08c7c", "e": OUTLINE, "h": "#fffaf4", "H": "#ccd0e4",
     "c": "#7ca894", "C": "#547c74", "d": "#40605c", "v": "#f4f4ff",
     "y": "#d8a058", "k": "#a86c44", "Y": "#ecc07c", "p": "#746488", "q": "#54486c", "o": "#80504c", "O": "#5c3840", "u": "#7c2c3c",
     "r": "#dc4440", "R": "#a82c40", "t": "#f8d498", "w": "#fff8ec", "m": "#ccd8f0", "n": "#98a8d8", "g": "#f49848", "G": "#c86438", "z": "#6c4438", "f": "#4c8468"}

CAP = """
...........cccccccccc...............
........cccccccccccccccc............
......ccccccccccccccccccccc.........
....ccccccccccccccccccccccccc.......
...cccccccccccccccccccccccccccc.....
..cccccccccccccccccccccccccccccc....
.cccccccccccccccccccccccccccccccc...
.cccccccccccccccccccccccccccccccc...
ccccccccccccccccccccccccccccccccccc.
ccccccccccccccccccccccccccccccccccc.
cccccccccccccccccccccccccccccccccccc
CCCCCCCCCCCCCCCCCCCCCCdddddddddddddddd
.CCCCCCCCCCCCCCCCCCCddddddddddddddddd
......................dddddddddddddd
"""
# 모자 밑에도 둥근 머리를 다 찍는다. 재채기에 모자가 뜨면 민머리가 그대로 드러난다
DOME = """
............ssssssss............
.........ssssssssssssss.........
.......ssssssssssssssssss.......
......ssssssssssssssssssss......
....hhssssssssssssssssssssss....
...hhhhssssssssssssssssssssss...
..hhhhhsssssssssssssssssssssss..
..hhhhhhssssssssssssssssssssss..
.hhhhhhhsssssssssssssssssssssss.
.hhhhhhhsssssssssssssssssssssss.
hhhhhhhhssssssssssssssssssssssss
hhhhhhhhssssssssssssssssssssssss
hhhhhhhhssssssssssssssssssssssss
hhhhhhhhssssssssssssssssssssssss
hhhhhhhhssssssssssssssssssssssss
"""
HEAD = """
hhhhhhhhssssssssssssssssssssssss
hhhhhhhhssssssssssssssssssssssss
hhhhhhhhssssssssssssssssssssssss
hhhhhhhsssssssssssssssssssssssss
hhhhhhhsssssssssssssssssssssssss
hhhhSSSSssssssssssssssssssssssss
hhhSSssSSsssssssssssssssssssssss
hhhSssssSsssssssssssssssssssssss
hhhSSsssSsssssssssssssssssssssss
hhhhSSsSSsssssssssssssssssssssss
.hhhhSSSssssssssssssssssssssssss
.hhhhhhsssssssssssssssssssssssss
.hhhhhssssssssssssssssssssssssss
..hhhhsssssssssssssssssssssssss.
..hhhssssssssssssssssssssssssss.
...hhssssssssssssssssssssssssss.
.....ssssssssssssssssssssssss...
......sssssssssssssssssssssss...
........sssssssssssssssssss.....
"""
OPEN = """
.hhhhh.....hhhh
hhhh........hhh
...............
..ee.......ee..
..ee.......ee..
..ee.......ee..
...............
bbbb.........bb
bbbb.........bb
"""
FOND = """
.hhhhh.....hhhh
hhhh........hhh
...............
...............
..ee.......ee..
..ee.......ee..
...............
bbbb.........bb
bbbb.........bb
"""
SHUT = """
.hhhhh.....hhhh
hhhh........hhh
...............
...............
eeeee.....eeee.
...............
...............
bbbb.........bb
bbbb.........bb
"""
TIGHT = """
...............
hhhhh.....hhhhh
...............
ee...........ee
..ee.......ee..
ee...........ee
...............
bbbbb.......bbb
bbbbb.......bbb
"""
TASH = """
....hhhhhh.hhhh..
..hhhhhhhhhhhhhhh
.hhhhhhhhhhhhhhhhh
hhhhhhhHHHHhhhhhhh
hhhhh.......hhhhh
"""
MOUTH = """
.uuuu.
uuuuuu
uuuuuu
.uuuu.
"""
# 등은 한 줄, 배가 가장 나온다. 목도리가 없어 목살이 보인다
BODY = """
...yyyyyyYYssssssYYyy...
..yyyyyyyYYYssssYYYyyy..
.yyyyyyyyyYYYssYYYyyyyy.
.yyyyyyyyyyYYYYYYyyyyyy.
.yyyyyyyyyyyYYYYyyyyyyy.
yyyyyyyyyyyyyykyyyyyyyyy
yyyyyyyyyyyyyykyyyyyyyyy
yyyyyyyyyyyyyykyooyyyyyy
yyyyyyyyyyyyyykyooyyyyyy
yyyyyyyyyyyyyykyyyyyyyyy
yyyyyyyyyyyyyykyyyyyyyyy
yyyyyyyyyyyyyykyyyyyyyyyy
yyyyyyyyyyyyyykyooyyyyyyy
yyyyyyyyyyyyyykyooyyyyyyyy
yyyyyyyyyyyyyykyyyyyyyyyyyy
yyyyyyyyyyyyyykyyyyyyyyyyyy
kkkkkkkkkkkkkkkkkkkkkkkkkkk
"""
REACH = """
.......................YY...ss..
..................yyyyyYYYsssss.
.............yyyyyyyyyyYYYssssss
.......yyyyyyyyyyyyyyyyYYYssssss
...yyyyyyyyyyyyyyyyyyyykYY.ssss.
.yyyyyyyyyyyyyyyyyyykkkk........
.yyyyyyyyyyyyyyykkkk............
kyyyyyyyyyyykkkk................
kkyyyyyykkkk....................
.kkkkkkk........................
"""
# 목도리 끝을 쥔 팔. 어깨는 REACH와 같은 자리다
HOLD = """
..................YY..ss..
.............yyyyyYYyssss.
........yyyyyyyyyyYYYsssss
...yyyyyyyyyyyyyyyYYYsssss
.yyyyyyyyyyyyyyyykkYY.sss.
.yyyyyyyyyyyyykkkk........
.yyyyyyyyyykkkk...........
kyyyyyyykkkk..............
kkyyykkkk.................
.kkkkk....................
"""
BAND = """
..........rrttr
.....rrttrrrttr
rrrttrrrttrrrrr
rrrttrrrttrrrrR
rrrrrrrrrRRRRR.
RRRRRRRRR......
"""
END = """
.rrrrrR
.rrrrrR
.rrrrrR
.tttttt
.rrrrrR
.rrrrrR
.rrrrRR
.rrrrR.
.ttttt.
.rrrrR.
rrrrrR.
rrrrrR.
tttttt.
rrrrrR.
r.rr.r.
"""
FAR_HAND = """
.kkkSS..
kkkkSSS.
.kkSSSS.
...SSS..
"""
LAP = """
.yyyyyy...........
.yyyyyyy..........
.yyyyyyyy.........
.kyyyyyyyy........
..kyyyyyyyy.......
...kyyyyyyyy......
....kyyyyyyyYY....
.....kyyyyyYYYss..
......kkyyyYYssss.
........kkkkYssss.
.............SSS..
"""
WIPE = """
....................ssss
..................YYssss
................yYYYssss
..............yyyyYYsSS.
............yyyyyyyYk...
..yyyyy...yyyyyyyyyk....
.yyyyyyyyyyyyyyyyykk....
.yyyyyyyyyyyyyyyykk.....
kyyyyyyyyyyyyykkk.......
kkyyyyyyyyykkkk.........
.kkkkkkkkkkk............
"""
LEG = """
pppppppppppppppppppppp....
pppppppppppppppppppppppp..
ppppppppppppppppppppppppp.
pppppppppppppppppppppppppp
qqqqqqqqqqqqqqqqpppppppppp
................pppppppppp
................qqqqqqqqqq
................ooooooooo.
................ooooooooo.
................oooooooooo
................ooooooooooo
................OOOOOOOOOOO
"""
KICK = """
pppppppppppppppppppppp......
pppppppppppppppppppppppp....
pppppppppppppppppppppppppp..
pppppppppppppppppppppppppp..
qqqqqqqqqqqqqqqqpppppppppooo
.................ppppppqoooo
..................qqqqooooooo
...................ooooooooO
....................oooooOO.
.....................ooOO...
"""
def powdered(level):
    """모자에 앉은 눈. 0이면 털려 나간 뒤다."""
    lines = [list(line) for line in CAP.strip("\n").split("\n")]
    drifts = {0: (), 1: ((0, 11, 21), (1, 11, 20), (2, 14, 18)), 2: ((0, 11, 21), (1, 8, 24), (2, 6, 26), (3, 6, 14), (3, 19, 25), (4, 8, 11))}[level]
    for row, a, b in drifts:
        for i in range(a, b):
            lines[row][i] = "v" if lines[row][i] == "c" else lines[row][i]
    return "\n".join(map("".join, lines))


dark = lambda art: art.translate(str.maketrans("poqO", "qOqO"))
SKULL, PAD = 10, 10  # 이마 위로 둥근 머리의 줄 수, 모자가 떠오를 빈 줄
GRAMPA = 72, 68 + PAD
ARMS = {"reach": (REACH, 20, 39), "hold": (HOLD, 20, 37), "lap": (LAP, 22, 39), "wipe": (WIPE, 20, 32)}


def grampa(nod=0, face=OPEN, arm="reach", gape=False, kick=False, hop=0, rear=0, tug=0, powder=2):
    """nod: 튀어 나간 고개(0~4), rear: 들이마시며 젖힌 고개(0~2), hop: 모자가 뜬 도트. 12를 넘으면 둥근 머리가 다 드러난다. 골반은 언제나 그 자리다."""
    bow, fall, slope = (0, 1, 2, 3, 3)[nod], (0, 1, 2, 3, 4)[nod], min(nod, 3) - rear
    x, y = 9 + bow + nod - rear, 17 + fall - rear // 2
    fx, fy = x + 16, y + 4 + (slope // 2 if slope > 0 else 0)
    art, ax, ay = ARMS[arm]
    legs = KICK if kick else LEG
    push = bow - (1 if rear else 0)
    parts = [("far_leg", dark(legs), 20, 49), ("leg", legs, 15, 50), ("body", lean(BODY, push), 15 + min(push, 0), 35)]
    parts += [("far_arm", FAR_HAND, 42 + bow + tug, 46 if arm == "reach" else 44)] if arm in ("reach", "hold") else []
    parts += [("dome", tilt(DOME, max(min(slope, 1), -1)), x, y - SKULL)]  # 정수리는 덜 기울인다. 얼굴만큼 기울이면 한쪽으로 쏠린다
    parts += [("head", tilt(HEAD, slope), x, y), ("face", face, fx, fy)]
    parts += [("mouth", MOUTH, fx + 5, fy + 12)] if gape else []
    parts += [("tash", tilt(TASH, max(min(slope, 1), -1)), fx, fy + 8 - (1 if gape else 0)), ("hat", tilt(powdered(powder), 0 if hop > 6 else slope), x - 2 + hop // 7, y - 13 - hop)]
    parts += [("band", BAND, 40 + tug, 35), ("end", END, 39 + tug, 39)] if arm == "hold" else []
    parts += [("arm", lean(art, push, 3) if arm not in ("reach", "hold") else art, ax + min(push, 0) + tug, ay)]
    return [(name, art, px, py + PAD) for name, art, px, py in parts]


SNOW_HEAD = """
.........wwwwwwwwww.........
......wwwwwwwwwwwwwwww......
....mwwwwwwwwwwwwwwwwwww....
...mmwwwwwwwwwwwwwwwwwwww...
..mmwwwwwwwwwwwwwwwwwwwwww..
.mmmwwwwwwwwwwwwwwwwwwwwwww.
.mmwwwwwwwwwwwwwwwwwwwwwwww.
mmmwwwwwwwwwwwwwwwwwwwwwwwww
mmmwwwwwwwwwwwwwwwwwwwwwwwww
mmmwwwwwwwwwwwwwwwwwwwwwwwww
mmmmwwwwwwwwwwwwwwwwwwwwwwww
mmmmwwwwwwwwwwwwwwwwwwwwwwww
mmmmmwwwwwwwwwwwwwwwwwwwwwww
.mmmmmwwwwwwwwwwwwwwwwwwwww.
.mmmmmmmwwwwwwwwwwwwwwwwwww.
..mmmmmmmmwwwwwwwwwwwwwwww..
...mmmmmmmmmmwwwwwwwwwwww...
....mmmmmmmmmmmmmmmwwww.....
"""
SNOW_FACE = """
...ee........ee.
...ee........ee.
...ee........ee.
................
.....gggg.......
.ggggggggg......
gggggggggGG.....
..GGGGGGG.......
"""
SNOW_BODY = """
........wwwwwwwwwwwwwwwwwwww........
.....mmwwwwwwwwwwwwwwwwwwwwwwwww....
...mmmwwwwwwwwwwwwwwwwwwwwwwwwwwww..
..mmmwwwwwwwwwwwwwwwwwwwwwwwwwwwwww.
.mmmmwwwwwwwwwwwwwwwwwwwwwwwwwwwwww.
.mmmwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww
mmmmwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww
mmmmwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww
mmmmmwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww
mmmmmwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww
nmmmmmwwwwwwwwwwwwwwwwwwwwwwwwwwwwww
nnmmmmmmwwwwwwwwwwwwwwwwwwwwwwwwwwww
.nnmmmmmmmmwwwwwwwwwwwwwwwwwwwwwwwm.
.nnnnmmmmmmmmmmmwwwwwwwwwwwwwwwwmmm.
..nnnnnnmmmmmmmmmmmmmmmmmmmmmmmmmm..
....nnnnnnnnnnnnnnnnnnmmmmmmmmmm....
"""
WRAP = """
......rrttrrrrrrrrttrrrrr.....
...rrrrttrrrrrrrrttrrrrrrrrr..
.rrrrrttrrrrrrrrttrrrrrrrrrrr.
rrrrrttrrrrrrrrttrrrrrrrrrrrrr
RRrrrttrrrrrrrrttrrrrrrrrrrrRR
.RRRRRRrrrrrrrrrrrrrrrrrRRRRR.
rrrrRRRRRRRRRRRRRRRRRRRRRttrrr
rrrrrrrrttrrrrrrrrrttrrrrttrrr
.rrrrrrrrttrrrrrrrrrttrrrrrrr.
..RrrrrrrttrrrrrrrrrttrrrrRR..
.....RRRRRRRRRRRRRRRRRRRR.....
"""
TAILS = {"down": ("""
.rrrrrrR
rrrrrrrR
rrrrrrrR
rrrrrrRR
rrrrrrR.
ttttttt.
rrrrrrR.
rrrrrrR.
ttttttt.
rrrrrrR.
rrrrrrRR
.tttttt.
.rr.rr..
""", 32, 40), "lift": ("""
rrrrrr............
rrrrrrrrr.........
rrrrrrrrrrrr......
.RrrrrrrrrrttrR...
...RRrrrrrrttrrr..
......RRrrttrrrtt.
.........RrttrrttR
...........RRttrrr
..............ttrr
..............rr..
""", 35, 36), "fly": ("""
...............rrttrrrr....
.......rrrrrrrrrrttrrrrttr.
rrrrrrrrrrrrrrrrttrrrrttrrr
rrrrrrrrrrrrrrrrttrrrrttrr.
rrrrrrrrrrRRRRRrttrrrrttrrr
RRRRRRRRRR....RRttRRRRttrr.
.....................RRttrr
""", 35, 32), "wave": ("""
rrrrr......................
rrrrrrrrr........rrttrr....
rrrrrrrrrrrrrrrrrrrttrrrtt.
rrrrrrrrrrrrrrrrrrttrrrttrr
RRRrrrrrrrrrrrrrrrttrrrttr.
...RRRRrrrrrrrRRRRttRRRttrr
.......RRRRRRR.......RRttr.
""", 35, 32), "drop": ("""
rrrrrrR......
rrrrrrrrR....
.rrrrrrrrR...
..rrrrrrrR...
...rrrrrrrR..
...tttttttt..
....rrrrrrrR.
....rrrrrrrR.
.....ttttttt.
.....rrrrrrrR
......rrrrrrR
......tttttt.
......rr.rr..
""", 34, 38)}
KNOT = """
.rrrrr.
rrrrrrR
rrrrrrR
rrrrrRR
rrrrrrR
.RRRRR.
"""
BUTTONS = """
ee
ee
..
..
..
ee
ee
"""
SPRIG = """
..f....
..ff..f
f..f.ff
ff.fff.
.ffff..
...f...
...z...
"""
SNOWMAN = 74, 60


def snowman(tail="down", sway=0, snug=0):
    """sway: 재채기 바람에 밀린 머리. snug: 할아버지가 당겨 조인 도트."""
    art, x, y = TAILS[tail or "down"]
    loose = [("tail", art, x, y)] if tail else []
    return [("sprig", SPRIG, 28 + sway + min(sway, 1), 6), ("body", SNOW_BODY, 11, 39), *loose, ("button", BUTTONS, 22, 43), ("head", SNOW_HEAD, 15 + sway, 12), ("face", SNOW_FACE, 14 + sway, 18),
            ("scarf", WRAP, 14 + snug, 30), *([("knot", KNOT, 32, 34)] if tail else [])]


PAIR = 37  # 할아버지 캔버스의 왼쪽에서 눈사람 캔버스의 왼쪽까지


def both(a, b, gap=0):
    canvas = blank(122, 70 + PAD)
    stamp(canvas, sheets.compose(SNOWMAN, b, C), PAIR + gap, PAD)
    stamp(canvas, sheets.compose(GRAMPA, a, C), 0, 0)
    return canvas


APART = 1  # 눈사람
SEATED = grampa()
LOOKS = {1: ((9, 17 + PAD, 32, 19), (64, 36 + PAD))}  # 눈사람의 목도리를 본다


def draw():
    return [both(grampa(face=FOND, arm="hold"), snowman(None)), both(grampa(face=FOND), snowman()), both(grampa(rear=2, face=SHUT, arm="lap", gape=True), snowman("down")),
            both(grampa(nod=4, face=TIGHT, arm="lap", kick=True, hop=15, powder=0), snowman("fly", sway=1)), both(grampa(nod=1, face=SHUT, arm="wipe", powder=1), snowman("drop"))]
