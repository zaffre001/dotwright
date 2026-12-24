"""파티클 여덟 가지. 베기, 폭발, 물보라, 레벨 업, 모닥불, 마법, 낙엽, 보물 상자.

    python -m dotwright draw particles.py

EFFECTS는 게임에도 그대로 쓴다. EFFECTS["boom"].frames(12)가 그림들과 터진 자리를 준다.
"""
from beasts import beast
from dotwright import *
from dotwright.particles import Burst, Effect, Flip
import moves

LOOP = Loop(seconds=4, fps=12)
CW, CH, GAP = 78, 66, 2
W, H = GAP + 4 * (CW + GAP), GAP + 2 * (CH + GAP)
C = {"w": "#ffffff", "y": "#ffe08a", "Y": "#ffb43c", "o": "#f07a34", "r": "#c8404c", "R": "#8c2c48",
     "s": "#8c8498", "S": "#5c5470", "d": "#d8c4a0", "D": "#a88c70", "b": "#a8e4f8", "B": "#58b0e0", "n": "#3478b8",
     "g": "#e89440", "G": "#b85c30", "l": "#f4c860", "m": "#c890f0", "M": "#8858c8", "k": "#4a3440", "c": "#9cf0d8"}

# 조각. 태어날 때 크고, 나이를 먹으면 작아진다 ------------------------------
STAR = "...w...\n...w...\n..www..\nwwwwwww\n..www..\n...w...\n...w..."
GLINT = "..y..\n..y..\nyywyy\n..y..\n..y.."
SPARK = ".y.\nywy\n.y."
FLASH = """
.......w.........
..w....ww....w...
...ww..www..ww...
....wwwwwwwww....
...wwwwyyywwww...
..wwwyyyyyyywww..
wwwwyyyyyyyyywwww
.wwwyyyyyyyyywww.
..wwyyyyyyyyyww..
..wwwyyyyyyywwwww
...wwwwyyywwww...
....wwwwwwwww....
...ww..www...ww..
..w.....ww.....w.
.........w.......
"""
BLAZE = ("..yyyy..\n.yywwyy.\nyywwwwyy\nyywwwwyy\nyyywwyyy\n.yyyyyy.\n..yyyy..",
         "..YYYY..\n.YYYYYY.\nYYYyyYYY\noYYyyYYY\nooYYYYYo\n.ooYYoo.\n..oooo..",
         "..oooo..\n.oooooo.\nooooYooo\nroooooor\nrroooorr\n.rrrrrr.",
         ".rrrr.\nrrrrrr\nRrrrrR\nRRrrRR\n.RRRR.",
         ".ssss.\nssssss\nSssssS\n.SSSS.", ".sss.\nssssS\n.SSS.", "ss\nSS")
