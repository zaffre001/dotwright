"""몸보다 넓은 밀짚모자를 쓴 목동과, 말을 안 듣는 양.

목동은 앞 3/4과 뒤 3/4을 찍고 좌우로 뒤집어 네 대각선을 만든다. 양의 앞모습은 works/beasts.py의 것을 그대로 쓰고, 뒷모습과 동작만 새로 찍었다.

    python games/sheep/figures.py 폴더    # 8배로 확대한 확인용 그림
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path[:0] = [str(HERE.parents[1] / "skills" / "dotwright"), str(HERE.parents[1] / "works")]
from beasts import BEASTS
from dotwright.brief import Brief
from dotwright.sheets import compose, walk
from dotwright.stamp import OUTLINE, blank, outline, paint, rows, save, side_by_side, stamp
from moves import trot

BRIEF = Brief(
    sentence="모자만 큰 목동이 양에게 다가가지만 양은 들은 척도 안 한다.",
    keep=("몸보다 넓은 밀짚모자", "갈고리 지팡이", "빨간 망토"),
    drop={"피리와 가방": "지팡이 하나로 목동인 줄 안다", "입": "점눈과 모자챙이면 표정이 된다", "망토의 무늬": "밑단의 띠 한 줄이면 천으로 읽힌다"},
    push="모자챙을 머리의 1.7배로",
    size=(36, 40), colors=16,
)
COLORS = {"y": "#f4cc68", "Y": "#d09a48", "i": "#fce8a4", "r": "#d4483c", "R": "#a43040", "c": "#fbe8cc", "h": "#6c4434", "s": "#ffd9bc", "b": "#f6a690",
          "p": "#4c4464", "k": "#5c3c34", "K": "#7c5040", "w": "#8c5c3c", "W": "#b8804c", "e": OUTLINE}

HAT = """
.........yyyyyy.........
.......yyyyyyyyyy.......
......yiiyyyyyyyyY......
......yiyyyyyyyyyY......
......yyyyyyyyyyyY......
....yyrryyyyyyyyrryy....
..yyyyrrrrrrrrrrrryyyy..
.yyyyyyyrrrrrrrryyyyyyy.
yyiiyyyyyyyyyyyyyyyyyyyy
yyyyiiyyyyyyyyyyyyyyyyyy
.YyyyyyyyyyyyyyyyyyyyYY.
...YYYYyyyyyyyyyyYYYY...
.......YYYYYYYYYY.......
"""
HEAD = """
...hhhhhhhh...
.hhhhhhhhhhhh.
hhhhhhhhhhhhhh
hhhhhhhhhhhhhh
hhhhhhhsssssss
hhhhhsssssssss
hhhhssssssssss
hhhsssssssssss
hhhsssssssssss
.hhssbssssssb.
..hssssssssss.
....sssssss...
"""
EYES = """
e....e
e....e
"""
SHUT = """
......
ee..ee
"""
CAPE = """
....rrrrrr....
..rrrrrrrrrr..
.rrrrrrrrrrrr.
.rrrrrrrrrrrr.
.rrrrrrrrrrrr.
rrrrrrrrrrrrrr
cccrrrrrrrrccc
rrccccccccccrr
"""
LEG = """
ppp
KKK
KKKK
"""
FAR = """
ppp
kkk
kkkk
"""
CROOK = """
.WWW.
WW.WW
W...W
....W
...WW
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
...W.
"""
ARM = """
...rr
..rrr
.rrrr
ssrr.
ss...
"""
BACK_CROOK = """
.WWW.
WW.WW
W...W
W....
WW...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
.W...
"""
BACK_ARM = """
rr...
rrr..
rrrr.
.rrss
...ss
"""
BACK_HAT = """
.........yyyyyy.........
.......yyyyyyyyyy.......
......yyyyyyyyiiyY......
......yyyyyyyyyiyY......
......yyyyyyyyyyyY......
....yyrryyyyyyyyrryy....
..yyyyrrrrrrrrrrrryyyy..
.yyyyyyyrrrrrrrryyyyyyy.
yyyyyyyyyyyyyyyyyyyiiyyy
yyyyyyyyyyyyyyyyyyyyyyyy
.YYyyyyyyyyyyyyyyyyyyyY.
...YYYYyyyyyyyyyyYYYY...
.......YYYYYYYYYY.......
"""
BACK_HEAD = """
...hhhhhhhh...
.hhhhhhhhhhhh.
hhhhhhhhhhhhhh
hhhhhhhhhhhhhh
hhhhhhhhhhhhhh
hhhhhhhhhhhhhh
hhhhhhhhhhhhhs
hhhhhhhhhhhhss
hhhhhhhhhhhhss
.hhhhhhhhhhhs.
..hhhhhhhhhs..
....sssss.....
"""
SIZE, FOOT = (36, 42), (17, 39)

FRONT = dict(far_leg=(FAR, 18, 35), near_leg=(LEG, 13, 36), body=(CAPE, 11, 28), head=(HEAD, 11, 18), face=(EYES, 17, 25), hat=(HAT, 6, 11), held=(CROOK, 4, 13), near_arm=(ARM, 7, 29))
BACK = dict(far_leg=(FAR, 13, 35), near_leg=(LEG, 17, 36), body=(CAPE, 11, 28), head=(BACK_HEAD, 11, 18), hat=(BACK_HAT, 6, 11), held=(BACK_CROOK, 26, 12), near_arm=(BACK_ARM, 24, 29))
ORDER = {"front": ("far_leg", "near_leg", "body", "head", "face", "hat", "held", "near_arm"), "back": ("held", "far_leg", "near_leg", "near_arm", "body", "head", "hat")}


def shepherd(view="front", move=None, poses=None):
    parts, move, poses = {"front": FRONT, "back": BACK}[view], move or {}, poses or {}
    out = []
    for name in ORDER[view]:
        if name in parts:
            art, x, y = parts[name]
            dx, dy = move.get(name, move.get("all", (0, 0)))
            out.append((name, poses.get(name, art), x + dx, y + dy))
    return compose(SIZE, out, COLORS, closed=True)


TOP = ("body", "head", "face", "hat", "held", "near_arm")


def breathe(view):
    """숨을 쉰다. 모자가 한 박자 늦게 내려왔다 늦게 올라간다. 두 번째 숨에 눈을 깜빡인다."""
    low = lambda *names: {name: (0, 1) for name in names}
    one = [{}, low("body"), low("body", "head", "face", "near_arm", "held"), low(*TOP), low("head", "face", "hat", "near_arm", "held"), low("hat")]
    out = [shepherd(view, m) for m in one * 2]
    out[7] = shepherd(view, one[1], {"face": SHUT})
    return out


def stroll(view):
    out = []
    for m in walk("front34", 2):
        m = {name: m.get(name, (0, 0)) for name in FRONT}
        m["held"] = m["near_arm"] = (0, m["body"][1])
        out.append(shepherd(view, m))
    return out


def cheer(view):
    """양이 다 들어갔을 때. 지팡이를 치켜들고 한 번 뛴다."""
    up = {"held": (0, -5), "near_arm": (0, -3)}
    return [shepherd(view, up), shepherd(view, {**{n: (0, -2) for n in FRONT}, "hat": (0, -3), "held": (0, -7), "near_arm": (0, -5)})]


# 양 -------------------------------------------------------------------
WOOL, SHEEP = BEASTS["sheep"]
BEHIND = """
.............WWWW....
....WWW.WWW.WWWWWW...
..WWWWWWWWWFWWWWWWF..
.WWWWWWWWWFFWWWWWWFF.
.WWWWWWWWWWFWWWWWWFFF
.WWWWWWWWWWWWWWWWWW..
WWWWWWWWWWWWWWWWWWWW.
WWWWWWWWWWWWWWWWWWWW.
WWWvWWWWWWWWWWWWWWW..
.WWvvWWWWWWWWWWWWWW..
..vvWWWWWWWWWWWWWW...
...vvvWWvvvvvWWvv....
....KK.kk..KK.kk.....
....KK.kk..KK.kk.....
"""
BEASTS.setdefault("sheep behind", (WOOL, BEHIND))
BLINK = SHEEP.replace("WeFFFFeF", "WFFFFFFF", 1).replace("WeFFFFeF", "eeFFFeeF", 1)
BODY = """
.....................
....WWW.WWW.WW.......
..WWWWWWWWWWWWWWW....
.WWWWWWWWWWWWWWWWWW..
.WWWWWWWWWWWWWWWWWWW.
WWWWWWWWWWWWWWWWWWWW.
WWWWWWWWWWWWWWWWWWWW.
WWWWWWWWWWWWWWWWWWW..
WWWWWWWWWWWWWWWWWWW..
.WWWWWWWWWWWWWWWWW...
..vWWWWWWWWWWWWWW....
...vvvWWvvvvvWWW.....
....KK.kk..KK.kk.....
....KK.kk..KK.kk.....
"""
FACE = """
...FFFF....
FFFFFFFFFFF
.FFFFFFFFF.
..FFFFFFF..
..eFFFFeF..
..eFFFFeF..
...FFFFF...
....FFF....
"""
LOAF = """
.....................
.....................
.....................
.............WWW.....
....WWW.WWW.WWWWW....
..WWWWWWWWWWWWWWWW...
.WWWWWWWWWWWWWWWWWW..
.WWWWWWWWWWWFFFFWWW..
WWWWWWWWWFFFFFFFFFFF.
WWWWWWWWWWFFFFFFFFF..
WWWWWWWWWWeFFFFeFFW..
WWWWWWWWWWeFFFFeFFW..
.WWWWWWWWWWFFFFFFWW..
..vvWWWWvvvvFFFFvv...
"""
LOAF_SHUT = LOAF.replace("WeFFFFeFFW", "WFFFFFFFFW", 1).replace("WeFFFFeFFW", "eeFFFeeFFW", 1)


def sheep(art=SHEEP, face=None):
    """face는 따로 놓는 얼굴의 줄. 풀을 뜯을 때 고개만 오르내린다."""
    canvas = blank(24, 17)
    paint(canvas, art, 1, 1, {**WOOL, "e": OUTLINE})
    if face is not None:
        paint(canvas, FACE, 10, face, {**WOOL, "e": OUTLINE})
    outline(canvas)
    return canvas


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    save(out / "shepherd@8x.png", side_by_side([shepherd("front"), shepherd("front", poses={"face": SHUT}), shepherd("back"), *cheer("front")], gap=2), 8)
    save(out / "stroll@5x.png", side_by_side(stroll("front") + stroll("back"), gap=2), 5)
    save(out / "sheep@8x.png", side_by_side([sheep(a) for a in (SHEEP, BEHIND, BLINK, LOAF, LOAF_SHUT)] + [sheep(BODY, 7), sheep(BODY, 8)], gap=2), 8)
    save(out / "trot@6x.png", side_by_side(trot("sheep") + trot("sheep behind"), gap=2), 6)
