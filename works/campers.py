"""모닥불 곁에서 쉬는 자세들. 도트를 글자로 하나씩 찍는다. 색과 얼굴은 swordsman.py와 beasts.py를 그대로 쓰고 몸짓만 새로 찍는다.

자세마다 한 문장으로 줄인 뒤 그 문장에 없는 것은 그리지 않았다. 잠든 짐승에게는 다리가 없다.
"""
import sys
from pathlib import Path

from beasts import BEASTS
from dotwright.stamp import OUTLINE, outline, paint, save, side_by_side
from swordsman import COLORS, HEAD

FIRE = {"L": "#5a3426", "l": "#8a5636", "r": "#d8452c", "o": "#ff9038", "y": "#ffd868", "w": "#fff6c8"}

# 이름: (색을 빌릴 짐승, 도트). e는 감은 눈이다.
POSES = {
    # 곰: 등을 내준 산. 검사가 폭 파묻힐 만큼 크다
    "bear": ("bear", """
..............MMMMMMMMMM......................
..........MMMMMMMMMMMMMMMMMM..................
.......MMMMMMMMMMMMMMMMMMMMMMMM...............
.....MMMMMMMMMMMMMMMMMMMMMMMMMMMM.MMM.....MMM.
...MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM...MMMMM
..MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM
..MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM.
.MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM.
.MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM
MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM
MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMeeeMMMMMeeeMM
MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMcnnncMMMMM
MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMcccnccMMMM.
MMMMMMMMMMMMMMMMMMMMMMMMMMmMMMMMMMMMccccccMMMM.
MMMMMMMMMMMMMMMMMMMMMMMMMmmMMMMMMMMMMccccMMMM..
MMMMMMMMMMMMMMMMMMMMMMMMMmmmmmmmmmmmmmmmmmmm...
MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM.
.MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM.
"""),
    # 여우: 꼬리를 이불로 덮었다
    "fox": ("fox", """
..............k....k...
..............OO..OO...
.....OOOOOO...OOOOOO...
...OOOOOOOOOOOOOOOOOO..
..OOOOOOOOOOOOOOOOOOO..
..OOOOOOOOOOOeeOOOOee..
.OOOOOOOOOOOWWWWWWWWW..
.OOOOOOODDDDDWWWWnWW...
.OOOOODDOOOOODDDDDDDD..
.OOOODOOOOOOOOOWWWWWWW.
..OOOOOOOOOOOOWWWWWWWWW
...OOOOOOOOOOOOWWWWWWW.
"""),
    # 고양이: 불을 보는 뒷모습. 얼굴이 없어도 무엇을 보는지 안다
    "cat": ("cat", """
...G.....G.....
...GG...GG.....
...GGGGGGG.....
..GGGGGGGGG....
..GGGGGGGGG....
..GGGGGGGGG....
...GGGGGGG.....
...GGgggGG.....
..GGGGGGGGG....
..GGGgggGGG....
.GGGGGGGGGGG...
.GGGGgggGGGG...
.GGGGGGGGGGG..G
.GGGGGGGGGGG.GG
..GGGGGGGGGGGG.
"""),
    # 양: 땅에 내려앉은 구름
    "sheep": ("sheep", """
......WWW...WWW.......
...WWWWWWWWWWWWWWW....
..WWWWWWWWWWWWWWWWW...
.WWWWWWWWWWWWFFFWWWW..
WWWWWWWWWWWFFFFFFFFFF.
WWWWWWWWWWWWFFFFFFFF..
WWWWWWWWWWWWeeFFFee...
.WWWWWWWWWWWFFFFFFF...
WWWWWWWWWWWWWFFFFF....
WWvWWWWWvWWWWWFFWWW...
.vvvWWvvvvWWWvvWWvv...
"""),
    # 카피바라: 혼자 깨어 불만 보는 녀석. 사람처럼 앉았다
    "capybara": ("capybara", """
......CC.CC........
.....CCCCCCCCC.....
....CCCCCCCCCCCC...
....CCCCCCCCCCCCC..
....CCCCCeeCCCCnn..
....CCCCCCCCCCCnn..
....CCCCCCCCCCCCC..
....CCCCCCCCCCCC...
...CCCCCCCCCC......
..CCCCCCCCCCC......
.CCCCCCDCCCCC......
.CCCCCCCDDDCCCC....
CCCCCCCCCCDDDDD....
CCCCCCCCCCCCC......
CCCCCCCCCCCCCC.....
.CCCCCCCDDDCCCCCC..
.CCCCCCCCCCDDCCCC..
"""),
    # 멧돼지: 먹다가 그대로 잠들었다. 엉덩이는 서 있고 코는 땅에 박혔다
    "boar": ("boar", """
.....BBBBBBB..............
...BBBBBBBBBBB............
B.BBBBBBBBBBBBBB..........
.BBBccccccccBBBBB.........
.BBBBBBBBBBBBBBBBB.B....B.
.BBBccccccccccBBBBBBB..BB.
.BBBBBBBBBBBBBBBBBBBBBBBB.
.BBBBccccccccBBBBBBBBBBBBB
.BBB.BBBBBBBBBBBBBBBBBBBBB
.BBB.DDDBBBBBBBeeBBBBBeeBB
.BBB.DDD.BBBBBBBBpppppBBB.
.BBB.DDD..BBBBBBBpnpnpBBB.
.kkk.kkk....BBBBBpppppBB..
"""),
}
# 이끼 짐승: 언덕인 줄 알았다. 서 있는 그림에서 다리만 묻는다
MOSS = "\n".join(BEASTS["mossback"][1].strip("\n").split("\n")[:-3]).replace("SSeSSSSeS", "SSSSSSSSS", 1).replace("SSSeSSSSeS", "SSeeSSSeeS")

