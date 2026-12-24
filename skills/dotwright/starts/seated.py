"""앉은 사람의 첫 화면. 베껴서 BRIEF부터 고친다. 걸터앉은 옆모습이고 오른쪽을 본다.

    python -m dotwright sheet seated.py --out out
"""
from dotwright import OUTLINE, Brief, lean, sheets, tilt

BRIEF = Brief(
    sentence="아이가 턱에 걸터앉아 코코아를 식히다 존다.",
    keep=("몸보다 큰 털모자", "두 손으로 감싼 컵", "바닥에 안 닿는 발"),
    drop={"무릎과 팔꿈치의 주름": "꺾인 자리만으로 읽힌다", "의자": "앉은 줄 하나면 된다"},
    push="발이 짧아 허공에 떠 있다",
    size=(40, 46), colors=20,
)
FACE = ("#f0907c",)
SIZE = 40, 46
C = {"s": "#f8cca4", "S": "#e8a884", "b": "#f0907c", "e": OUTLINE, "h": "#6c4438", "r": "#d85a50", "R": "#ec8068", "w": "#fff0dc", "a": "#e0c8c4",
     "y": "#e8b04c", "k": "#b47c38", "p": "#58548c", "q": "#444070", "o": "#8c5844", "O": "#6c4038", "m": "#f4f0f4"}
HAT = """
...........www........
..........wwwww.......
..........wwwww.......
......rrrrrrrrrrr.....
....rrrrrrrrrrrRRR....
...rrrrrrrrrrrrrRRR...
..rrrrrrrrrrrrrrrRRR..
..rrrrrrrrrrrrrrrrRR..
..wwwwwwwwwwwwwwwwww..
.wwwwwwwwwwwwwwwwwwwwa
aawwwwwwwwwwwwwwwwwwaa
.aaa..............aa..
"""
# 모자 밑에도 둥근 머리를 끝까지 찍는다. 모자가 뜨거나 늦게 따라오면 정수리가 드러난다
HEAD = """
.......hhhhhh.......
.....hhhhhhhhhh.....
...hhhhhhhhhhhhhh...
..hhhhhhhhhhhhhhhh..
..hhhhhhhhhhhhhhhhh.
.hhhhhhhhhhhhhhhhhh.
hhhhssssssssssssssss
hhhhssssssssssssssss
hhhsssssssssssssssss
hhSSssssssssssssssss
hhSSssssssssssssssss
hhhsssssssssssssssss
.hhsssssssssssssssss
.hhssssssssssssssss.
..hssssssssssssssss.
...ssssssssssssssss.
.....sssssssssssss..
"""
AWAKE = """
.ee......ee
.ee......ee
...........
bbb......bb
bbb......bb
"""
ASLEEP = """
e...e...e..
.eee.....ee
...........
bbb......bb
bbb......bb
"""
# 등은 한 줄로 내려가고, 몸통은 머리보다 짧고 좁다. 앞섶은 배에서 가장 나온다
BODY = """
..yyyyyyyyyy..
.yyyyyyyyyyyy.
yyyyyyyyyyyyy.
yyyyyyyyyyyyy.
yyyyyyyyyyyyy.
yyyyyyyyyyyyy.
yyyyyyyyyyyyyy
yyyyyyyyyyyyyy
yyyyyyyyyyyyyy
.kkkkkkkkkkkkk
"""
# 소매는 뒤와 밑의 선 하나로만 가른다
ARM = """
..yyy.......
.kyyy.......
.kyyyyy.....
.kyyyyyyyy..
..kyyyyyyyss
...kkkkkkkss
"""
CUP = """
mmmmm.
mmmmmm
mmmmmm
mmmmm.
"""
# 엉덩이와 허벅지의 밑줄이 앉은 자리에 붙고, 무릎에서 바로 신이 매달린다
LEG = """
ppppppppppppp...
ppppppppppppppp.
pppppppppppppppp
.qqqqqqqqppppppp
.........oooooo.
.........oooooo.
.........ooooooo
.........OOOOOOO
"""
FAR = LEG.translate(str.maketrans("poO", "qOO"))


def pose(nod=0, awake=True):
    """nod: 떨군 고개(0~4). 골반과 다리는 움직이지 않는다. 어깨는 lean, 고개는 자리와 tilt가 맡는다."""
    bow, fall, slope = (0, 1, 1, 2, 2)[nod], (0, 1, 2, 2, 3)[nod], min(nod, 2)
    x, y = 8 + bow + nod // 2, 13 + fall
    return [("far_leg", FAR, 16, 33), ("leg", LEG, 12, 34), ("body", lean(BODY, bow), 12, 24), ("cup", CUP, 25, 28),
            ("arm", lean(ARM, bow, 3), 15, 27), ("head", tilt(HEAD, slope), x, y - 6),
            ("face", AWAKE if awake else ASLEEP, x + 8, y + 3 + slope // 2), ("hat", tilt(HAT, slope), x - 1, y - 10)]


SEATED = pose()  # sheet가 머리의 비율과 등의 줄을 잰다


def draw():
    return [sheets.compose(SIZE, pose(), C), sheets.compose(SIZE, pose(2, False), C), sheets.compose(SIZE, pose(4, False), C)]
