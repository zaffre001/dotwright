"""찍기의 첫 화면. 베껴서 BRIEF부터 고친다.

    python -m dotwright sheet figure.py --out out
"""
from dotwright.brief import Brief
from dotwright.stamp import OUTLINE, blank, outline, paint

BRIEF = Brief(
    sentence="병아리가 제 몸만 한 이파리를 물고 간다.",
    keep=("공 같은 몸", "부리에 문 큰 잎"),
    drop={"깃털": "이 크기에서는 얼룩이 된다", "발가락": "막대 두 개로 읽힌다"},
    push="잎이 몸만큼 크다",
    size=(26, 18), colors=8,
)
FACE = ("#f79c8c",)  # 작아도 되는 색
COLORS = {"y": "#ffd860", "Y": "#fff0a0", "d": "#e8a83c", "e": OUTLINE, "b": "#f79c8c", "o": "#f07830", "l": "#58a848", "L": "#94d060"}
CHICK = """
....yyyyyy...
..yyYYyyyyy..
.yyYYyyyyeyo.
yyyyyyyyyeyoo
dyyyyyyybbyy.
yyyyyyyyyyyy.
.yydddyyyyyy.
.ddyyydyyyyd.
..ddyyyyydd..
....dddd.....
....o..o.....
...oo.oo.....
"""
LEAF = """
.......LLL
....LLLLLl
..LLLLLlll
.LLLLllLl.
LLLllLLLl.
lllLLLLl..
.lLLLll...
..lll.....
"""


def draw():
    """후보를 여럿 돌려주면 나란히 놓고 볼 수 있다."""
    canvas = blank(26, 16)
    paint(canvas, LEAF, 14, 1, COLORS)
    paint(canvas, CHICK, 2, 3, COLORS)
    outline(canvas)
    return [canvas]
