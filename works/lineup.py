"""그림체 셋, 사람 다섯. 줄마다 그림체가 하나이고 칸마다 같은 사람이다. 줄 안에서 누구 하나 튀지 않으면 그림체가 지켜진 것이다.

    python -m dotwright sheet lineup.py

검사와 우체부가 표본이고(점눈 꼬마는 소방관까지), 나머지는 저장된 그림체의 지시서만 받은 다른 에이전트가 그렸다. 요리사 모자 둘은 나중에 높였다.
"""
from dotwright.brief import Brief
from dotwright.stamp import blank, stamp
import firefighter
import little_people
import moves
import pocket_people
import tall_people
from postman import CAST as POSTMAN

BRIEF = Brief(
    sentence="다섯 사람이 세 번 태어났는데 줄마다 한 식구다.",
    keep=("줄마다 하나뿐인 비율과 선", "칸마다 같은 직업", "발을 맞춘 바닥줄"),
    drop={"이름표": "그림만으로 누군지 읽혀야 한다", "배경의 무늬": "그림체를 견주는 데 방해가 된다"},
    push="세 줄의 키를 실제 크기 그대로 두어 비율의 차이를 드러낸다", size=(272, 152), colors=80,
)
BACK, FLOOR = (("#a8d4bc", "#8cbca4"), ("#e8dcc8", "#d0bea4"), ("#c4cc90", "#a8b478")), 5
CELL, HIGH = 54, (46, 46, 34)


def cast():
    return ([moves.pose(), POSTMAN.frames("idle", "down")[0], firefighter.CAST.frames("idle", "down")[0], *little_people.draw()], tall_people.draw(), pocket_people.draw())


def middle(canvas):
    """발이 놓인 가운데 칸. 든 물건이 길어도 몸이 칸의 한가운데 선다."""
    low = max(y for y, row in enumerate(canvas) if any(row))
    xs = [x for row in canvas[low - 2:low + 1] for x, c in enumerate(row) if c]
    return (min(xs) + max(xs)) // 2, low


def draw():
    out = blank(5 * CELL, sum(HIGH))
    top = 0
    for (back, floor), high, people in zip(BACK, HIGH, cast()):
        for y in range(high):
            for x in range(5 * CELL):
                out[top + y][x] = floor if y >= high - FLOOR - 3 else back
        for k, one in enumerate(people):
            x, low = middle(one)
            stamp(out, one, k * CELL + CELL // 2 - x, top + high - FLOOR - 1 - low)
        top += high
    return [out]
