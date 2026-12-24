"""헬멧이 너무 큰 신참 소방관. 네 방향, 서기와 걷기와 헬멧 추켜올리기.

    python -m dotwright cast firefighter.py --out out
"""
from dotwright.brief import Brief
from dotwright.sheets import Cast, Part, idle, walk
from dotwright.stamp import OUTLINE

BRIEF = Brief(
    sentence="신참 소방관이 눈까지 흘러내린 헬멧 밑으로 겨우 내다보며 제 몸만 한 호스를 메고 간다.",
    keep=("한쪽 눈까지 기울어 내려온 큰 빨간 헬멧", "팔을 꿰어 어깨에 건 둥근 호스"),
    drop={"산소통과 마스크": "호스와 다툰다", "코트의 단추와 주머니": "이 크기에서는 얼룩이 된다",
          "입": "눈이 숨었다 나오는 것만으로 읽힌다", "도끼": "든 것은 호스 하나면 된다"},
    push="헬멧이 머리보다 여섯 도트 넓고 챙이 한쪽 눈을 반쯤 덮는다",
    size=(38, 38), colors=18,
)
COLORS = {"H": "#dc4838", "h": "#a42c40", "i": "#f88460", "G": "#f8cc50", "g": "#c88030",
          "s": "#ffdcc0", "b": "#f8a898", "R": "#885038", "r": "#713d32",
          "N": "#4c64a0", "n": "#364880", "W": "#f4e6b0", "w": "#c0a070", "v": "#a07c58",
          "K": "#6c5464", "k": "#4c3a54", "e": OUTLINE}
flip = lambda art: "\n".join(row[::-1] for row in art.strip("\n").split("\n"))

