"""창과 가방, 대화를 한 화면에 모은 그림.

    python -m dotwright sheet window.py
"""
from beasts import BEASTS
from dotwright.letters import write
from dotwright.stamp import OUTLINE, blank, outline, paint, stamp
from dotwright.ui import bag, dialog, hearts, tag
from effects import draw as effect
from swordsman import COLORS as HERO, EYES, HEAD

ICONS = {
    "sword": ({"C": "#dcebf4", "c": "#8fa6bc", "g": "#f0b840", "k": "#8a5636"}, """
.........CC
........CCc
.......CCc.
......CCc..
.....CCc...
.g..CCc....
.ggCCc.....
..ggc......
.kkgg......
kk..gg.....
k..........
"""),
    "apple": ({"R": "#e84a50", "r": "#a82c40", "w": "#ffc8b8", "G": "#7ed070", "k": "#5a3426"}, """
.....k.....
.....kGG...
..RRRkRGR..
.RwRRRRRRR.
RwRRRRRRRRr
RwRRRRRRRRr
RRRRRRRRRRr
RRRRRRRRRrr
.RRRRRRRrr.
.RRRRRRRrr.
..RRr.Rrr..
"""),
    "potion": ({"w": "#ffffff", "C": "#dcebf4", "B": "#7fc8ec", "b": "#4a88c8", "k": "#8a5636"}, """
....kkk....
....kkk....
....CCC....
....C.C....
...CC.CC...
..CC...CC..
.CBBBBBBBC.
.CBwBBBBbC.
.CBBBBBbbC.
.CCBBBbbCC.
..CCCCCCC..
"""),
    "key": ({"y": "#ffe08a", "Y": "#ffb43c", "o": "#c07028"}, """
..yYY......
.yYYYY.....
yYY..Yo....
yY...Yo....
yYY..Yo....
.YYYYo.....
..YooYY....
.......YY..
........YY.
.......Yo.Y
........o..
"""),
    "letter": ({"w": "#fffaf0", "d": "#d9b98c", "R": "#e84a50"}, """
wwwwwwwwwww
dwwwwwwwwwd
wdwwwwwwwdw
wwdwwwwwdww
wwwdwRwdwww
wwwwRRRwwww
wwwwwRwwwww
wwwwwwwwwww
wwwwwwwwwww
"""),
}


def icon(name):
    colors, art = ICONS[name]
    canvas = blank(13, 13)
    paint(canvas, art, 1, 1, colors)
    outline(canvas)
    return canvas


def face(who, mood="normal"):
    """대화 창에 넣을 얼굴. 몸은 넣지 않는다. 화면의 캐릭터와 같은 도트다."""
    canvas = blank(18, 18)
    if who == "hero":
        paint(canvas, HEAD, 1, 1, HERO)
        paint(canvas, EYES[mood], 5, 11, HERO)
    else:
        colors, art = BEASTS[who]
        rows = [row.ljust(23, ".")[-15 if who != "boar" else 8:] for row in art.strip("\n").split("\n")]
        paint(canvas, "\n".join(row[:15] for row in rows[:14]), 1, 2, {**colors, "e": OUTLINE})
    outline(canvas)
    return canvas


def draw():
    canvas = [["#6f8f84"] * 256 for _ in range(144)]
    stamp(canvas, hearts(7, 5), 8, 8)
    stamp(canvas, tag("사과 줍기"), 8, 22)
    stamp(canvas, tag("시작하기", {"face": "#c93a44", "light": "#e87068", "dark": "#8e2436"}), 8, 48)
    stamp(canvas, effect("coin"), 64, 5)
    write(canvas, "128", 75, 3, "#fff4d8")
    stamp(canvas, bag([(icon("sword"), 1), (icon("apple"), 3), (icon("potion"), 2), (icon("key"), 1), (icon("letter"), 1), None, None, None], picked=1), 150, 6)
    stamp(canvas, dialog(240, face("boar"), "멧돼지", "꼬르륵…\n(배가 고픈 모양이다.)"), 8, 82)
    return [canvas]
