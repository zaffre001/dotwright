"""점눈 꼬마 그림체로 찍은 요리사와 할머니.

    python -m dotwright sheet little_people.py
"""
from dotwright.brief import Brief
from dotwright.stamp import OUTLINE, blank, outline, paint

STYLE = "little"
BRIEF = Brief(
    sentence="요리사는 방금 부친 달걀을 내밀고, 할머니는 숄을 두르고 지팡이를 짚고 섰다.",
    keep=("요리사의 부푼 흰 모자와 달걀이 담긴 팬", "할머니의 흰 쪽머리", "할머니의 숄과 지팡이"),
    drop={"안경": "점눈을 가린다", "주름살": "얼굴의 그늘이 된다", "앞치마 끈": "흰 옷 위에서 잡티가 된다"},
    push="모자가 얼굴보다 크다",
    size=(31, 29), colors=16,
)

CHEF = {
    "w": "#ece8e6", "W": "#ffffff", "g": "#bcc2da",  # 모자와 조리복
    "s": "#ffdcc0", "b": "#f8a898", "e": OUTLINE, "h": "#7c4838",
    "r": "#d8503c", "R": "#a42c40",  # 목수건
    "y": "#f8cc50",  # 단추와 노른자
    "p": "#4c5484", "P": "#363a60", "k": "#6c4434",
    "n": "#6c7890", "N": "#48506c",  # 팬
}
CHEF_BODY = """
...rrrrrrrrr.....
.wwwrrrRRrrrww...
wwwwwrrRRrrwwwww.
wwgwwrrwwwwwwwwss
wwgwyywwyywgggwss
wwgwwwwwwwwg.....
ssgwyywwyywg.....
ssgwwwwwwwwg.....
..gggggggggg.....
..ppppPPpppp.....
..pppp..pppp.....
..kkkk..kkkk.....
"""
CHEF_HEAD = """
...wwww..wwwww...
.wwwwwwwwwwwwwww.
.wWWWwwwwwwwwwwww
wwWWwwwwwwwwwwwww
wwwwwwwwwwwwwwwwg
.wwwwggwwwwggwwg.
..gggwwggggwwgg..
..wwwwwwwwwwwwg..
..wwwwwwwwwwwwg..
..hhssssssssshh..
..hsssssssssssh..
..hssesssssessh..
...ssesssssess...
...bbsssssssbb...
....sssssssss....
"""
PAN = """
...nnnnnnn..
..nNWWWNNNn.
kknWWyyWWNNn
..nNWyyWWWNn
...nNNWWNNn.
....nnnnnn..
"""

GRANNY = {
    "h": "#dcdce8", "H": "#ffffff", "d": "#a8a8c4",  # 흰머리
    "s": "#ffdcc0", "b": "#f8a898", "e": OUTLINE,
    "p": "#a868b0", "P": "#74407c", "v": "#c890cc",  # 숄
    "y": "#f8cc50",
    "t": "#3f9088", "T": "#2a6468",  # 치마
    "c": "#f4e6b0",  # 소매
    "w": "#a86840", "k": "#6c4434",  # 지팡이와 신
}
GRANNY_BODY = """
...pcccccp.......
.pppPcccPppp.....
ppppppcPppppp....
ppppppyyppppp....
pppppPyyPppppcc..
vppppPppPppppvcss
cvpppPttPpppvPcss
ccvvvPttPvvvPcc..
ssPPPtttPPPPt....
..tttTtttTttt....
.TTTTTTTTTTTT....
...kkk..kkk......
"""
GRANNY_HEAD = """
......hhhh......
.....hHHhhh.....
.....hhhhhd.....
....yydddyyy....
...hhhhhhhhhhh..
.hhhHHhhhhhhhhh.
.hhHHhhhhhhhhhhd
.hhhhhhsshhhhhhd
.hhhhssssssshhhd
.hhssssssssssshd
.hhssesssssesshd
.dhssesssssesshd
..dbbsssssssbbd.
....sssssssss...
"""
CANE = """
www
w.w
w..
w..
w..
w..
w..
w..
w..
w..
"""


def chef():
    canvas = blank(31, 29)
    paint(canvas, PAN, 18, 18, CHEF)
    paint(canvas, CHEF_BODY, 2, 16, CHEF)
    paint(canvas, CHEF_HEAD, 1, 1, CHEF)
    outline(canvas)
    return canvas


def granny():
    canvas = blank(22, 28)
    paint(canvas, CANE, 18, 17, GRANNY)  # 손보다 뒤
    paint(canvas, GRANNY_BODY, 2, 15, GRANNY)
    paint(canvas, GRANNY_HEAD, 1, 1, GRANNY)
    outline(canvas)
    return canvas


def draw():
    return [chef(), granny()]
