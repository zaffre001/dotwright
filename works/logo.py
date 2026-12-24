"""이름을 새긴 벽돌 위에 식구들이 올라서 있다. 데모 게임 첫 페이지의 머리 그림.

    python -m dotwright sheet logo.py
"""
from beasts import beast
from dotwright.brief import Brief
from dotwright.letters import width, write
from dotwright.stamp import OUTLINE, blank, stamp
import little_people
import moves
from postman import CAST as POSTMAN

BRIEF = Brief(
    sentence="이름 위에 식구들이 올라서서 손님을 맞는다.",
    keep=("벽돌에 새긴 이름", "키가 들쭉날쭉한 줄", "저마다 든 물건"),
    drop={"배경": "페이지의 색이 그대로 비쳐야 한다", "문구": "페이지가 말한다"},
    push="글자보다 식구들이 크다", size=(180, 60), colors=60,
)
NAME, BRICK = "DOTWRIGHT", ("#d8b48c", "#b88c68", "#84604c")


def draw():
    small = width(NAME)
    letters = blank(small + 2, 15)
    write(letters, NAME, 1, 1, "#fff4e0")
    rows = [y for y, row in enumerate(letters) if any(row)]
    letters = letters[rows[0]:rows[-1] + 1]
    people = [beast("cat"), POSTMAN.frames("idle", "down")[0], beast("sheep"), moves.pose(), little_people.granny(), beast("capybara")]
    people = [trim(p) for p in people]
    wide = sum(len(p[0]) for p in people) + 5 * 3 + 12
    tall = max(map(len, people))
    out = blank(wide, tall + len(letters) + 11)
    for y in range(tall, len(out)):  # 벽돌. 윗면은 밝고 아랫단은 짙다
        for x in range(wide):
            corner = (x in (0, wide - 1)) and y in (tall, len(out) - 1)
            edge = x in (0, wide - 1) or y in (tall, len(out) - 1)
            out[y][x] = None if corner else OUTLINE if edge else BRICK[0] if y < tall + 3 else BRICK[2] if y > len(out) - 4 else BRICK[1]
    left = (wide - len(letters[0])) // 2
    for y, row in enumerate(letters):
        for x, c in enumerate(row):
            if c:
                out[tall + 5 + y + 1][left + x] = BRICK[2]
    stamp(out, letters, left, tall + 5)
    x = 6
    for p in people:
        stamp(out, p, x, tall + 1 - len(p))
        x += len(p[0]) + 3
    return [out]


def trim(canvas):
    ys = [y for y, row in enumerate(canvas) if any(row)]
    xs = [x for row in canvas for x, c in enumerate(row) if c]
    return [row[min(xs):max(xs) + 1] for row in canvas[ys[0]:ys[-1] + 1]]
