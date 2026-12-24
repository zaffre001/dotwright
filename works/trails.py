"""지나간 자리를 그리는 여덟 가지. 검궤적, 회전 베기, 잔상, 마법탄, 별똥별, 바람, 회오리, 할퀴기.

    python -m dotwright draw trails.py

TRAILS는 게임에도 그대로 쓴다. TRAILS["cut"].frames(12)가 그림들과 가운데 자리를 준다.
"""
import numpy as np

from beasts import beast
from dotwright import *
from dotwright.particles import Burst, Effect, Flip, Trail, arc, curve, echo, gust
from moves import GRIP_LOW, GRIP_OVER, GRIP_UP, MOVES, SWORD, SWORD_LEVEL, SWORD_LOW, pose
from particles import C, DUMMY, GLINT, HAT, MOTE, ORB, P, SPARK, STAR

LOOP = Loop(seconds=4, fps=12)
CW, CH, GAP, SOIL = 92, 74, 2, 15
W, H = GAP + 4 * (CW + GAP), GAP + 2 * (CH + GAP)
INK = {**C, "v": "#e8f4f0", "V": "#b4d0cc", "q": "#f8d0dc", "Q": "#e898b0", "t": "#f4e8d0", "T": "#c8b498", "i": "#7ca868", "I": "#54804c", "u": "#fbe8e4", "U": "#f09c94"}
CELLS = (("combo", "#486478", "#7c9c74", "#688862"), ("spin", "#50687c", "#84a478", "#6c8c64"), ("dash", "#3c4468", "#686c8c", "#585c7c"), ("orb", "#383054", "#5c4c74", "#4c4064"),
         ("star", "#2c3054", "#44546c", "#38465c"), ("wind", "#8cb4bc", "#90ac7c", "#7c986c"), ("whirl", "#8c8a7c", "#a48c70", "#907860"), ("claw", "#5c5870", "#7c8468", "#6c7458"))

PETAL = ("qq.\nqqQ\n.QQ", "qqq\n.QQ", ".qq\nqqQ\nQQ.", "qQ\nqQ")
BLADE = ("ii.\n.ii\n..I", ".i.\nii.\nI..", "iiI", "ii\nI.")
SAND = (".tt.\ntttt\n.TT.", "tt\nTT", "tt")

