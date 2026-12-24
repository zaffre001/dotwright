"""처음 그리는 주제 둘: 양은냄비 라면."""
from dotwright.brief import Brief
from dotwright.stamp import blank, outline, paint

BRIEF = Brief(
    sentence="한 젓가락 들었더니 면이 끝도 없이 올라온다.",
    keep=("찌그러진 노란 냄비", "솟아오른 면발", "반숙 노른자"),
    drop={"김": "면발의 윤곽을 흐린다", "파와 고춧가루": "잡픽셀이 된다", "손": "젓가락 끝만 봐도 누가 들고 있는지 안다", "가스버너": "냄비보다 커진다"},
    push="면발을 냄비 키의 두 배로 늘인다",
    size=(37, 48), colors=15,
)
COLORS = {
    "N": "#ffe49a", "n": "#e8a848", "m": "#fff6cc",    # 면
    "w": "#8a5636", "W": "#c4854c",                    # 젓가락
    "Y": "#fff0a0", "y": "#f8cc4c", "d": "#d0902c", "D": "#9c6028",  # 냄비
    "r": "#e4502c", "R": "#f88448", "q": "#a83428",    # 국물
    "E": "#fffaf0", "o": "#ffa820", "O": "#ffd860",    # 달걀
}
STICKS = """
..............................WWww
............................WWww..
..........................WWww..WW
........................WWww..WWww
......................WWww..WWww..
....................WWww..WWww....
..................WWww..WWww......
................WWww..WWww........
..............WWww..WWww..........
............WWww..WWww............
..........WWww..WWww..............
........WWww..WWww................
......WWww..WWww..................
....WWww..WWww....................
..WWww..WWww......................
WWww..WWww........................
....WWww..........................
"""
# 면 한 가닥이 줄마다 있는 칸. 가닥마다 따로 휘므로 같은 물결이 되풀이되지 않는다.
LEFT = "65433332222333444433322211100"
LINES = ("...776666655566677777766655544", ".....a99998889999aaaaa9998877", "...ddddddccccccddddddcccccb..", "....ffffffeeefffffffeeee.....")
RIGHT = "ghiiiiiiihhiiiiihhhgggggfffgg"
LOOSE = """
NN..
NN..
.NN.
.NN.
..NN
..NN
..NN
.NN.
.NN.
NN..
NN..
NN..
.NN.
.NNN
..NN
"""
POT = """
........ddyyyyyyyyyyyyydd........
......dyyqqqqqqqqqqqqqqyydd......
....dyyqrrrrrrrrrrrrrrrrqyyd.....
YYyyyqrrrrrrrrrrrrrrrrrrrrqyyyyyd
Yd.yqrrrrrrrrrrrrrrrrrrrrrrqyd.dd
Yd.yqrRRRrrrrrrrrEEEEEErrrrqyd.dd
YyyyyqrrrrrrrrrEEEooooEErrqyydddd
.dd.yyqqrrrrrrrEEoOOoooErqyyd....
...yYYyyqqqrrrrEEooooooEqyydd....
...yYYyyyyyqqqqqEEEooEEyyyydd....
...yYYyyyyyyyyyyyyEEEyyyyyyyd....
...yYYyyyyyyyyyyyyyyyyyyyyyd.....
...yYyyyyyyyyyyyyyyyyyyyyydd.....
...yyyyyyyyyyyyyyyyyyyyyyyddd....
...dyyyyyyyyyyyyyyyyyyyyydddd....
....dyyyyyyyyyyyyyyyyyyddddd.....
.....dddyyyyyyyyyyyyyddddd.......
........dddddddddddddd...........
""".replace(" ", "")


def noodles(canvas, x, y):
    at = [[int(c, 36) if c != "." else None for c in line] for line in (LEFT, *LINES, RIGHT)]
    for j, (a, *lines, b) in enumerate(zip(*at)):
        for i in range(a, b + 1):
            canvas[y + j][x + i] = COLORS["m" if i <= a + 1 and 1 < j < 20 else "N"]
        for line, c in zip(at[1:-1], lines):  # 휘는 자리에서는 앞 칸과 이어 준다
            if c is not None:
                before = c if line[j - 1] is None else line[j - 1]
                for i in range(min(c, before), max(c, before) + 1):
                    canvas[y + j][x + i] = COLORS["n"]


def ramyeon():
    canvas = blank(39, 50)
    paint(canvas, STICKS, 3, 1, COLORS)
    paint(canvas, POT, 2, 30, COLORS)
    noodles(canvas, 8, 7)
    paint(canvas, LOOSE, 30, 5, COLORS)
    outline(canvas)
    return canvas


def draw():
    return [ramyeon()]