# 앞 ------------------------------------------------------------------
HELMET = """
........HHHHH.......
.....HHHHHHHHHH.....
...HiiHHGGGGHHHHH...
..HiiHHGGGGGGHHHHH..
..HiHHHGGggGGHHHHH..
.HHHHHHGGggGGHHHHHH.
.HHHHHHGGggGGHHHHHH.
.hhHHHHHGGGGHHHHHHH.
HHHhhHHHHGGHHHHHHHH.
HHHHHhhhHHHHHHHHHhhH
.hhhHHHHhhhhHHHhhHHH
....hhhHHHHHhhhhHHHH
.......hhhHHHHHHHHHH
..........hhhhhhhhh.
"""
LEVEL = """
.......HHHHHH.......
.....HHHHHHHHHH.....
...HiiHHGGGGHHHHH...
..HiiHHGGGGGGHHHHH..
..HiHHHGGggGGHHHHH..
.HHHHHHGGggGGHHHHHH.
.HHHHHHGGggGGHHHHHH.
.HHHHHHHGGGGHHHHHHH.
.hhHHHHHHGGHHHHHHhh.
HHHhhhhhhhhhhhhhhHHH
HHHHHHHHHHHHHHHHHHHH
.hhhhhhhhhhhhhhhhhh.
"""
HEAD = """
.....RRRR.....
...RRRRRRRR...
..RRRRRRRRRR..
.RRRRRRRRRRRR.
.RRRRRRRRRRRR.
RRRRRRRRRRRRRR
RRRsRRRssRRRRR
RssssssssssssR
RssssssssssssR
RssssssssssssR
.sbssssssssbs.
..ssssssssss..
...ssssssss...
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
...nnnnnn...
.NNNnnnnNNN.
.NNNNNNNNNN.
.NNNNNNNNNN.
.NNNNNNNNNN.
.GGGGGGGGGG.
.NNNNNNNNNN.
NNNNNNNNNNNN
NNNNNNNNNNNN
"""
ARM = """
NN.
NNN
NNN
NNN
GGG
.gg
.gg
"""
# 어깨에서 옆으로 나와 챙을 짚은 팔. 손이 맨 위다
PUSH = """
...ggg
...ggg
...GGG
...NNN
..NNNN
..NNN.
NNNN..
NNN...
"""
REACH = """
...ggg
...ggg
...GGG
...NNN
...NNN
...NNN
..NNNN
..NNN.
NNNN..
NNN...
"""
HOSE = """
...WWW...
..WWwWW..
.WWwwwWW.
.WwwWwwW.
.WwWNWwW.
WwwNNNwwW
WwWNNNWwW
WwWGGGWwW
WwWgggWwW
WwwgggwwW
.WwwwwwWW
..WWWWWW.
"""
NOZZLE = """
..Ww
.WWw
.Ww.
.Ww.
.GG.
.gg.
GGG.
"""
LEG = """
nnn
nnn
KKK
KKK
KKK
"""
# 옆 ------------------------------------------------------------------
SIDE_HELMET = """
.........HHHHH..........
......HHHHHHHHHHGG......
.....HHHiiHHHHHHGGG.....
....HHHiiHHHHHHGGggG....
....HHHiHHHHHHHGGggG....
...HHHHHHHHHHHHHGggG....
...HHHHHHHHHHHHHGGG.....
...hhHHHHHHHHHHHHGG.....
..HHHhhhhHHHHHHHHHHH....
.HHHHHHHHhhhhHHHHHHhh...
HHHHHHHHHHHHHhhhhhhHHH..
HHHHHHHHHHHHHHHHHHHHHHH.
HHHHHhhhhhhhhhhhhhhhhh..
hhhh....................
"""
SIDE_LEVEL = """
.........HHHHH..........
......HHHHHHHHHHGG......
.....HHHiiHHHHHHGGG.....
....HHHiiHHHHHHGGggG....
....HHHiHHHHHHHGGggG....
...HHHHHHHHHHHHHGggG....
...HHHHHHHHHHHHHGGG.....
...HHHHHHHHHHHHHHGG.....
..HHhhhhhhhhhhhhhhhh....
HHHHHHHHHHHHHHHHHHHHHH..
HHHHHHHHHHHHHHHHHHHHHHH.
HHHhhhhhhhhhhhhhhhhhhh..
hh......................
"""
SIDE_HEAD = """
....RRRRR....
..RRRRRRRRR..
..RRRRRRRRR..
.RRRRRRRRRRR.
..RRRRRRRRR..
.RRRRRRRRRRRR
RRRRRRRRsRRss
RRRRRRsssssss
RRRRRRsssssss
RRRRRssssssss
.RRRRssssssbs
..RRssssssss.
....sssssss..
"""
SIDE_BODY = """
..nnnnnn.
.NNnnnnN.
.NNNNNNN.
.NNNNNNNN
.NNNNNNNN
.GGGGGGGG
.NNNNNNNN
NNNNNNNNN
NNNNNNNNN
"""
SIDE_ARM = """
NNN
NNN
NNN
NNN
GGG
.gg
.gg
"""
SIDE_HOSE = """
...WWWW...
..WWwwWW..
.WWwwwwWW.
.WwwWWwwW.
.WwWNNWwW.
WwwNNNNwwW
WwWNNNNWwW
WwWGGGGWwW
WwWggggWwW
WwwggggwwW
.WwwwwwwWW
..WWWWWWW.
"""
SIDE_LEG = """
nnn.
nnn.
KKK.
KKKK
KKKK
"""
FAR_SIDE_LEG = SIDE_LEG.replace("K", "k")
# 뒤 ------------------------------------------------------------------
BACK_HELMET = """
.......HHHHH........
.....HHHHHHHHHH.....
...HHHHHHHHHHiiHH...
..HHHHHHHHHHHHiiHH..
..HHHHHHHHHHHHHiHH..
.HHHHHHHHHHHHHHHHHH.
.HHHHHHHHHHHHHHHHHH.
.HHHHHHHHHHHHHHHHhh.
.hHHHHHHHHHHHHHhhHHH
HHhhHHHHHHHHhhhHHHHH
HHHHhhhhhhhhHHHHHhh.
HHHHHHHHHHHHHHHHh...
.hhhHHHHHHHHHHhh....
....hhhhhhhhhh......
"""
BACK_HEAD = """
.....RRRR.....
...RRRRRRRR...
..RRRRRRRRRR..
.RRRRRRRRRRRR.
.RRRRRRRRRRRR.
RRRRRRRRRRRRRR
RRRRRRRRRRRRRR
RRRRRRRRRRRRRR
RRRRRRRRRRRRRR
RRRRRRRRRRRRRR
.RRRRRRRRRRRR.
..sRRRRRRRRs..
...ssssssss...
"""
BACK_BODY = """
...nnnnnn...
.NNNNNNNNNN.
.NNNNNNNNNN.
.NNNNNNNNNN.
.NNNNNNNNNN.
.GGGGGGGGGG.
.NNNNNNNNNN.
NNNNNNNNNNNN
NNNNNNNNNNNN
"""
BACK_HOSE = """
...WWW...
..WWwWW..
.WWwwwWW.
.WwwWwwW.
.WwWNWwW.
WwwNNNwwW
WwWNNNWwW
WwWGGGWwW
WwWNNNWwW
WwwNNNwwW
WWwwwwwW.
.WWWWWW..
"""