FLAME = (".YY.\nYyyY\nYyyY\n.YY.", ".oo.\noYYo\noooo", ".oo.\noorr\n.rr.", "rr\nrr", "r\nr")
FIRE = ("""
........o.........
.......oo.........
.......ooo....o...
...o..oooo...oo...
..oo..oYYoo..oo...
..oo.ooYYYoo.ooo..
..oooooYYYYoooYo..
.ooYYooYyyYYooYoo.
.oYYYYYYyyyYYYYYo.
.oYYyYYyyyyYYyYYo.
ooYyyyYyywyyyyyYoo
oYYyyyyywwwyyyyYYo
oYYyywyywwwyywyYYo
.oYyywwwwwwwwwyYo.
..oYywwwwwwwwyYo..
""", """
..........o.......
..........oo......
...o.....ooo......
..oo.....ooo..o...
..ooo...ooYoo.oo..
..oooo..oYYoo.oo..
..oYoooooYYYoooo..
.ooYYooYYyyYYoYoo.
.oYYYYYYyyyYYYYYo.
.oYyYYYyyyyyYYyYo.
ooYyyYyyywyyyyyYoo
oYYyyyyywwwyyyyYYo
oYYyywyywwwyywyYYo
.oYyywwwwwwwwwyYo.
..oYywwwwwwwwyYo..
""", """
......o...........
.....oo.......o...
.....ooo.....oo...
..o..oooo....oo...
..oo.ooYoo..ooo...
.ooo.oYYYoo.oYoo..
.ooYooYYYYoooYYo..
.oYYYoYyyYYooYYoo.
.oYYYYYyyyYYYYYYo.
.oYyYYyyyyyYYyyYo.
ooYyyyyywyyyyyyYoo
oYYyyyywwwyyyyyYYo
oYYyywywwwyyywyYYo
.oYyywwwwwwwwwyYo.
..oYywwwwwwwwyYo..
""")
PILLAR = tuple("\n".join(row.center(28, ".") for row in ["y" * a + "w" * b + "y" * a] * 46) for a, b in ((4, 12), (3, 16), (3, 10), (2, 6), (1, 3)))
SMOKE = (".sss.\nsssss\nsssSS\n.SSS.", ".ss.\nssSS\n.SS.", "ss\nSS")
DUST = (".ddd.\nddddd\ndddDD\n.DDD.", ".dd.\nddDD\n.DD.", "dd\nDD", "D")
DROP = (".b.\nbBB\nBBB\n.n.", "b\nB\nB", "B\nB")
CHIP = ("SSS\nSkS\n.S.", "SS\nSk", "SS\nkS", "SS")
LEAF = ("gg...\ngggG.\n.gGGG\n...GG", ".ggg.\nggGGG", ".g\ngg\ngG\n.G", "..ggg\nggGG.\n.GG..")
GOLD = (".YYYY.\nYYyyYY\nYyyyYo\nYyyYYo\nYYYYoo\n.oooo.", ".YYY\nYyYo\nYyYo\nYyYo\nYYYo\n.oo.", "YY\nyo\nyo\nyo\nyo\nYo", ".YYY\nYYyo\nYyYo\nYyYo\nYYYo\n.oo.")
STREAK = ("y\ny\nw\nw\nw\nw\ny\ny", "y\ny\nw\nw\ny", "y\ny\ny", "y\ny")
MOTE = (".m.\nmwm\n.m.", "..m..\n.mwm.\nmwwwm\n.mwm.\n..m..", ".m.\nmwm\n.m.", ".M.\nMmM\n.M.", "mM\nMM", "M")
ORB = "..mmm..\n.mwwmm.\nmwwmmmm\nmwmmmmm\nmmmmmmM\n.mmmMM.\n..MMM.."
RING = ("..yyyy..\nyy....yy\nyy....yy\n..yyyy..", "...yyyyyyyy...\nyyy........yyy\ny............y\nyyy........yyy\n...yyyyyyyy...",
        "....YYYYYYYYYYYY....\nYYYY............YYYY\nY..................Y\nY..................Y\nYYYY............YYYY\n....YYYYYYYYYYYY....")
RIPPLE = ("..bbbbbb..\nbb......bb\n..bbbbbb..", "...bbbbbbbbbb...\nbbb..........bbb\n...bbbbbbbbbb...", "....BBBB..BBBBBB....\nBBBB............BBBB\n....BBBBBB..BBBB....")
CROWN = ("...b......b...\n.b.bb.bb.bb.b.\n.bbBbbBBbbBbb.\n..BBBBBBBBBB..", "..b...b....b..\nb.....b.....b.\n.b.bb.bb.bb..b\n.bBBbBBBBbBBb.\n..BBBBBBBBBB..", ".b..........b.\n..............\n..b..bb..b....\n..BBbBBBbBBb..")