# 몸의 가운데가 (0, 0)이다. 칼끝이 지나가는 길과 칼자루 쪽 길을 함께 준다
FLOWER_LOOP = ((-16, 0), (-2, -20), (16, -24), (24, -12), (12, -4), (4, -16), (20, -30), (36, -20), (44, 4))
FALL = ((-52, -44), (-26, -26), (0, 0))
TURN = 2 / 3  # 회오리가 한 바퀴 도는 시간. 4초에 여섯 바퀴
RINGS = tuple((6 + 3.6 * k, -3 - 8 * k, k * 0.13) for k in range(6))  # 회오리의 마디. 반지름, 높이, 어긋남
TRAILS = {
    "cut": Effect((Trail(arc(27, 130, -56), arc(8, 130, -56), "wbB", time=0.12, keep=0.3, fade=0.75, taper=(0.55, 0.25), rough=0.9),), INK),
    "rise": Effect((Trail(arc(28, -64, 128, 0.94), arc(9, -64, 128, 0.94), "wbB", time=0.12, keep=0.3, fade=0.75, taper=(0.55, 0.25), rough=0.9, seed=2),), INK),
    "thrust": Effect((Trail(((-4, 0), (38, 0)), None, "wbB", width=9, time=0.09, keep=0.32, fade=0.8, taper=(0.7, 0.5), rough=0.6),
                      Trail(((2, -7), (30, -7)), None, "wB", width=1, time=0.1, keep=0.2), Trail(((6, 7), (34, 7)), None, "wB", width=1, time=0.1, keep=0.2, start=0.03)), INK),
    **{f"spin {half}": Effect((Trail(arc(34, 200, -330, 0.34), arc(17, 200, -330, 0.34), "wbB", time=0.42, keep=0.24, rush=1.25, fade=0.75, taper=(0.2, 0.2), rough=0.9, half=half),), INK) for half in ("back", "front")},
    "grass": Effect((Burst(BLADE * 3, count=12, speed=(30, 74), life=(0.5, 0.9), drag=1.6, pull=170, way=(50, 130), along=arc(27, 200, -330, 0.3), over=0.42, mixed=True, floor=12, bounce=0, seed=3),), INK),
    "puff": Effect((Burst(SAND, count=9, speed=(16, 60), life=(0.35, 0.6), drag=5, way=(100, 178), area=(4, 0), pull=-10, seed=1),), INK),
    "orb": Effect((Trail(FLOWER_LOOP, None, "wmM", width=7, time=0.95, keep=0.34, rush=1, fade=0.7),
                   Burst(MOTE[2:], count=13, speed=(4, 14), life=(0.35, 0.7), drag=1, pull=24, along=FLOWER_LOOP, over=0.95, seed=4)), INK),
    "burst": Effect((Flip((STAR.replace("w", "m"), GLINT.replace("y", "m"), SPARK.replace("y", "m")), 0.08), Burst(MOTE[1:], count=11, speed=(30, 90), life=(0.25, 0.6), drag=4, seed=5)), INK),
    "star": Effect((Trail(FALL, None, "wyYo", width=8, time=0.55, keep=0.5, rush=1, fade=0.8),
                    Burst(("yy\nyy", "yy\nY.", "oo"), count=12, speed=(3, 12), life=(0.4, 0.8), drag=1, pull=20, along=FALL, over=0.55, seed=6)), INK),
    "far star": Effect((Trail(((0, 0), (22, 12)), None, "wyB", width=2, time=0.35, keep=0.25, rush=1, fade=0.4),), INK),
    "wind": Effect((*(Trail(gust(-long, curl, sway, at=(x, y), down=down), None, "vV", width=2, time=time, keep=0.5, rush=1, fade=0, start=start, nose=0.08)
                      for long, curl, sway, x, y, down, time, start in ((54, 7, 3, 42, -37, False, 0.95, 0.0), (22, 5, 2, -14, -28, False, 0.6, 0.5), (60, 6, 3, 43, -50, True, 1.0, 1.0), (12, 4, 1, 44, -12, False, 0.5, 1.45))),
                    *(Burst(PETAL * 3, count=3, speed=(0, 5), life=(1.5, 1.8), drag=0, ride=((40, y), (18, y + 6), (-6, y - 5), (-24, y + 5), (-39, y + 1)), area=(2, 4), seed=s)
                      for y, s in ((-44, 1), (-36, 2), (-8, 3)))), INK, steady=2.0),
    **{f"whirl {half}": Effect(tuple(Trail(arc(r, 90 + 40 * k, -270 + 40 * k, 0.3, at=(0, y)), None, "vtT", width=3, time=TURN, keep=TURN * 0.62, rush=1, fade=0.35, start=late, half=half)
                                     for k, (r, y, late) in enumerate(RINGS)), INK, steady=TURN) for half in ("back", "front")},
    "sand": Effect((Burst(SAND, count=12, speed=(16, 40), life=(0.4, 0.8), drag=2.5, way=(0, 180), area=(7, 1), pull=-12, seed=7),), INK, steady=1.0),
    "claw": Effect(tuple(Trail(((10 + d, -17 + d * 0.3), (6 + d, -4 + d * 0.3), (-7 + d, 12 + d * 0.3)), None, "wuUr", width=5, time=0.12, keep=0.36, fade=0.7, taper=(0.5, 0.5), start=0.03 * k) for k, d in enumerate((-9, 0, 9))), INK),
}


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
        for a, w, d in ((5, 34, 7), (48, 38, 9), (20, 30, 12)):
            put(rect(x + a, y + CH - SOIL + d, w, 3), low)
        if name == "star":
            for a, b in ((12, 34), (30, 12), (52, 24), (70, 8), (82, 30), (64, 40), (8, 14)):
                put(rect(x + a, y + b, 2, 2), "#8c94b8")
    return scene


