"""화면에 얹는 창, 대화, 하트, 가방, 단추. 색과 테두리는 인물과 같은 규칙을 따른다. 얼굴과 물건 그림은 부르는 쪽이 준다."""
from .letters import HIGH, width, write
from .stamp import OUTLINE, blank, outline, paint, stamp, still

INK = OUTLINE
PAPER = {"face": "#f8ecd2", "light": "#fffaf0", "dark": "#d9b98c"}  # 종이 창
WOOD = {"face": "#8a5636", "light": "#b87a4a", "dark": "#5a3426"}   # 나무 단추와 이름표
NIGHT = {"face": "#3a3558", "light": "#5a5688", "dark": "#2b2748"}  # 가방 칸
HEART_COLORS = {"R": "#e84a50", "p": "#ffb0a8", "w": "#ffffff"}
HEART = """
.RR.RR.
RppRRRR
RpRRRRR
.RRRRR.
..RRR..
...R...
"""


def panel(w, h, tone=PAPER):
    """모서리를 두 도트 깎은 판. 위는 빛을 받고 아래는 그늘진다."""
    canvas = blank(w, h)
    for y in range(h):
        for x in range(w):
            side = min(x, w - 1 - x) + min(y, h - 1 - y)
            if side < 2:
                continue
            edge = min(x, w - 1 - x, y, h - 1 - y)
            canvas[y][x] = INK if edge == 0 or side == 2 else tone["light"] if y == 1 or side == 3 and y < h // 2 else tone["dark"] if y >= h - 3 or side == 3 else tone["face"]
    return canvas


def tag(text, tone=WOOD, ink="#fff4d8"):
    """이름표나 단추."""
    canvas = panel(width(text) + 12, HIGH + 8, tone)
    write(canvas, text, 6, 4, ink)
    return canvas


def dialog(w, face, name, text, more=True):
    """이름표가 창 위에 걸린 대화 창. face는 18x18 얼굴 그림이고, text는 두 줄까지다."""
    canvas = blank(w, 58)
    stamp(canvas, panel(w, 44), 0, 14)
    stamp(canvas, panel(26, 26, NIGHT), 7, 23)
    stamp(canvas, face, 11, 27)
    stamp(canvas, tag(name), 34, 0)
    write(canvas, text, 40, 24, INK)
    if more:  # 다음으로 넘기는 표시
        paint(canvas, "RRRRR\n.RRR.\n..R..", w - 13, 49, {"R": "#c93a44"})
    return canvas


def hearts(now, most):
    """하트 하나가 체력 둘이다."""
    canvas = blank(9 * most + 1, 8)
    for k in range(most):
        full = still(HEART, HEART_COLORS)
        if now < 2 * k + 2:
            full = [[c if c in (None, OUTLINE) or i < 5 and now > 2 * k else "#5a4a60" for i, c in enumerate(row)] for row in full]
        stamp(canvas, full, 9 * k, 0)
    return canvas


def bag(items, picked=0, across=4):
    """items는 (13x13 그림, 개수) 목록이다. 빈칸은 None."""
    down = (len(items) + across - 1) // across
    canvas = panel(across * 21 + 11, down * 21 + 11 + 14, PAPER)
    write(canvas, "가방", 8, 4, INK)
    for k, item in enumerate(items):
        x, y = 6 + k % across * 21, 19 + k // across * 21
        stamp(canvas, panel(20, 20, NIGHT), x, y)
        if item:
            stamp(canvas, item[0], x + 3, y + 3)
            if item[1] > 1:
                digits = blank(width(str(item[1])) + 2, HIGH)
                write(digits, str(item[1]), 1, 0, "#ffffff")
                outline(digits)
                stamp(canvas, digits, x + 19 - len(digits[0]), y + 8)
        if k == picked:  # 고른 칸은 모서리 네 개만 표시한다
            for cx, cy, dx, dy in ((x - 1, y - 1, 1, 1), (x + 20, y - 1, -1, 1), (x - 1, y + 20, 1, -1), (x + 20, y + 20, -1, -1)):
                for i in range(5):
                    canvas[cy][cx + dx * i] = canvas[cy + dy * i][cx] = "#ffb43c"
    return canvas
