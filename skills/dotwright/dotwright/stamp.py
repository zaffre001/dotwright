"""도트를 글자로 하나씩 찍는 그림(찍기). 인물, 짐승, 작은 물건에 쓴다. numpy 없이도 돌아간다.

그림은 글자 줄이고, 글자마다 색을 정한다. `.`은 빈 곳이다. 캔버스는 [줄][칸]마다 '#rrggbb' 또는 None이다.
"""
import struct
import zlib
from pathlib import Path

OUTLINE = "#2a1c30"  # 테두리와 점눈이 함께 쓰는 색


def blank(w, h):
    return [[None] * w for _ in range(h)]


def rows(art):
    return art.strip("\n").split("\n")


def paint(canvas, art, x, y, colors):
    for j, row in enumerate(rows(art)):
        for i, c in enumerate(row):
            if c != ".":
                canvas[y + j][x + i] = colors[c]


def _outside(canvas):
    """그림 밖과 이어진 빈칸들."""
    h, w = len(canvas), len(canvas[0])
    edge = [(x, y) for y in range(h) for x in range(w) if (x in (0, w - 1) or y in (0, h - 1)) and not canvas[y][x]]
    seen = set(edge)
    while edge:
        x, y = edge.pop()
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= q[0] < w and 0 <= q[1] < h and q not in seen and not canvas[q[1]][q[0]]:
                seen.add(q)
                edge.append(q)
    return seen


def outline(canvas, color=OUTLINE, holes=True):
    """칠한 도트에 닿은 빈칸에 테두리를 두른다. 색끼리 맞닿은 이음매에는 긋지 않는다.
    몸에 갇힌 틈도 검게 된다. 발가락 사이처럼 비워 둘 틈이 있으면 holes=False로 밖과 이어진 칸에만 두른다.
    holes에 색을 주면 갇힌 틈을 그 색으로 메운다. 꽃다발 속에는 그늘진 잎의 색을 준다."""
    h, w = len(canvas), len(canvas[0])
    filled = lambda x, y: 0 <= x < w and 0 <= y < h and canvas[y][x]
    edge = [(x, y) for y in range(h) for x in range(w) if not canvas[y][x]
            and (filled(x - 1, y) or filled(x + 1, y) or filled(x, y - 1) or filled(x, y + 1))]
    if holes is not True:
        outside = _outside(canvas)
        edge = [q for q in edge if q in outside]
        for x, y in [(x, y) for y in range(h) for x in range(w) if holes and not canvas[y][x] and (x, y) not in outside]:
            canvas[y][x] = holes
    for x, y in edge:
        canvas[y][x] = color