LOW = dict(eyes="focus", body=(3, 1), lean=(2, 0), legs="lunge", sword=SWORD_LOW, sword_at=(3, 10), hand=(GRIP_LOW, (17, 17)))
READY = MOVES["slash"][1][0]
DOWN = [pose(tail=t, **LOW) for t in ("fly", "fly2")]
UP = [pose(eyes="focus", body=(2, 0), lean=(1, 0), legs="lunge", tail=t, sword_at=(0, -9), hand=(GRIP_UP, (18, 9)), arm="back", over=True) for t in ("fly", "wave")]
STAB = [pose(eyes="focus", body=(4, 1), lean=(2, 0), legs="lunge", tail=t, sword=SWORD_LEVEL, sword_at=(5, 8), hand=(GRIP_LOW, (19, 17))) for t in ("fly", "fly2")]
RUN = pose(eyes="focus", body=(3, 1), lean=(3, 0), legs="lunge", tail="fly", sword=SWORD_LEVEL, sword_at=(1, 8), hand=(GRIP_LOW, (17, 17)))
BREEZE = [pose(eyes="smile" if k > 3 else "normal", tail="fly" if k % 2 else "fly2") for k in range(6)]
STARLET = "...yy...\n...yy...\nyyywwyyy\n.yywwyy.\n..yyyy..\n.YYyyYY.\n.YY..YY."
POST = """
..WWWWWWWWWW..
.WWWWWWWWWWWW.
.WWVVVVVVVVWW.
.VWWWWWWWWWWV.
.VVVVVVVVVVVV.
""" + ".WWWWWWWWVVV.\n.WWWWWWWWVVV.\n.WWVWWWWWVVV.\n.WWVWWWWWVVV.\n.WWWWWWWWVVV.\n" * 5
SCARS = "...kk..kk..kk\n..kk..kk..kk.\n..kk..kk..kk.\n.kk..kk..kk..\n.kk..kk..kk..\nkk..kk..kk..."