# 검사: 외투 속에 웅크리고 존다. 팔다리 대신 장화 코만 내민다
NAP = """
...TTTTTTTTTT....
..RtTTTTTTTTtr...
.RRRtttttttRRRr..
.RRRRRRRRRRRRRr..
RRRrrrrrrrrrRRRr.
RRRRSSrRRrSSRRRr.
RRRgggrRRrgggRRr.
.rKKKKgrrgKKKKr..
.KKKKKK..KKKKKK..
..kkkk....kkkk...
"""
LIDS = """
ee....ee
"""

FLAMES = ["""
......r......
.....rr......
.....ror.....
....roor..r..
...roooor.r..
...rooyor.rr.
..rooyyoorror
..royyyyooror
.rooywyyyoor.
.rooywwyyoor.
..rooywwyoor.
...rooyyoor..
""", """
.......r.....
......rr.....
.....ror.....
..r..roor....
..r.rooor....
.rr.royoor...
.rorooyyoor..
.rorooyyyoor.
..rooyywyoor.
..rooyywwyor.
...roywwyoor.
....rooyoor..
""", """
.....r.......
.....rr...r..
....roor..r..
....rooor.rr.
...rooyor.or.
...royyoorror
..rooyyyooor.
..rooywyyoor.
.rooyywyyoor.
.royywwwyoor.
..roywwyoor..
...rooyyoor..
""", """
......r......
..r...rr.....
..rr.roor....
...r.rooor...
..rorooyor...
..rorooyyor..
.rooooyyyoor.
.rooyyywyoor.
.rooyywwyoor.
..royywwyyor.
..rooywwyoor.
...rooyyoor..
"""]
LOGS = """
..ll..........LL.
.llLL........LLll
..LLlll....llLLL.
....LLlllllLLL...
..llLLLLLLLLLll..
.LLLL.......LLLL.
"""
SWORD = """
....gg...
....gg...
...kk....
...kk....
.gggggg..
gg.CC.gg.
...Cc....
..CCc....
..CCc....
..CCc....
..CC.....
.CCc.....
"""


def pose(name):
    """캐릭터 한 마리. 숨을 들이쉰 그림은 swell로 만든다."""
    if name == "mossback":
        colors, art = BEASTS["mossback"][0], MOSS
    else:
        kin, art = POSES[name]
        colors = BEASTS[kin][0]
    rows = art.strip("\n").split("\n")
    canvas = [[None] * (max(map(len, rows)) + 2) for _ in range(len(rows) + 2)]
    paint(canvas, art, 1, 1, {"k": "#4a2c28", **colors, "e": OUTLINE})
    outline(canvas)
    return canvas


def napper(drop=0):
    """조는 검사. 고개가 한쪽으로 기울고, drop만큼 더 떨어진다."""
    canvas = [[None] * 21 for _ in range(25)]
    paint(canvas, NAP, 1, 14, COLORS)
    rows = HEAD.strip("\n").split("\n")
    for j, row in enumerate(rows):  # 위로 갈수록 옆으로 밀어 기울인다
        paint(canvas, row, 1 + (2 if j < 4 else 1 if j < 8 else 0), 1 + j + drop, COLORS)
    paint(canvas, LIDS, 5, 13 + drop, COLORS)
    outline(canvas)
    return canvas


def bubble(size):
    """콧물 방울. 잠들었다는 말을 그림 하나로 줄인 기호다."""
    rows = {4: ".bb./bwbb/bbbb/.bb.", 5: ".bbb./bwbbb/bwbbb/bbbbb/.bbb.", 6: ".bbbb./bwwbbb/bwbbbb/bbbbbb/bbbbbb/.bbbb.", 7: "..bbb../.bwwbb./bwwbbbb/bwbbbbb/bbbbbbb/.bbbbb./..bbb.."}[size]
    return still(rows.replace("/", "\n"), {"b": "#b8dcf0", "w": "#ffffff"})


def marshmallow():
    """불에 굽는 마시멜로. 카피바라가 든 막대 끝에 있다."""
    canvas = still("""
.ww.
wwww
wwvv
.vv.
""", {"w": "#fff4e4", "v": "#e0a878"})
    canvas = [row + [None] * 16 for row in canvas] + [[None] * 22 for _ in range(13)]
    for k in range(18):  # 막대는 한 도트 굵기다. 굵으면 통나무로 보인다
        canvas[4 + k * 13 // 16][4 + k] = "#f4cc94"
    return canvas


def swell(canvas, row):
    """들이쉰 숨. 배의 한 줄을 늘려 키가 한 도트 커진다."""
    return canvas[:row] + [canvas[row]] + canvas[row:]


def still(art, colors, edge=True):
    rows = art.strip("\n").split("\n")
    canvas = [[None] * (max(map(len, rows)) + 2) for _ in range(len(rows) + 2)]
    paint(canvas, art.replace(" ", "o"), 1, 1, colors)
    if edge:
        outline(canvas)
    return canvas


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
    row = [napper(), *(pose(name) for name in ("bear", "boar", "cat", "fox", "sheep", "capybara", "mossback"))]
    save(out / "campers@8x.png", side_by_side(row, gap=3), 8)
