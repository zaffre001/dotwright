"""붕어빵을 호호 불며 먹는 할머니. 이 저장소의 스킬만 읽은 새 에이전트가 그렸다."""
from dotwright.brief import Brief
from dotwright.stamp import OUTLINE, blank, outline, paint, stamp

BRIEF = Brief(
    sentence="할머니가 볼을 잔뜩 부풀려 얼굴만 한 붕어빵을 호호 분다.",
    keep=("뽀글뽀글한 흰 파마머리", "내민 입과 부푼 볼", "한 입 베어 문 큰 붕어빵"),
    drop={"주름과 코": "나이는 머리와 굽은 등이 말한다", "조끼의 꽃무늬": "이 크기에서는 얼룩이 된다", "다리": "쪼그려 앉아 몸뻬 덩어리 하나로 읽힌다"},
    push="붕어빵이 할머니 얼굴보다 넓다",
    size=(64, 48), colors=22,
)
FACE = ("#f79c8c", "#d8584c")
COLORS = {
    "h": "#d4cfdd", "H": "#f2f0f6", "x": "#a49db6",   # 파마머리
    "S": "#ffd9b8", "s": "#eeb08c", "b": "#f79c8c", "m": "#d8584c", "e": OUTLINE,
    "v": "#b0447a", "V": "#d46a9c", "u": "#7e2f62", "w": "#fbf4e8",   # 털조끼. 털, 김, 빵 속살이 같은 흰색
    "a": "#4f8f7c", "z": "#36685e", "p": "#54466e",   # 소매, 몸뻬
    "g": "#d8862c", "G": "#ffc45c", "d": "#b4621e", "r": "#8c3040",   # 붕어빵, 팥
}
HEAD = """
......hhh...hhhh.....
...hhhhHHh.hhHHhhh...
..hhHHhhhhhhhhhhhhh..
.hhHHhhhhxhhhhhhHHhh.
.hhhhhhhxxhhhhxhhHhhh
hhHhhhhhxhhhhxxhhhhhh
hHHhhhxhhhhhhxhhhhhh.
..hhhxxhhSSxhhSSSxhh.
hhHhhxhhSSSSSSSSSSh..
hHHhhhxSSSSSSSSSSSS..
hhhhxhSSSSSSSSSSSSS..
..hhsSSSSSeSSSSSeSS..
hhhhSSSSSeSeSSSeSeS..
hhhxSSSSSSSSSSSSSSS..
.hhhSSSbbbbSSSSSbbbS.
..hhSSbbbbbbSSSSbbbS.
...hSSbbbbbbSSSSSSSmm
....sSSbbbbSSSSSSSSmm
.....sSSSSSSSSSSSSSS.
......sssSSSSSSSSSS..
"""
BODY = """
.......vvvvvvvv...........
....vvvVVVvvvvwww.........
...vVVVvvvvvvwwwwwwwwww...
..vVVvvvvvvvvvwwwwwwwwwv..
..vVvvvvvvvvvvvvwwwwwwvvv.
.vVVvvvvvvvvvvvvvvvvvvvvv.
.vVvvvvvvvvvvvvvvvvvvvvvv.
.vvvvvvvvvvvvvvvvvvvvvvvv.
vVvvvvvvvvvvvvvvvvvvvvvv..
vvvvvvvvvvvvvvvvvvvvvvvv..
vvvvvvvvvvvvvvvvvvvvvvvv..
uvvvvvvvvvvvvvvvvvvvvvu...
uuvvvvvvvvvvvvvvvvvvuu....
.uuuuvvvvvvvvvvvuuuuppp...
..puuuuuuuuuuuuuuppppppp..
..ppppppppppppppppppppp...
.ppppppppppppppppppppppp..
..ppppppppppppppppppppp...
...rrrrrr.....rrrrrrrr....
"""
ARM = """
...aaaaa................
..aaaaaaaa..............
.aaaaaaaaaaa.....SSS....
.aaaaaaaaaaaaaaawSSSSS..
.aaaaaaaaaaaaaaawSSSsss.
.zaaaaaaaaaaaaaawSSSSSS.
..zzaaaaaaaaaaaawSSsss..
....zzzzzzzzzzzz.SSS....
"""
FISH = """
.........ggggggggg...........
.......rwGGGGGGGGGgg........g.
......rrwGGGGGGGGGGGgg.....ggg
......rrwGGGdGGGGGGGGGg...gGGg
..rrrrrwGGGGGdGGdGGGdGGg.gGGdg
.rrrrwwGeGGGGdGGGdGGGdGGgGGdg.
gwwwwGGGeGGGGdGGGdGGGdGGGGGdg.
gGGGGGGGGGGGGdGGGdGGGdGGgGGdg.
gGGGGGGGGGGGdGGGdGGGdGGg.gGGdg
.gGGGGGGGGGGGGGGGGGGgg....gGGg
..ggGGGGGGGGGGGGGGgg.......ggg
....gggGGGGGGGGggg..........g.
.......ggggggggg..............
"""
STEAM = """
..................wwwwww....
.......www......wwwwwwwwww..
.....wwwwwww...wwwwhhhwwwww.
....wwwwhhwww..wwwh...hwwww.
....wwwh..hww..hwwww..hwwww.
.....ww...wwwh..hhhh.wwwwh..
.........wwwwh....wwwwwwh...
.......wwwwwwwwwwwwwwwwh....
....wwwwwwwwwwwwwwwwhh......
..wwwwwwhhhhhhwwwhhh........
wwwwhhh.....................
"""
SHADE = """
..........................qqqqq.
qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq
..qqqqqqqqqqqqqqqqqqqqqqqqqqqq..
"""


def figure():
    canvas = blank(55, 40)
    paint(canvas, BODY, 1, 20, COLORS)
    paint(canvas, HEAD, 5, 2, COLORS)
    paint(canvas, FISH, 24, 19, COLORS)
    paint(canvas, ARM, 11, 26, COLORS)
    outline(canvas)
    return canvas


SKY, SNOW = "#7f9db8", "#b9cad8"
GROUND = (3, 2, 1, 1, 0, 0, 0, 0, 1, 1, 1, 2, 2, 3)  # 눈 덮인 바닥의 높낮이


def picture():
    """배경은 하늘 한 면, 눈 바닥 한 면."""
    w, h = 64, 48
    top = lambda x: 37 + GROUND[x * len(GROUND) // w]
    canvas = [[SNOW if y >= top(x) else SKY for x in range(w)] for y in range(h)]
    paint(canvas, SHADE, 7, 42, {"q": SKY})
    paint(canvas, STEAM, 32, 10, COLORS)
    stamp(canvas, figure(), 4, 4)
    return canvas


def draw():
    return [figure()]