def act(stage):
    now = stage.clock.cycle() * LOOP.seconds
    spot = {name: (corner(k)[0] + CW // 2, corner(k)[1] + CH - SOIL + 5) for k, (name, *_) in enumerate(CELLS)}
    again = lambda first, every: (now - first) % every
    hero = lambda art, x, y, **o: stage.put(art, x + (-4 if o.get("flip") else 4), y + 6, light=1, **o)
    calm = MOVES["idle"][1]

    x, y = spot["combo"]
    t = again(0.3, 2.0)
    hits = (0.12, 0.5, 0.92)
    art = READY if t < 0.1 else DOWN[t > 0.24] if t < 0.44 else UP[t > 0.6] if t < 0.8 else READY if t < 0.88 else STAB[t > 1.02] if t < 1.35 else READY if t > 1.9 else calm[0]
    hero(art, x - 20, y, order=2)
    late = min((t - h for h in hits if t >= h), default=9)
    stage.put(still(DUMMY, P), x + 28 + (3 if late < 0.09 else -2 if late < 0.18 else 1 if late < 0.27 else 0), y, light=1, order=1)
    for name, h, dx, dy in (("cut", hits[0], -10, -15), ("rise", hits[1], -11, -16), ("thrust", hits[2], 4, -11)):
        TRAILS[name].show(stage, x + dx, y + dy, t - h + 0.05, order=3)
        Effect((Flip((STAR, GLINT, SPARK), 0.08),), C).show(stage, x + 22, y + dy - (3 if name != "thrust" else 0), t - h - 0.05, order=4)

    x, y = spot["spin"]
    t = again(0.5, 2.0)
    turning = 0.15 <= t < 0.6
    hero(READY if t < 0.15 else DOWN[0] if turning else DOWN[1] if t < 0.9 else calm[0], x, y, order=2, flip=turning and int((t - 0.15) * 12) % 2 == 1)
    TRAILS["spin back"].show(stage, x, y - 9, t - 0.12, order=1)
    TRAILS["spin front"].show(stage, x, y - 9, t - 0.12, order=3)
    TRAILS["grass"].show(stage, x, y - 6, t - 0.15, order=1)  # 얼굴에 붙지 않게 몸 뒤로 날린다

    x, y = spot["dash"]
    t, back = again(0.4, 2.0) % 1.0, again(0.4, 2.0) >= 1.0
    side = -1 if back else 1
    place = lambda when: (x + side * (4 + round(-25 + 50 * min(max(when, 0) / 0.25, 1) ** 0.9)), y + 6)
    dashing = t < 0.42
    if dashing:
        echo(stage, RUN, place, t, ("#8cb4ec", "#6c8cc8", "#5874a8", "#4c6090"), gap=0.05, order=1, flip=back)
    stage.put(RUN if dashing else calm[int(t * 5) % 4 if t > 0.5 else 0], *place(t), flip=back and t < 0.8, light=1, order=2)
    puff = TRAILS["puff"].canvas(t, (34, 20, 34, 6))
    if t < 0.6:
        stage.put(puff, x - side * 22, y + 6, flip=back, light=1, order=3)
    for k, (h, long) in enumerate(((-24, 40), (-15, 50), (-6, 34))):
        lines = Effect((Trail(((-side * 24, 0), (side * (long - 24), 0)), None, "bB", width=1, time=0.2, keep=0.25, start=0.04 * k + 0.02),), C)
        lines.show(stage, x, y + h, t, order=1)

    x, y = spot["orb"]
    t = again(0.3, 2.0)
    cat = beast("cat")
    lift = -1 if t < 0.12 else 0
    stage.put(cat, x - 28, y, light=1, order=2)
    stage.put(still(HAT, P), x - 22, y - len(cat) + 5 + lift, light=1, order=3)
    stage.put(still(DUMMY, P), x + 32 + (3 if 1.0 < t < 1.09 else -2 if 1.09 <= t < 1.18 else 0), y, light=1, order=1)
    TRAILS["orb"].show(stage, x - 14, y - 16, t, order=4)
    if t < 0.95:
        ox, oy = curve(FLOWER_LOOP)(t / 0.95)
        stage.put(still(ORB, C, edge=False), x - 14 + round(ox), y - 16 + round(oy) + 4, light=1, order=5)
    TRAILS["burst"].show(stage, x + 30, y - 12, t - 0.95, order=6)

    x, y = spot["star"]
    t = again(0.6, 4.0)
    capybara = beast("capybara")
    top = (x + 13, y - len(capybara) - 1)
    stage.put(capybara, x + 6, y + (1 if 0.55 < t < 0.7 else 0), light=1, order=1)
    TRAILS["star"].show(stage, *top, t, order=2)
    for first, a, b in ((1.6, -34, -52), (2.6, -6, -56)):
        TRAILS["far star"].show(stage, x + a, y + b, t - first, order=0)
    if t < 0.55:
        sx, sy = curve(FALL)(t / 0.55)
        stage.put(still(STARLET, C, edge=False), top[0] + round(sx), top[1] + round(sy) + 4, light=1, order=3)
    elif t < 3.3:
        hop = round(9 * max(0, 1 - ((t - 0.75) / 0.2) ** 2))
        stage.put(still(STARLET, C), top[0], top[1] + 3 - hop, light=1, order=3)
    Effect((Burst(("yy\nyy", "YY", "o"), count=9, speed=(24, 60), life=(0.2, 0.5), drag=3, way=(10, 170), seed=2),), C).show(stage, *top, t - 0.55, order=4)
    Effect((Flip((SPARK, GLINT, STAR, GLINT, SPARK), 0.08),), C).show(stage, top[0], top[1] - 1, t - 3.2, order=4)

    x, y = spot["wind"]
    hero(BREEZE[int(now * 6) % 2 + (4 if 1.6 < now < 2.8 else 0)], x - 2, y, order=2)
    TRAILS["wind"].show(stage, x, y, now, order=1)  # 얼굴을 덮지 않게 몸 뒤로 분다

    x, y = spot["whirl"]
    for half, order in (("back", 1), ("front", 5)):
        TRAILS[f"whirl {half}"].show(stage, x, y, now, order=order)
    TRAILS["sand"].show(stage, x, y - 1, now, order=6)
    a = 2 * np.pi * now / (4 / 3)
    front = np.sin(a) > 0
    stage.put(beast("sheep"), x + round(26 * np.cos(a)), y - 14 + round(7 * np.sin(a)) + round(2 * np.sin(2 * np.pi * now / 2)), flip=np.sin(a) > 0, light=1, order=6 if front else 0)

    x, y = spot["claw"]
    t = again(0.5, 2.0)
    stage.put(still(POST, P), x + 22 + (2 if 0.1 < t < 0.19 else -1 if 0.19 <= t < 0.28 else 0), y, light=1, order=1)
    if 0.14 < t < 1.8:
        stage.put(still(SCARS, P, edge=False), x + 21, y - 8, light=1, order=2)
    stage.put(beast("bear"), x - 14 + (-3 if t > 1.88 else 10 if t < 0.24 else 5 if t < 0.36 else 0), y, light=1, order=3)
    TRAILS["claw"].show(stage, x + 21, y - 10, t - 0.02, order=4)