EFFECTS = {
    "slash": Effect((Flip((STAR, GLINT, SPARK), 0.08),
                     Burst(("yyy\nyyy", "YY\nYY", "oo", "o"), count=11, speed=(50, 130), life=(0.2, 0.45), drag=4, pull=140, way=(-60, 75), seed=3),
                     Burst(("dd\ndd", "D\nD"), count=5, speed=(30, 70), life=(0.4, 0.7), drag=1, pull=200, way=(20, 100), floor=15, seed=5)), C),
    "boom": Effect((Burst(BLAZE[4:], count=9, speed=(16, 40), life=(0.7, 1.3), drag=2.5, pull=-34, start=0.2, area=(9, 5), seed=8),
                    Burst(BLAZE, count=13, speed=(30, 105), life=(0.45, 0.85), drag=5, pull=-20, start=0.05, seed=2),
                    Burst(CHIP, count=8, speed=(90, 150), life=(0.7, 1.1), drag=1.2, pull=330, way=(25, 155), floor=9, seed=4),
                    Flip((FLASH, FLASH.replace("w", "y").replace("y", "Y")), 0.06)), C),
    "splash": Effect((Flip(RIPPLE, 0.17, at=(0, 2)), Flip(CROWN, 0.09, at=(0, -2)),
                      Burst(DROP, count=10, speed=(55, 105), life=(0.35, 0.6), drag=1, pull=300, way=(55, 125), area=(5, 0), floor=2, bounce=0, seed=6)), C),
    "level": Effect((Flip(PILLAR, 0.08, at=(0, -23)), Flip(RING, 0.1, start=0.05),
                     Burst(STREAK, count=18, speed=(45, 95), life=(0.4, 0.75), drag=0.6, way=(90, 90), area=(22, 3), over=0.6, start=0.1, seed=1),
                     Burst((SPARK, GLINT, GLINT, SPARK, "y"), count=9, speed=(10, 24), life=(0.5, 0.9), drag=1, way=(60, 120), area=(24, 12), over=0.8, start=0.25, seed=9)), C),
    "fire": Effect((Burst(SMOKE, count=5, speed=(16, 24), life=(1.2, 1.7), drag=0.4, way=(80, 100), area=(3, 1), sway=3, start=0.3, seed=3),
                    Burst(FLAME, count=16, speed=(12, 26), life=(0.4, 0.8), drag=0.5, pull=-22, way=(75, 105), area=(6, 1), seed=7),
                    Flip((FIRE[0], FIRE[1], FIRE[2], FIRE[1]) * 4, 0.125, at=(0, 1)),
                    Burst(("yy", "Y", "o"), count=9, speed=(26, 48), life=(0.7, 1.3), drag=0.5, pull=-12, way=(60, 120), area=(6, 2), sway=4, seed=5)), C, steady=2.0),
    "magic": Effect((*(Burst(MOTE, count=11, speed=(21, 21), life=(1.35, 1.35), drag=0.35, turn=0.62, way=(a, a), seed=2) for a in (0, 120, 240)),
                     Burst(("cc\ncc", "c\nc", "c"), count=8, speed=(14, 26), life=(1.0, 1.4), drag=0.4, lift=6, seed=8),
                     Flip((ORB,), 2.0)), C, steady=2.0),
    "leaves": Effect((Burst(LEAF * 3, count=16, speed=(9, 13), life=(2.2, 2.8), drag=0.05, turn=0.7, flat=0.3, lift=17, way=(0, 40), area=(6, 2), seed=4),
                      Burst(tuple(x.replace("g", "l").replace("G", "g") for x in LEAF * 3), count=14, speed=(8, 14), life=(2.0, 2.8), drag=0.05, turn=0.7, flat=0.3, lift=19, way=(170, 220), area=(6, 2), seed=11)), C, steady=4.0),
    "coins": Effect((Burst(GOLD * 3, count=9, speed=(105, 160), life=(1.1, 1.7), drag=0.9, pull=330, way=(72, 108), area=(6, 0), over=0.35, floor=9, bounce=0.45, edge=True, seed=6),
                     Burst((STAR, GLINT, SPARK), count=7, speed=(10, 60), life=(0.3, 0.6), drag=3, way=(30, 150), area=(9, 3), over=0.6, seed=2)), C),
    "dust": Effect((Burst(DUST, count=7, speed=(18, 46), life=(0.25, 0.5), drag=5, way=(0, 180), area=(5, 0), pull=-10, seed=1),), C),
}

# 곁에 서는 것들 --------------------------------------------------------
P = {**C, "e": OUTLINE, "t": "#e8c888", "T": "#c09858", "W": "#a06c44", "V": "#744830", "x": "#3c3850", "X": "#5c5878", "v": "#8884a8",
     "f": "#f88850", "F": "#d85c3c", "a": "#5c4cb0", "A": "#443488"}