TOP = ("tail", "far_arm", "body", "head", "face", "held", "near_arm", "over")


def breathe(view):
    """두 번 숨 쉰다. 틀의 네 장에, 머리에 안 맞는 헬멧만 한 박자 늦게 내려왔다 늦게 올라가는 장을 더했다. 두 번째 숨에 눈을 깜빡인다."""
    rest, body, both, head = idle(view)
    breath = [rest, body, {**both, "over": (0, 0)}, head, {"over": (0, 1)}]
    return breath + [rest, {**body, "face": (0, 0, "blink")}, *breath[2:]]


def march(view):
    """걸음은 틀의 것을 쓰고, 노즐만 한 박자 늦게 흔든다."""
    out = walk(view, 3)
    swing = (1, 0, -1, 0) if view == "side" else (0, 1, 0, -1)
    for k, step in enumerate(out):
        dx, dy = step["tail"]
        step["tail"] = (dx + swing[k], dy)
    return out


def shove(view):
    """헬멧을 밀어 올려 두 눈을 내놓고 둘러본다. 손을 떼면 도로 떨어져 눈을 덮는다."""
    hand = "near_arm" if view == "front" else "far_arm"
    out = {"front": 1, "side": 1, "back": -4}[view]  # 뒤집은 그림은 어깨가 오른쪽 끝에 있다
    up = {"over": (0, -2, "level"), hand: (out, -9, "reach")}
    fall = {**{name: (0, 1) for name in TOP}, "over": (0, 3), "face": (0, 1, "blink")}
    return [{hand: (out, -7, "push")}, up, up, {**up, "face": (0, 0, "blink")}, up, up, {"over": (0, -2, "level")}, fall, fall, {}]


# 턱이 호스를 덮고, 헬멧(over)은 손(near_arm) 뒤에 온다
CAST = Cast(
    colors=COLORS, closed=True, size=(38, 38), small="ebRgi",
    views={
        "front": dict(head=Part(HEAD, 12, 10), face=Part(EYES, 16, 18, {"blink": SHUT}), over=Part(HELMET, 9, 5, {"level": LEVEL}),
                      body=Part(BODY, 13, 22), held=Part(HOSE, 7, 20), tail=Part(NOZZLE, 5, 25),
                      near_arm=Part(ARM, 23, 23, {"push": PUSH, "reach": REACH}), far_leg=Part(LEG, 15, 30), near_leg=Part(LEG, 20, 30)),
        "side": dict(head=Part(SIDE_HEAD, 12, 10), face=Part("e\ne", 22, 18, {"blink": ".\ne"}), over=Part(SIDE_HELMET, 6, 5, {"level": SIDE_LEVEL}),
                     body=Part(SIDE_BODY, 14, 22), held=Part(SIDE_HOSE, 11, 20), tail=Part(NOZZLE, 9, 25),
                     far_arm=Part(SIDE_ARM, 21, 23, {"push": PUSH, "reach": REACH}), far_leg=Part(FAR_SIDE_LEG, 17, 30), near_leg=Part(SIDE_LEG, 16, 30)),
        "back": dict(head=Part(BACK_HEAD, 12, 10), over=Part(BACK_HELMET, 9, 5, {"level": flip(BACK_HELMET)}),
                     body=Part(BACK_BODY, 13, 22), held=Part(BACK_HOSE, 22, 20), tail=Part(flip(NOZZLE), 29, 25),
                     far_arm=Part(flip(ARM), 12, 23, {"push": flip(PUSH), "reach": flip(REACH)}), far_leg=Part(LEG, 15, 30), near_leg=Part(LEG, 20, 30)),
    },
    moves={"idle": (4, breathe), "walk": (8, march), "shove": (8, shove)},
    order={view: ("far_arm", "far_leg", "near_leg", "body", "tail", "held", "head", "face", "over", "near_arm") for view in ("front", "side", "back")},
)