def mat(canvas, back, ground=None, level=0, pad=6):
    """찍은 그림 뒤에 단순한 배경을 깐다. back 한 면, ground를 주면 바닥 한 면을 더한다. level은 바닥이 시작하는 줄(아래에서부터)."""
    w, h = len(canvas[0]) + 2 * pad, len(canvas) + 2 * pad
    dip = (2, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 1, 2, 2)  # 바닥선도 자로 긋지 않는다
    out = [[ground if ground and y >= h - pad - level + dip[x * len(dip) // w] else back for x in range(w)] for y in range(h)]
    stamp(out, canvas, pad, pad)
    return out


def still(art, colors, edge=True, bare="", holes=True):
    """글자 그림 하나를 테두리까지 둘러 캔버스로. bare에 든 글자에는 테두리를 두르지 않는다(끈, 막대, 수염처럼 가는 선)."""
    lines = rows(art)
    canvas = blank(max(map(len, lines)) + 2, len(lines) + 2)
    paint(canvas, "\n".join("".join("." if c in bare else c for c in line) for line in lines), 1, 1, colors)
    if edge:
        outline(canvas, holes=holes)
    if bare:
        paint(canvas, "\n".join("".join(c if c in bare else "." for c in line) for line in lines), 1, 1, colors)
    return canvas


def stamp(canvas, art, x, y):
    """캔버스 위에 다른 캔버스를 얹는다."""
    for j, row in enumerate(art):
        for i, c in enumerate(row):
            if c and 0 <= y + j < len(canvas) and 0 <= x + i < len(canvas[0]):
                canvas[y + j][x + i] = c


def tilt(art, drop, flip=False):
    """글자 그림을 오른쪽이 drop 도트 내려가게 기울인다(flip이면 왼쪽). 칸을 통째로 내리므로 도트가 뭉개지지 않는다. 떨구는 고개, 기운 모자에 쓴다.
    머리만 기울이고 눈은 옮겨서 따로 놓는다. 눈까지 기울이면 깨진다. 3도트까지가 자연스럽다."""
    lines = rows(art)
    wide, n = max(map(len, lines)), abs(int(drop))
    lines = [line.ljust(wide, ".") for line in lines]
    down = [round(n * (wide - 1 - x if flip else x) / max(wide - 1, 1)) for x in range(wide)]
    if drop < 0:
        down = [n - d for d in down]
    return "\n".join("".join(lines[y - down[x]][x] if 0 <= y - down[x] < len(lines) else "." for x in range(wide)) for y in range(len(lines) + n))


def lean(art, push, fixed=0):
    """글자 그림의 위쪽을 오른쪽으로 push 도트 민다(음수면 왼쪽). 밑의 fixed 줄과 맨 아랫줄은 그대로다. 골반은 두고 어깨만 숙이는 몸, 손은 두고 어깨만 따라가는 팔에 쓴다.
    몸을 통째로 옮기면 엉덩이가 미끄러지고, 옆으로 부풀리면 자루처럼 흘러내려 보인다. 몸통 높이의 5분의 1까지가 자연스럽다."""
    lines, n = rows(art), abs(int(push))
    wide, last = max(map(len, lines)), max(len(lines) - 1 - fixed, 1)
    move = [round(n * max(1 - y / last, 0)) for y in range(len(lines))]
    if push < 0:
        move = [n - m for m in move]
    return "\n".join("." * m + line.ljust(wide, ".") + "." * (n - m) for line, m in zip(lines, move))


def stroke(canvas, points, color, width=1, tip=None):
    """휘는 선. points는 지나갈 자리 [(x, y), ...] 셋이면 가운데에서 휜다. 낚싯대, 활, 채찍, 줄에 쓴다. width에서 tip까지 가늘어진다. 끊기지 않는 한 줄이 된다.
    outline 뒤에 놓으면 테두리 없는 선이 남는다."""
    tip = width if tip is None else tip
    (ax, ay), (cx, cy) = points[0], points[-1]
    if len(points) == 3:  # 가운데 점을 지나는 부드러운 활
        (mx, my) = points[1]
        bx, by = 2 * mx - (ax + cx) / 2, 2 * my - (ay + cy) / 2
        curve = lambda t: ((1 - t) ** 2 * ax + 2 * t * (1 - t) * bx + t * t * cx, (1 - t) ** 2 * ay + 2 * t * (1 - t) * by + t * t * cy)
    else:
        legs = len(points) - 1

        def curve(t):
            k = min(int(t * legs), legs - 1)
            f, (px, py), (qx, qy) = t * legs - k, points[k], points[k + 1]
            return px + (qx - px) * f, py + (qy - py) * f
    n = int(sum(max(abs(b[0] - a[0]), abs(b[1] - a[1])) for a, b in zip(points, points[1:]))) * 4 + 4
    path = []
    for k in range(n + 1):
        x, y = curve(k / n)
        q = round(x), round(y)
        if path and q == path[-1][0]:
            continue
        if len(path) > 1 and max(abs(q[0] - path[-2][0][0]), abs(q[1] - path[-2][0][1])) == 1:
            path[-1] = q, k / n  # 꺾인 모서리에 낀 도트를 뺀다
        else:
            path.append((q, k / n))
    steep = abs(cy - ay) > abs(cx - ax)
    for (x, y), t in path:
        thick = max(round(width + (tip - width) * t), 1)
        for k in range(thick):
            i, j = (x + k, y) if steep else (x, y + k)
            if 0 <= j < len(canvas) and 0 <= i < len(canvas[0]):
                canvas[j][i] = color
    return canvas


def side_by_side(canvases, gap=0):
    """그림들을 바닥에 맞춰 옆으로 늘어놓는다."""
    canvases = [[row + [None] * gap for row in c] for c in canvases]
    height = max(map(len, canvases))
    padded = [[[None] * len(c[0])] * (height - len(c)) + c for c in canvases]
    return [sum(line, []) for line in zip(*padded)]


def black(canvas, color=OUTLINE):
    """속을 채운 실루엣. 이것만 보고도 무엇인지 알아야 한다."""
    return [[color if c else None for c in row] for row in canvas]


def pixels(canvas, flip=False):
    """(H, W, 4) uint8 배열로."""
    import numpy as np
    a = np.array([[(*bytes.fromhex(c[1:]), 255) if c else (0, 0, 0, 0) for c in row] for row in canvas], np.uint8)
    return a[:, ::-1] if flip else a


def save(path, canvas, scale=1):
    rgba = lambda c: bytes.fromhex(c[1:]) + b"\xff" if c else b"\0\0\0\0"
    lines = [b"\0" + b"".join(rgba(c) * scale for c in row) for row in canvas for _ in range(scale)]
    chunk = lambda tag, data: struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    size = struct.pack(">IIBBBBB", len(canvas[0]) * scale, len(canvas) * scale, 8, 6, 0, 0, 0)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", size) + chunk(b"IDAT", zlib.compress(b"".join(lines))) + chunk(b"IEND", b""))