DUMMY = """
.....tttttt.....
....tttttttt....
....tttttttt....
....ttettett....
....ttettett....
....tttttttt....
.....rrrrrr.....
.WWWWWWWWWWWWWW.
.VVVttttttttVVV.
....tttttttt....
....tTttttTt....
...ttTttttTtt...
...tttttttttt...
...TT.TTTT.TT...
......WWV.......
......WWV.......
......WWV.......
......WWV.......
"""
BOMB = """
......WW....
.....WW.....
....XXXX....
..xxxxxxxx..
.xxvvxxxxxx.
.xvvxxxxxxx.
xxvxxxxxxxxx
xxxxxxxxxxxx
xxxxxxxxxxxx
.xxxxxxxxxx.
.xxxxxxxxxx.
..xxxxxxxx..
....xxxx....
"""
FISH = ("""
.....fff.
....ffef.
...fffff.
..fffff..
f.fffF...
fffFF....
.ff......
.fff.....
""", """
f...ffff...
ff.ffffff..
.fffffffef.
.fffffffff.
ff.FFFFFF..
f...FFF....
""", """
.fff.....
.ff......
fffFF....
f.fffFF..
..fffff..
...fffff.
....ffef.
.....fff.
""")
LOGS = """
..WW..........WW..
.WVVWW......WWVVW.
.WVVWWWWWWWWWWVVW.
..WWWVVWWWWVVWWW..
.WWWWWWVVVVWWWWWW.
WVVWWWW....WWWWVVW
WVVWW........WWVVW
.WW............WW.
"""
CHEST = """
.WWWWWWWWWWWWWWWW.
WWWWWWWWWWWWWWWWWW
WVVVVVVVVVVVVVVVVW
YYYYYYYYYYYYYYYYYY
WWWWWWWYYYYWWWWWWW
WWWWWWWYkkYWWWWWWW
WWWWWWWYYYYWWWWWWW
VVVVVVVVVVVVVVVVVV
WWWWWWWWWWWWWWWWWW
VVVVVVVVVVVVVVVVVV
"""
LID = """
.WWWWWWWWWWWWWWWW.
WWWWWWWWWWWWWWWWWW
WVVVVVVVVVVVVVVVVW
WVVVVVVVVVVVVVVVVW
.kkkkkkkkkkkkkkkk.
.kkkkkkkkkkkkkkkk.
"""
HAT = """
......aa....
.....aaa....
....aaaa....
....aaaaa...
...YYYYYY...
aaaaaaaaaaaa
.AAAAAAAAAA.
"""
CELLS = (("slash", "#486c80", "#7ca070", "#64885c"), ("boom", "#504878", "#8c7488", "#746078"), ("splash", "#84c4d8", "#3c84b4", "#3478a8"), ("level", "#4c5c9c", "#6c8cb0", "#58749c"),
         ("fire", "#2c2c54", "#4c4460", "#3c3454"), ("magic", "#34285c", "#5c4478", "#4c3868"), ("leaves", "#e4c48c", "#b88c5c", "#a47850"), ("coins", "#385060", "#5c7470", "#4c6464"))
SOIL = 14  # 땅의 두께


