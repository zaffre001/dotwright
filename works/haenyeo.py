"""처음 그리는 주제 하나: 해녀."""
from dotwright.brief import Brief
from dotwright.stamp import OUTLINE, blank, outline, paint, stamp

BRIEF = Brief(
    sentence="숨비소리를 내쉬며 올라온 해녀가 전복을 번쩍 든다.",
    keep=("얼굴 절반만 한 물안경", "번쩍 든 전복", "주황 테왁"),
    drop={"다리와 오리발": "물속에 있다", "그물 망사리": "테왁과 겹쳐 뭉개진다", "주름과 코": "나이를 묘사하면 하찮은 맛이 사라진다"},
    push="물안경이 얼굴의 절반을 덮는다",
    size=(38, 36), colors=18,
)
COLORS = {
    "k": "#3b4470", "K": "#6474a8", "d": "#2f335a",  # 물옷
    "S": "#ffd9b8", "s": "#eeb08c", "b": "#f79c8c", "e": OUTLINE,
    "G": "#4cb4d4",  # 물안경 테
    "c": "#b4e4f0", "w": "#ffffff",                    # 유리, 반짝임
    "O": "#f47a34", "y": "#ffb45c", "o": "#c44c30",    # 테왁
    "B": "#3f8fb8",                                    # 물
    "a": "#8a5636", "p": "#f4d4e0", "P": "#9cd8cc",    # 전복 껍데기, 자개
}
HEAD = """
.....kkkkkk.....
...kkKKKkkkkk...
..kkKKkkkkkkkk..
.kkKkkkkkkkkkkk.
.kkkGGGGGGGGkkk.
kkkGGcccccccGGkk
kkkGcwwcSSSSSGkk
kkGcwwcSSSSSSSGk
kkGccSeSSSSeSSGk
kkGSSSeSSSSeSSGk
kkGSSSSSSSSSSSGk
kkkGSSSSSSSSSGkk
.kkSGGGGGGGGGSkk
.dkSbbSSSSSbbSk.
..dkSSSSeeSSSk..
...dkSSSSSSSk...
....ddkkkkkd....
"""
BODY = """
...dkkkkkkkkkkkkk
..dkkkkkkkkkkkkkk
.dkkkkkkkkkkkkkk.
.dkkkkkkkkkkkkk..
.dkkkkkkkkkkkkd..
.dkkkkkkkkkkkkd..
.dkkkkkkkkkkkkd..
.dkkkkkkkkkkkkd..
.dkkkkkkkkkkkkd..
.dkkkkkkkkkkkkd..
"""
RAISED = """
.....SSSS
....SSSSs
....sSSS.
....kkkk.
....kkKK.
....kkKk.
...kkKKk.
...kkKk..
..kkKKk..
..kkKk...
.kkKKk...
kkkKk....
kkkkk....
kkkk.....
"""
SHELL = """
......aaaaa....
....aaPPPPPaa..
..aaPPppppPPPa.
.aPPPpwwppppPPa
aPPPpwwppppPPPa
aPPpppppppPPPaa
aPPPpppPPPPaaa.
.aPPPPPPaaaeaa.
.aaaaaaaeaaa...
...aeaaaa......
"""
FLOAT = """
.....OOOOO....
...yyyOOOOOO..
..yyyyOOOOOOO.
.yyyOOOOOOOOOo
.yyOOOOOOOOOOo
yyOOOOOOOOOOOo
yOOOOOOOOOOOoo
OOOOOOOOOOOooo
OOOOOOOOOOooo.
.OOOOOOOoooo..
"""
SLEEVE = """
....kkkkkk
.Skkkkkkkk
SSSkkkkkk.
SSS.......
"""
WATER = """
......cccc............ccccc......
..cccccBBBccc......cccBBBBccc....
.cBBBBBBBBBBcccccccBBBBBBBBBBcc..
BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB.
..BBBBcccccBBBBBBBBBBBBccccBBBB..
.....BBBBBBBBBBBBBBBBBBBBBB......
..........BBBBBBBBBBBB...........
"""


def haenyeo():
    canvas = blank(40, 38)
    paint(canvas, BODY, 11, 24, COLORS)
    paint(canvas, RAISED, 25, 9, COLORS)
    paint(canvas, HEAD, 9, 8, COLORS)
    paint(canvas, SHELL, 24, 1, COLORS)
    paint(canvas, FLOAT, 1, 23, COLORS)
    paint(canvas, SLEEVE, 9, 25, COLORS)
    outline(canvas)
    paint(canvas, WATER, 2, 31, COLORS)
    return canvas


def draw():
    return [haenyeo()]
