"""편지보다 모자가 큰 우체부. 네 방향, 서기와 걷기와 편지 내밀기.

    python -m dotwright cast postman.py --out out
"""
from dotwright.brief import Brief
from dotwright.sheets import Cast, Part, idle, walk
from dotwright.stamp import OUTLINE

BRIEF = Brief(
    sentence="제 가방이 더 무거운데도 부지런히 걷는다.",
    keep=("눌러쓴 남색 모자", "엉덩이까지 늘어진 빨간 가방"),
    drop={"단추와 주머니": "가방끈과 다툰다", "입": "눈만으로 읽힌다"},
    push="가방을 몸통만 하게",
    size=(32, 34), colors=16,
)
COLORS = {"B": "#3c5ca0", "b": "#2a3c70", "Y": "#f8cc50", "h": "#7c4838", "s": "#ffdcc0", "q": "#f8a898",
          "C": "#5478b8", "c": "#3c5ca0", "R": "#d8503c", "r": "#a42c40", "o": "#f88460", "t": "#7c3838",
          "L": "#3c4064", "l": "#2c2f50", "k": "#6c4434", "W": "#fffaec", "v": "#b8b0b8", "e": OUTLINE}
flip = lambda art: "\n".join(row[::-1] for row in art.strip("\n").split("\n"))

HEAD = """
....BBBBBB....
..BBBBBBBBBB..
.BBBBBYYBBBBB.
.BBBBBYYBBBBB.
.BBBBBBBBBBBB.
bbbbbbbbbbbbbb
hhhssssssssshh
hhsssssssssshh
.hssssssssssh.
.ssssssssssss.
.sqssssssssqs.
..ssssssssss..
...ssssssss...
"""
EYES = "e....e\ne....e"
SHUT = "......\nee..ee"
BODY = """
...cccccc...
..CCCCCCtC..
.CCCCCCtCCC.
.CCCCCtCCCC.
.CCCCtCCCCC.
.CCCtCCCCCC.
.CCCCCCCCCC.
"""
BAG = """
.RRRRRR.
RRooooRR
RRRRRRRR
rrrYYrrr
RRRRRRRR
.rrrrrr.
"""
ARM = "CC\nCC\nCC\ncc\nss"
GIVE = "CC..\nCCC.\n.CCs\n..ss"
LEG = "LLL\nLLL\nkkk"
SIDE_HEAD = """
....BBBBB....
..BBBBBBBBB..
.BBBBBBBBBYY.
.BBBBBBBBBYY.
.BBBBBBBBBBB.
.bbbbbbbbbbbbb
hhhhhhsssssss.
hhhhhssssssss.
.hhhsssssssss.
.hhssssssssss.
..hssssssssqs.
..sssssssssss.
...ssssssss...
"""
SIDE_BODY = """
..ccccc..
.CCCtCCC.
.CCtCCCC.
.CtCCCCC.
.CCCCCCC.
.CCCCCCC.
.CCCCCCC.
"""
SIDE_BAG = """
.RRRRRR.
RRooooRR
RRRRRRRR
rrrrYYrr
RRRRRRRR
.rrrrrr.
"""
SIDE_LEG = "LLL.\nLLL.\nkkkk"
FAR_LEG = "lll.\nlll.\nkkkk"
BACK_HEAD = """
....BBBBBB....
..BBBBBBBBBB..
.BBBBBBBBBBBB.
.BBBBBBBBBBBB.
.BBBBBBBBBBBB.
.bbbbbbbbbbbb.
.hhhhhhhhhhhh.
.hhhhhhhhhhhh.
.hhhhhhhhhhhh.
.shhhhhhhhhhs.
..hhhhhhhhhh..
...hhhhhhhh...
....ssssss....
"""
BACK_BODY = """
...cccccc...
..CtCCCCCC..
.CCCtCCCCCC.
.CCCCtCCCCC.
.CCCCCtCCCC.
.CCCCCCtCCC.
.CCCCCCCCCC.
"""
LETTER = "WWWWWWW\nWvWWWvW\nWWvRvWW\nWWWWWWW\nWWWWWWW"


def step(view):
    """걸음은 틀의 것을 쓰고, 가방만 한 박자 늦게 들썩인다."""
    out = walk(view, 3)
    for k, move in enumerate(out):
        dx, dy = move["front"]
        move["front"] = (dx, dy + (0, 1, 0, 1)[k] - 1)
    return out


def give(view):
    """두 손으로 편지를 내민다."""
    top = {name: (0, 1) for name in ("head", "face", "body", "front")}
    if view == "back":
        return [top, {"held": (0, 0, "letter")}, {"held": (0, 0, "letter")}]
    out = {"far_arm": (0, 0, "give"), "near_arm": (0, 0, "give")}
    return [top, {**out, "held": (0, 0, "letter")}, {**out, "held": (0, 0, "letter")}]


NONE = "."
CAST = Cast(
    colors=COLORS, closed=True, size=(34, 34), small="eqoY",
    views={
        "front": dict(head=Part(HEAD, 10, 6), face=Part(EYES, 14, 14, {"blink": SHUT}), body=Part(BODY, 11, 19), front=Part(BAG, 7, 23),
                      far_arm=Part(ARM, 10, 20, {"give": "."}), near_arm=Part(ARM, 22, 20, {"give": "."}), held=Part(NONE, 14, 22, {"letter": LETTER}), far_leg=Part(LEG, 13, 26), near_leg=Part(LEG, 18, 26)),
        "side": dict(head=Part(SIDE_HEAD, 10, 6), face=Part("e\ne", 20, 14, {"blink": ".\ne"}), body=Part(SIDE_BODY, 12, 19), front=Part(SIDE_BAG, 8, 23),
                     near_arm=Part("CC\nCC\nCC\ncc\nss", 16, 20, {"give": GIVE}), held=Part(NONE, 20, 21, {"letter": LETTER}), far_leg=Part(FAR_LEG, 16, 26), near_leg=Part(SIDE_LEG, 14, 26)),
        "back": dict(head=Part(BACK_HEAD, 10, 6), body=Part(BACK_BODY, 11, 19), front=Part(flip(BAG), 19, 23),
                     far_arm=Part(ARM, 10, 20), near_arm=Part(ARM, 22, 20), held=Part(NONE, 14, 14, {"letter": "."}), far_leg=Part(LEG, 13, 26), near_leg=Part(LEG, 18, 26)),
    },
    moves={"idle": (4, idle), "walk": (9, step), "give": (4, give)},
    order={"front": ("far_leg", "near_leg", "body", "far_arm", "near_arm", "front", "head", "face", "held"),
           "side": ("far_leg", "near_leg", "body", "front", "near_arm", "head", "face", "held"),
           "back": ("held", "far_leg", "near_leg", "body", "far_arm", "near_arm", "front", "head")},
)