def corner(k):
    return GAP + (k % 4) * (CW + GAP), GAP + (k // 4) * (CH + GAP)


def build(clock):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#1c1830"), (1, "#1c1830"))), light=Light(key_intensity=0, occlusion=0, bloom=0))
    board = scene.layer("board")
    for k, (name, back, top, low) in enumerate(CELLS):
        x, y = corner(k)
        put = lambda shape, color: board.paint(shape & rect(x, y, CW, CH), paper(color), plane=True)
        put(rect(x, y, CW, CH), back)
        put(rect(x, y + CH - SOIL, CW, SOIL), top)
        for a, w, d in ((4, 30, 7), (40, 34, 9), (16, 26, 11)):  # 땅의 넓은 얼룩. 자로 그은 띠가 되지 않게 어긋난다
            put(rect(x + a, y + CH - SOIL + d, w, 3), low)
    return scene


def act(stage):
    now = stage.clock.cycle() * LOOP.seconds
    spot = {name: (corner(k)[0] + CW // 2, corner(k)[1] + CH - SOIL + 5) for k, (name, *_) in enumerate(CELLS)}
    again = lambda first, every: (now - first) % every  # 정수 번 되풀이하는 시간
    hero = lambda move, k, x, y, **o: stage.put(moves.MOVES[move][1][k], x + 4, y + 6, light=1, **o)

    x, y = spot["slash"]
    t = again(0.4, 2.0)
    pose = 1 if t < 0.1 else 2 if t < 0.22 else 3 if t < 0.45 else 4 if t < 1.0 else 0 if t > 1.75 else None
    hero("slash", pose, x - 18, y, order=2) if pose is not None else hero("idle", 0, x - 18, y, order=2)
    stage.put(still(DUMMY, P), x + 23 + (3 if t < 0.12 else -2 if t < 0.24 else 1 if t < 0.36 else 0), y, light=1, order=1)
    EFFECTS["slash"].show(stage, x + 17, y - 15, t, order=3)

    x, y = spot["boom"]
    t = again(1.5, 4.0)
    if t > 2.0:
        hop = -2 if 2.0 < t < 2.1 else 0
        stage.put(still(BOMB, P), x, y + hop, light=1, order=1)
        Effect((Burst(("yy\nyy", "Y", "o"), count=7, speed=(18, 40), life=(0.15, 0.4), drag=2, seed=3), Flip((SPARK, GLINT), 0.1)), C, steady=0.4).show(stage, x + 3, y - 14 + hop, now, order=2)
    EFFECTS["boom"].show(stage, x, y - 8, t, order=3)

    x, y = spot["splash"]
    t = again(0.6, 2.0)
    sea = y - 3
    EFFECTS["splash"].show(stage, x - 17, sea, t, order=3)
    if t < 0.8:
        share = t / 0.8
        stage.put(still(FISH[0 if share < 0.35 else 1 if share < 0.62 else 2], P), x - 17 + round(34 * share), sea + 5 - round(4 * 38 * share * (1 - share)), light=1, order=2)
    EFFECTS["splash"].show(stage, x + 17, sea, t - 0.8, order=3)

    x, y = spot["level"]
    t = again(1.0, 4.0)
    if t < 1.5:
        hero("cheer", (0, 1, 1, 2, 2, 1, 1, 0)[min(int(t * 8), 7)] if t < 1.0 else 0, x, y, order=2)
    else:
        hero("idle", int(now * 5) % 4 if now * 5 % 4 else 0, x, y, order=2)
    EFFECTS["level"].show(stage, x, y - 2, t, order=1)
    Effect((EFFECTS["level"].parts[3],), C).show(stage, x, y - 8, t, order=3)

    x, y = spot["fire"]
    EFFECTS["fire"].show(stage, x, y - 12, now, order=1)
    stage.put(still(LOGS, P), x, y, light=1, order=2)

    x, y = spot["magic"]
    cat = beast("cat")
    stage.put(cat, x - 18, y, light=1, order=1)
    stage.put(still(HAT, P), x - 12, y - len(cat) + 5, light=1, order=2)
    EFFECTS["magic"].show(stage, x + 13, y - 32, now, order=3)

    x, y = spot["leaves"]
    stage.put(beast("fox"), x, y, light=1, order=2)
    EFFECTS["leaves"].show(stage, x, y - 5, now, order=3)

    x, y = spot["coins"]
    t = again(0.2, 4.0)
    open_ = t < 2.9
    bump = -1 if t < 0.15 or t > 3.8 else 0
    if open_:
        stage.put(still(LID, P), x, y - 9 + bump, light=1, order=1)
    stage.put(still(CHEST if open_ else LID.replace("k", "V"), P), x, y if open_ else y - 9, light=1, order=2)
    if not open_:
        stage.put(still(CHEST, P), x, y, light=1, order=2)
    EFFECTS["coins"].show(stage, x, y - 11, t, order=3)
