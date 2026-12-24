"""사공과 배. 자세 셋: 서서 기다린다, 존다, 차를 마신다."""
from dotwright.brief import Brief
from dotwright.stamp import OUTLINE, blank, outline, paint

BRIEF = Brief(
    sentence="사공이 배에서 손님을 기다린다.",
    keep=("넓은 삿갓", "주홍 조끼", "긴 배와 삿대"),
    drop={"노걸이": "이 크기에서는 얼룩이 된다", "발": "뱃전에 가려진다"},
    push="삿갓을 어깨보다 넓게",
    size=(58, 58), colors=16,
)
FACE = ("#f0a088", "#fffaf0")
APART = 0
C = {"h": "#ecc878", "H": "#c89850", "s": "#f0c098", "k": "#54404c", "e": OUTLINE, "p": "#f0a088", "c": "#fffaf0", "r": "#e8543c", "n": "#5878a0",
     "b": "#6c4438", "t": "#70688c", "w": "#a86c44", "W": "#d09460", "d": "#7c4c3c", "l": "#b88858", "g": "#e8f4e8"}
HULL = """
WW................................................WW
wWW..............................................WWw
wwWWW..........................................WWWww
.wwwWWWWWW................................WWWWWWwww.
..wwwwwwWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWwwwwwww..
...wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww...
....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww....
.....dddddddddddddddddddddddddddddddddddddddddd.....
.......dddddddddddddddddddddddddddddddddddddd.......
"""
HEAD = """
.........hh.........
.......hhhhhh.......
.....hhhhhhhhhh.....
...hhhhhhhhhhhhhhh..
.hhhhhhhhhhhhhhhhhhh
HHHHHHHHHHHHHHHHHHHH
...sssssssssskkk....
...ssssssssssskk....
...sesssesssssk.....
...sesssessssss.....
...psssssppssss.....
....ssssssssss......
"""
ASLEEP = """
.........hh.........
.......hhhhhh.......
.....hhhhhhhhhh.....
...hhhhhhhhhhhhhhh..
.hhhhhhhhhhhhhhhhhhh
HHHHHHHHHHHHHHHHHHHH
.HHHssssssssskkHH...
...ssssssssssskk....
...eesseessssss.....
...psssssppssss.....
....ssssssssss......
"""
STAND = """
...cccccccccc...
..nrrrrrrrrrrn..
.nnrrrrrrrrrrnnnnss
.nnrrrrrrrrrrnnnnss
.nnrrrrrrrrrrnnn...
.nnrrrrrrrrrr......
.nnrrrrrrrrrr......
.ssrrrrrrrrrr......
.ssbbbbbbbbbb......
...tttttttttt...
...tttttttttt...
...ttttt.tttt...
...ttttt.tttt...
...ttttt.tttt...
...ttttt.tttt...
"""
SIT = """
...cccccccccc...
..nrrrrrrrrrrn..
.nnrrrrrrrrrrnn.
.nnrrrrrrrrrrnn.
.nnrrrrrrrrrrnn.
..nnnrrrrrrnnn..
..tnnssttssnnt..
.ttttttttttttttt
.ttttttttttttttt
.ttttttttttttttt
.ttttttttttttttt
"""
TEA = """
...cccccccccc...
..nrrrrrrrrrrnn.
.nnrrrrrrrrrrnnn
nnnrrrrrrrrrrnnn
sgggrrrrrrrrrnnn
sgggnnrrrrrrnnn.
.ttttttttttssst.
.ttttttttttttttt
.ttttttttttttttt
.ttttttttttttttt
.ttttttttttttttt
"""


def boatman(state="stand", nod=0):
    canvas = blank(58, 56)
    for y in range(1, 47):  # 삿대는 배에 세워 두고, 서 있을 때는 쥔다
        for x in ((38, 39) if state == "stand" else (43, 44)):
            canvas[y][x] = C["l"]
    if state == "stand":
        paint(canvas, STAND, 21, 31, C)
        paint(canvas, HEAD, 17, 21 + nod, C)
    elif state == "doze":
        paint(canvas, SIT, 21, 35, C)
        paint(canvas, ASLEEP, 18, 26 + nod, C)
    elif state == "sit":
        paint(canvas, SIT, 21, 35, C)
        paint(canvas, HEAD, 18, 24 + nod, C)
    else:
        paint(canvas, TEA, 21, 35, C)
        paint(canvas, HEAD, 18, 25 + nod, C)
    paint(canvas, HULL, 3, 41, C)
    outline(canvas, holes=False)
    return canvas


def draw():
    return [boatman("stand"), boatman("sit"), boatman("doze"), boatman("tea")]
