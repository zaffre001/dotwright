"""영업이 끝난 백화점의 그림. 새까만 한 색과 벽지 두 색뿐이고, 단추에만 색이 있다."""
import numpy as np

from dotwright.stamp import blank, paint, rows

INK, PAPER = "#15121c", "#f6f2ea"
# "#"은 먹, "o"는 먹 속의 흰 선. 검은 굴 안에서는 둘이 뒤바뀐다
PIN = """
....##....
....##....
....##....
....##....
....##....
....##....
..######..
.########.
##oooooo##
##########
"""
PENCILS = """
...##......##......##...
...##......##......##...
..####....####....####..
..####....####....####..
..oooo....oooo....oooo..
.oooooo..oooooo..oooooo.
.######..######..######.
.##o###..##o###..##o###.
.##o###..##o###..##o###.
.##o###..##o###..##o###.
.##o###..##o###..##o###.
.##o###..##o###..##o###.
########################
"""
ERASER = """
...##############..
..####oo###oo#####.
.#####oo###oo######
######oo###oo######
######oo###oo######
######oo###oo######
######oo###oo######
######oo###oo######
######oo###oo######
######oo###oo######
.#####oo###oo######
...##############..
"""
LEGS = ("""
.....##...##......
....##.....##.....
...##.......##....
..##........###...
..###.............
""", """
......##.##.......
......##.##.......
.......###........
......##.##.......
......#####.......
""", """
.....##...##......
.....##....##.....
....##.....##.....
...###......##....
............###...
""", """
......##.##.......
.......####.......
.......##.##......
......##...##.....
......###..###....
""")
YARN = ("""
....#####....
..##o####o#..
.#o##oo##o##.
.##o###oo#o#.
#o##o####oo##
##oo#oo###o##
#o##o##oo##o#
##o##o###o###
#o#oo##o##o##
.#o##oo#o##o.
.##oo##o#oo#.
..###oo###...
....#####....
""", """
....#####....
..#o##o###...
.##oo##oo##..
.o##oo##oo##.
##o##oo##oo##
#oo##oo###o##
##oo##oo#o###
#o#oo##oo##o#
##o#oo##oo###
.##o##oo##o#.
.#oo##o##o##.
..##oo#oo##..
....#####....
""")
TAPE = """
.......########.......
.....############.....
...######....######...
..####..........####..
..###............###..
.###..............###.
.###..............###.
###................###
###................###
###................###
###................###
###................###
###................###
###................###
###................###
.###..............###.
.###..............###.
..###............###..
..####..........####..
...######....######...
.....############.....
.......########.......
"""
ARROW = """
......##......
.....####.....
....######....
...########...
..####..####..
......##......
......##......
......##......
......##......
"""
BUTTON = """
..eeeee..
.ewwccce.
ewcccccDe
ewcecceDe
ecccccDDe
eccecceDe
ecccccDDe
.ecccDDe.
..eeeee..
"""
DROPS = (("#e84a50", "#a82c48", "#ffb0a8"), ("#3f6fd0", "#2c4a9c", "#a8ccff"), ("#28b094", "#187868", "#a0f0d8"), ("#ffb43c", "#d07828", "#fff0b0"))
PAPERS = (("#a8e0f4", "#8cd0ec", "#e0f8ff"), ("#f8c0c8", "#f0a4b4", "#ffe4e4"), ("#f8dc84", "#ecc460", "#fff2c0"))


def inked(art, ink=INK, line=PAPER):
    lines = rows(art)
    canvas = blank(max(map(len, lines)), len(lines))
    paint(canvas, art, 0, 0, {"#": ink, "o": line})
    return canvas


def both(arts):
    """먹으로 찍은 것과 하얗게 뒤집은 것."""
    return [inked(a) for a in arts], [inked(a, PAPER, INK) for a in arts]


def eraser():
    return ["\n".join(rows(ERASER) + rows(leg)) for leg in LEGS]


def buttons():
    out = []
    for body, deep, shine in DROPS:
        canvas = blank(9, 9)
        paint(canvas, BUTTON, 0, 0, {"e": INK, "c": body, "D": deep, "w": shine})
        out.append(canvas)
    return out


