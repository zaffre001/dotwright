"""캐릭터 시트의 첫 화면. 베껴서 BRIEF부터 고친다. 앞모습을 다 그려 확인한 뒤에 옆과 뒤를 찍는다.

    python -m dotwright cast cast.py --out out
"""
from dotwright.brief import Brief
from dotwright.sheets import MOVES, Cast, Part
from dotwright.stamp import OUTLINE

BRIEF = Brief(
    sentence="제 몸보다 큰 모자를 쓴 집배원이 편지를 메고 간다.",
    keep=("눈썹까지 내려온 큰 모자", "어깨에 비껴 멘 가방"),
    drop={"단추와 견장": "이 크기에서는 얼룩이 된다", "입": "점눈만으로 읽힌다"},
    push="모자가 머리보다 넓다",
    size=(28, 33), colors=17,
)
COLORS = {"H": "#4a78b8", "i": "#78a8dc", "h": "#36588c", "B": "#2c3c64", "R": "#a85c3c", "r": "#803f30", "s": "#ffdcc0", "b": "#f8a898",
          "C": "#e8b04c", "c": "#c08434", "L": "#8c5038", "l": "#683428", "w": "#fff4dc", "P": "#5c5470", "K": "#4c342c", "e": OUTLINE}
HEAD = """
......HHHHH.....
...HHHHHHHHHH...
..HHiiHHHHHHHH..
..HiiHHHHHHHHHH.
.HHHHHHHHHHHHHH.
.hhHHHHHHHHHHhh.
..hhhhhhhhhhhh..
.BBBBBBBBBBBBBB.
.RRssRssssssRRR.
.RRssssssssssRR.
.RRssssssssssRR.
.RRssssssssssR..
..Rbssssssssbs..
...ssssssssss...
....ssssssss....
"""
EYES = """
e....e
e....e
"""
SHUT = """
......
ee..ee
"""
BODY = """
..CCCCCCCC..
.CLLCCCCCCC.
.CCLLCCCCCC.
.CCCLLCCCCC.
.CCCCLLCCCC.
CCCCCCLLCCCC
CCCCCCCLLCCC
CCCCCCCCCCCC
.cccccccccc.
"""
ARM = """
.CC
CCC
CCC
CC.
ss.
ss.
"""
HAIL = """
ss.
ss.
CC.
CCC
.CCC
..CC
"""
SIDE_HAIL = """
....ss
....ss
...CC.
..CCC.
CCCC..
CCC...
"""
BAG = """
LLLLLL
LLwwLL
llllll
LLLLLL
.LLLL.
"""
LEG = """
PPP
PPP
KKK
KKK
"""
SIDE_HEAD = """
.....HHHHHH.....
...HHHHHHHHHH...
..HHHHHHiiHHHH..
.HHHHHHHHiiHHH..
.HHHHHHHHHHHHH..
.hhHHHHHHHHHhh..
..hhhhhhhhhhhh..
..hhhhBBBBBBBBBB
.RRRRRRRsssss...
.RRRRRRssssssss.
.RRRRsRssssssss.
.RRRRssssssssss.
..RRRRssssssbs..
...RRRssssssss..
.....sssssss....
"""
SIDE_BODY = """
..CCCCCC..
.CCCCLLCC.
.CCCLLCCC.
.CCCLLCCC.
.CCLLCCCC.
CCCLCCCCCC
CCCCCCCCCC
CCCCCCCCCC
.cccccccc.
"""
SIDE_ARM = """
CCC
CCC
CCC
CCC
.ss
.ss
"""
SIDE_LEG = """
PPP.
PPP.
KKKK
KKKK
"""
BACK_HEAD = """
......HHHHH.....
...HHHHHHHHHH...
..HHHHHHHHiiHH..
.HHHHHHHHHHiiH..
.HHHHHHHHHHHHHH.
.hhHHHHHHHHHHhh.
..hhhhhhhhhhhh..
.RRRRRRRRRRRRRR.
.RRRRRRRRRRRRRR.
.RRRRRRRRRRRRRR.
.RRRRRRRRRrRRRR.
.RRRrRRRRRrRRR..
..RRrrRRRRrrRR..
...rrrRRrrrrr...
.....rrrr.......
"""
BACK_BODY = """
..CCCCCCCC..
.CCCCCCCLLC.
.CCCCCCLLCC.
.CCCCCLLCCC.
.CCCCLLCCCC.
CCCCLLCCCCCC
CCCLLCCCCCCC
CCCCCCCCCCCC
.cccccccccc.
"""
flip = lambda art: "\n".join(row[::-1] for row in art.strip("\n").split("\n"))


def hello(view):
    """한 팔을 들어 흔든다. (dx, dy, 그림 이름)으로 다른 팔을 부른다."""
    lean = {"head": (0, 0), "face": (0, 0, "blink")}
    return [{"near_arm": (0, -4, "hail")}, {"near_arm": (1, -5, "hail"), **lean}, {"near_arm": (0, -4, "hail"), **lean}, {"near_arm": (1, -5, "hail")}]


CAST = Cast(
    colors=COLORS, size=(28, 33), small="ebRrsi",
    views={
        "front": dict(head=Part(HEAD, 6, 2), face=Part(EYES, 11, 11, {"blink": SHUT}), body=Part(BODY, 8, 16), held=Part(BAG, 16, 22),
                      far_arm=Part(ARM, 7, 17), near_arm=Part(flip(ARM), 18, 17, {"hail": flip(HAIL)}), far_leg=Part(LEG, 10, 26), near_leg=Part(LEG, 15, 26)),
        "side": dict(head=Part(SIDE_HEAD, 6, 2), face=Part("e\ne", 16, 11, {"blink": ".\nee"}), body=Part(SIDE_BODY, 9, 16), held=Part(BAG, 8, 22),
                     near_arm=Part(SIDE_ARM, 13, 18, {"hail": SIDE_HAIL}), far_leg=Part(SIDE_LEG, 12, 26), near_leg=Part(SIDE_LEG, 11, 26)),
        "back": dict(head=Part(BACK_HEAD, 6, 2), body=Part(BACK_BODY, 8, 16), held=Part(BAG, 6, 22),
                     far_arm=Part(ARM, 7, 17), near_arm=Part(flip(ARM), 18, 17, {"hail": flip(HAIL)}), far_leg=Part(LEG, 10, 26), near_leg=Part(LEG, 15, 26)),
    },
    moves={**MOVES, "hello": (6, hello)},
)
