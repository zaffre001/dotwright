"""효과와 감정 기호. 그림마다 두세 장이면 된다. 움직임은 그림 수가 아니라 크기와 자리가 바뀌는 것으로 보인다.

    python effects.py [저장할 폴더]
"""
import sys
from pathlib import Path

from dotwright.stamp import OUTLINE, outline, paint, save, side_by_side

COLORS = {
    "e": OUTLINE, "w": "#ffffff", "C": "#dcebf4", "c": "#8fa6bc",       # 테두리, 흰빛, 칼빛
    "y": "#ffe08a", "Y": "#ffb43c", "o": "#e8742c",                     # 불꽃, 금
    "d": "#cbb89c", "D": "#a08a74",                                     # 먼지
    "R": "#e84a50", "p": "#ffb0a8", "B": "#7fc8ec", "b": "#4a88c8",     # 하트, 물
    "G": "#7ed070", "g": "#3f9450",
}


def swoosh(rows):
    """(왼쪽 끝, 오른쪽 끝) 목록을 칼바람으로 바꾼다. 바깥 두 도트가 가장 밝고 안쪽 끝은 흐리다. 가장자리가 들쭉날쭉해야 원이 아니라 휘두른 자국으로 보인다."""
    line = lambda a, b: "." * a + "".join("w" if b - x < 2 else "c" if x - a < (b - a) // 4 else "C" for x in range(a, b + 1))
    return "\n".join(line(*row) if row else "." for row in rows)


# 테두리가 없는 것. 빛나거나 금세 사라지는 것에는 두르지 않는다.
BARE = {
    "slash": [
        swoosh([(0, 5), (3, 10), (8, 14), (11, 17), (14, 19), (16, 21), (17, 22), (19, 23), (20, 24), (18, 25), (21, 26), (21, 26), (20, 27), (19, 27), (21, 28),
                (20, 28), (16, 28), (19, 28), (18, 28), (17, 27), (14, 27), (16, 26), (14, 26), (11, 25), (13, 24), (11, 22), (12, 20), (13, 16)]),
        swoosh([None] * 9 + [(23, 24), (24, 25), (24, 26), (25, 26), (25, 27), (26, 27), (26, 28),
                (26, 28), (26, 28), (25, 28), (25, 27), (23, 27), (22, 26), (21, 26), (19, 25), (18, 23), (17, 21), (18, 19)])],
    "hit": ["""
....w....
....w....
....y....
...yyy...
wwyywyyww
...yyy...
....y....
....w....
....w....
""", """
w.......w
.y.....y.
.yo...oy.
.........
.........
.........
.yo...oy.
.y.....y.
w.......w
"""],
    "dust": ["""
.........
.........
...ddd...
..ddddD..
.dddddDD.
""", """
...dd....
..dddd.d.
.ddddddDD
dddddDDDD
.DDD..DD.
""", """
..dd..d..
.dd..ddd.
.......D.
dd....DD.
DD.......
"""],
    "splash": ["""
.........
...w.w...
..BwBwB..
""", """
....w....
...B.B...
w.B...B.w
.BBwwwBB.
"""],
}
# 테두리를 두르는 것. 한참 떠 있어서 배경과 헷갈리면 안 된다.
LINED = {
    "alert": ["""
RR
RR
RR
RR
..
RR
RR
"""],
    "ask": ["""
.BBB.
BB.BB
...BB
..BB.
..BB.
.....
..BB.
"""],
    "heart": ["""
.RR.RR.
RppRRRR
RpRRRRR
.RRRRR.
..RRR..
...R...
""", """
RR.RR
RpRRR
RRRRR
.RRR.
..R..
"""],
    "sweat": ["""
..B.
.BB.
BwBB
BBBb
.bb.
"""],
    "note": ["""
..GGGG
..GGGG
..G..G
..G..G
.GG.GG
.GG.GG
"""],
    "sleep": ["""
CCCCC
...C.
..C..
.C...
CCCCC
""", """
CCC
..C
.C.
CCC
"""],
    "coin": ["""
.YYYY.
YyywYY
YywyYY
YywyYo
YyyyYo
.Yooo.
""", """
.YYY
YywY
YywY
YywY
YyyY
.Yo.
""", """
YY
wY
wY
wY
wY
Yo
"""],
    "gem": ["""
..wCB..
.wCBBB.
wCBBBbb
.BBBbb.
..Bbb..
...b...
"""],
}


def draw(name, k=0):
    """효과 name의 k번째 그림. 테두리를 두를 것에는 두른다."""
    lined = name in LINED
    art = (LINED if lined else BARE)[name][k].strip("\n").split("\n")
    canvas = [[None] * (max(map(len, art)) + 2 * lined) for _ in range(len(art) + 2 * lined)]
    paint(canvas, "\n".join(art), int(lined), int(lined), COLORS)
    if lined:
        outline(canvas)
    return canvas


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
    save(out / "effects@8x.png", side_by_side([draw(n, k) for kind in (BARE, LINED) for n, arts in kind.items() for k in range(len(arts))], gap=4), 8)