# 벽지. 화면에 붙박이고, 판마다 무늬가 다르다 -----------------------------------
BRUSH = """
...........www
..........wwww
.........dwww.
........ddd...
.......ddd....
......ddd.....
.....ddd......
....ddd.......
...ddd........
..ddd.........
.ddd..........
.dd...........
"""
SPLAT = """
...ddd......
.dddddd.dd..
.ddwwddddd..
ddwwddddddd.
dddddddddddd
.ddddddddddd
.dddddddddd.
...dddddd...
.dd..ddd..d.
.dd.........
"""
CATFACE = """
.dd........dd.
.ddd......ddd.
.dddddddddddd.
dddddddddddddd
dddwddddddwddd
dddwddddddwddd
dddddddddddddd
ddddddwwdddddd
.dddddddddddd.
...dddddddd...
"""
PAW = """
...dd..dd...
..ddd..ddd..
.dddd..dddd.
.ddd....ddd.
dd..dddd..dd
dd.dddddd.dd
..dddddddd..
..dddddddd..
...dd..dd...
"""
RULER = """
wwwwwwwwwwwwwwwwwwww
wdwwdwwdwwdwwdwwdwwd
wdwwdwwdwwdwwdwwdwwd
wdwwwwwdwwwwwdwwwwwd
wwwwwwwwwwwwwwwwwwww
wwwwwwwwwwwwwwwwwwww
"""
CLIP = """
..dddddddddd..
.dd........dd.
dd..dddddd..dd
dd.dd....dd..d
dd.dd.....d..d
dd.dd....dd..d
dd..ddddddd.dd
.dd........dd.
..dddddddd....
"""
MOTIFS = ((BRUSH, SPLAT), (CATFACE, PAW), (CLIP, RULER))


def wallpaper(k, w=180, h=240):
    """무늬 둘을 어긋난 줄로 놓는다. 이음매는 화면 끝에서 맞는다."""
    face, dark, light = PAPERS[k]
    canvas = [[face] * w for _ in range(h)]
    for j in range(6):
        for i in range(5):
            art = rows(MOTIFS[k][(i + j) % 2])
            x0, y0 = i * 45 + (22 if j % 2 else 0) + 8, j * 40 + 12
            for y, line in enumerate(art):
                for x, c in enumerate(line):
                    if c != ".":
                        canvas[(y0 + y) % h][(x0 + x) % w] = dark if c == "d" else light
    return canvas


# 매장과 집 --------------------------------------------------------------
STAND = """
.##################.
####################
####################
.##################.
...##############...
"""
LAMP = """
......########......
.....##########.....
.....##########.....
....############....
....############....
...##############...
...##############...
..################..
..################..
""" + ".........##.........\n" * 44 + """....############....
...##############...
"""


# 고양이 ----------------------------------------------------------------
def giant(ink=INK, light=PAPER, look=0, eyes="open"):
    """화면 맞은편에서 내려다보는 아주 큰 고양이의 얼굴. 까만 덩어리에 눈 둘과 코뿐이다."""
    w, h = 118, 78
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    x = np.abs(xs - w / 2)
    head = ((x / 57) ** 2.5 + (np.abs(ys - 46) / 33) ** 2.3) <= 1
    ear = (ys > 2 + np.abs(x - 40) * (1.25 - 0.45 * (x < 40))) & (ys < 44) & (x > 16) & (x < 57)
    on = head | ear
    canvas = [[ink if on[j, i] else None for i in range(w)] for j in range(h)]
    for sign in (-1, 1):
        cx, cy = w / 2 + sign * 25, 42
        if eyes == "open":
            eye = ((xs - cx) / 12) ** 2 + ((ys - cy) / 8.5) ** 2 <= 1
            slit = (np.abs(xs - cx - look) / 2.6) ** 2 + ((ys - cy) / 7) ** 2 <= 1
            for j, i in zip(*np.nonzero(eye & ~slit)):
                canvas[j][i] = light
        else:
            arc = (np.abs(((xs - cx) / 11) ** 2 + ((ys - (cy + (5 if eyes == "bliss" else -5))) / 8) ** 2 - 1) < 0.3) & ((ys < cy + 3) if eyes == "bliss" else (ys > cy - 2))
            for j, i in zip(*np.nonzero(arc)):
                canvas[j][i] = light
    paint(canvas, "ooooooo\n.ooooo.\n..ooo..\n...o...", w // 2 - 3, 53, {"o": light})
    for sign in (-1, 1):
        for k, (dy, lift) in enumerate(((56, -2), (61, 2))):
            for i in range(17):
                px, py = int(w / 2 + sign * (31 + i)), dy + round(lift * i / 16)
                if canvas[py][px]:
                    canvas[py][px] = light
    return canvas
