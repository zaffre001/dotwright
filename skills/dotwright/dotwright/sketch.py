"""스케치를 글자 그림의 초안으로 옮긴다. 스케치는 사람이 이미 줄여 놓은 그림이다. 비율과 과장을 고치지 않고 그대로 지킨다.

종이의 얼룩과 그늘을 걷어 내고, 선을 한 도트로 가늘게 하고, 선이 둘러싼 자리마다 글자 하나를 준다.
"""
import numpy as np

from .color import luminance, to_oklab, to_srgb
from .reference import fit, flat, label, resize
from .stamp import OUTLINE

CELL = 8  # 도트 하나를 이만큼의 칸으로 나눠 선을 다룬다
LETTERS = "ABCDFGHIJKLMNOPQRSTUVWXYZ"  # E는 선(e)과 헷갈려서 뺀다


def _grow(a, times=1):
    for k in range(times):  # 상하좌우와 여덟 방향을 번갈아 넓혀야 둥글게 자란다
        p = np.pad(a, 1)
        a = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        if k % 2:
            a = a | p[:-2, :-2] | p[2:, 2:] | p[:-2, 2:] | p[2:, :-2]
    return a


def _shrink(a, times=1):
    return ~_grow(~np.pad(a, times), times)[times:-times, times:-times] if times else a


def _thin(a):
    """굵기를 한 칸으로. 이어진 것은 끊지 않는다(장-쑨)."""
    a = np.pad(a, 1)
    while True:
        before = a.copy()
        for turn in (0, 1):
            n = [np.roll(a, s, (0, 1)) for s in ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]  # 위에서부터 시계 방향
            around = sum(k.astype(int) for k in n)
            turns = sum((~n[k] & n[(k + 1) % 8]).astype(int) for k in range(8))
            up, right, down, left = n[0], n[2], n[4], n[6]
            free = ~(up & right & down) & ~(right & down & left) if turn == 0 else ~(up & right & left) & ~(up & down & left)
            a = a & ~((around >= 2) & (around <= 6) & (turns == 1) & free)
        if (a == before).all():
            return a[1:-1, 1:-1]


def ink(image, side=640):
    """(선이 있는 자리, 종이를 뺀 진하기). 종이의 그늘은 둘레의 밝은 값으로 나눠 없앤다. 어두운 종이에 밝은 선이면 뒤집는다."""
    h, w = image.shape[:2]
    color = np.clip(resize(flat(image), *fit(w, h, min(side, max(w, h)))), 0, 1)
    light = to_srgb(luminance(color))
    if np.median(light) < 0.4:
        light = 1 - light
    h, w = light.shape
    k = max(max(h, w) // 24, 1)  # 선보다 훨씬 큰 칸
    coarse = np.array([[np.percentile(light[y:y + k, x:x + k], 85) for x in range(0, w, k)] for y in range(0, h, k)])
    for _ in range(2):  # 진하게 칠한 칸은 둘레의 종이를 빌린다
        p = np.pad(coarse, 1, mode="edge")
        around = np.max([p[1 + a:p.shape[0] - 1 + a, 1 + b:p.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)
        coarse = np.where(coarse < around * 0.88, around, coarse)  # 조금 어두운 것은 종이에 진 그늘이다
    ys, xs = (np.clip((np.arange(n) + 0.5) / k - 0.5, 0, m - 1) for n, m in zip((h, w), coarse.shape))
    y0, x0 = ys.astype(int), xs.astype(int)
    y1, x1 = np.minimum(y0 + 1, coarse.shape[0] - 1), np.minimum(x0 + 1, coarse.shape[1] - 1)
    fy, fx = (ys - y0)[:, None], xs - x0
    paper = (coarse[y0][:, x0] * (1 - fx) + coarse[y0][:, x1] * fx) * (1 - fy) + (coarse[y1][:, x0] * (1 - fx) + coarse[y1][:, x1] * fx) * fy
    dark = np.clip(1 - light / np.maximum(paper, 0.05), 0, 1)
    count, edge = np.histogram(dark, 128, (0, 1))
    middle, total = (edge[1:] + edge[:-1]) / 2, count.cumsum()
    mass = (count * middle).cumsum()
    between = (mass[-1] * total / total[-1] - mass) ** 2 / np.maximum(total * (total[-1] - total), 1)  # 오츠: 종이와 선이 가장 잘 갈리는 값
    cut = dark > middle[between.argmax()]
    page, pen = dark[~cut].mean(), dark[cut].mean() if cut.any() else 1
    on = dark > max(page + 0.3 * (pen - page), 0.08)  # 흐린 연필도 남도록 종이 쪽에 가깝게 자른다
    names, _ = label(_grow(on))
    size = np.bincount(names[on], minlength=names.max() + 1)
    press = np.bincount(names[on], dark[on], names.max() + 1) / np.maximum(size, 1)
    real = (size >= max(size.max() * 0.004, 12)) | (size >= 8) & (press > 0.7 * pen)  # 작아도 펜만큼 진하면 티끌이 아니라 눈이다
    return on & real[names], dark, color


def draft(image, dots=40, close=1.0):
    """스케치를 도트로. close는 끊긴 선을 이어 줄 거리(도트)다.

    돌려주는 것: 글자 그림(줄 목록), 색표, 보고서 문장들, 바깥까지 채운 윤곽 마스크, 잘라 낸 스케치.
    글자 A, B, C…는 선이 둘러싼 자리(넓은 순서), e는 안쪽에 남긴 선, l은 밖으로 홀로 뻗은 선(끈, 더듬이, 막대)이다. 맨 바깥 선은 outline()이 다시 그으므로 넣지 않는다.
    """
    on, dark, color = ink(image)
    if not on.any():
        raise ValueError("선을 찾지 못했습니다. 더 진하게 찍은 그림이 필요합니다.")
    ys, xs = np.nonzero(on)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop, tint, part = on[y0:y1, x0:x1].astype(float), color[y0:y1, x0:x1], dark[y0:y1, x0:x1]
    w, h = fit(x1 - x0, y1 - y0, dots)
    big = np.pad(resize(crop, w * CELL, h * CELL) > 0.35, 2 * CELL)  # 도트 하나가 CELL칸인 넓은 판
    line = _thin(big)
    run = big.sum() / max(line.sum(), 1)  # 선의 평균 굵기(칸)
    heavy = _shrink(big, int(np.ceil(run * 0.75)) + 1)
    heavy = _grow(heavy, int(np.ceil(run * 0.75)) + 1) & big  # 칠해 버린 자리. 점눈이나 검은 코

    reach = max(int(round(close * CELL / 2)), 1)
    wall = _shrink(_grow(big, reach), reach) | line
    rooms, count = label(~wall)
    outside = rooms == rooms[0, 0]
    shape = lambda a: a.reshape(a.shape[0] // CELL, CELL, a.shape[1] // CELL, CELL).swapaxes(1, 2).reshape(a.shape[0] // CELL, a.shape[1] // CELL, -1)
    cells, thick, stroke = shape(rooms), shape(heavy).mean(-1) > 0.5, shape(line).sum(-1)
    H, W = thick.shape
    names, blobs = label(big)
    for k in range(1, blobs + 1):  # 점으로 찍은 눈은 아무리 작아도 한 도트로 남긴다
        py, px = np.nonzero(names == k)
        a, b = (np.ptp(px) + 1) / CELL, (np.ptp(py) + 1) / CELL
        if max(a, b) <= 3 and len(px) > 0.5 * a * b * CELL ** 2:
            a, b = max(round(a), 1), max(round(b), 1)
            x, y = int(round(px.mean() / CELL - a / 2 + 0.06)), int(round(py.mean() / CELL - b / 2 + 0.06))
            thick[y:y + b, x:x + a] = True
    size = np.bincount(rooms.ravel(), minlength=count + 1)
    size[0] = 0
    kept = [k for k in np.argsort(-size) if size[k] >= 4 * CELL ** 2 and k != rooms[0, 0]]
    lost = int(((size > CELL ** 2 // 2) & (size < 4 * CELL ** 2)).sum())
    votes = np.stack([(cells == k).sum(-1) for k in (rooms[0, 0], *kept)])
    room = np.where(votes.max(0) > 0, votes.argmax(0), -1)  # 0은 바깥
    for _ in range(4):  # 선이 다 덮은 도트는 이웃한 자리에 붙인다
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            near = np.roll(room, (dy, dx), (0, 1))
            room = np.where((room < 0) & (near >= 0), near, room)
    # 안쪽 선은 두 자리를 가르는 선과, 한 자리 안에 그은 선으로 나뉜다. 가르는 선은 색이 바뀌는 것으로 충분하다
    thin = _thin(stroke > CELL * 0.45)
    pad = np.pad(room, 1, constant_values=0)
    seen = np.stack([pad[1 + a:H + 1 + a, 1 + b:W + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    border = (seen.max(0) != seen.min(0))
    inner = (thin & ~border & (room > 0)) | (thick & (room >= 0))
    art = np.full((H, W), ".", object)
    for k in range(1, len(kept) + 1):
        art[room == k] = LETTERS[k - 1] if k <= len(LETTERS) else LETTERS[-1]
    loose = thin & (room == 0) & ~(np.stack([np.roll(room > 0, s, (0, 1)) for s in ((0, 1), (0, -1), (1, 0), (-1, 0), (0, 0))]).any(0))
    art[loose] = "l"  # 테두리가 양옆에 붙으므로 검게 두면 세 배로 굵어진다
    art[inner] = "e"

    ys, xs = np.nonzero(art != ".")
    top, left = ys.min(), xs.min()
    rows = ["".join(r[left:xs.max() + 1]) for r in art[top:ys.max() + 1]]
    lines = [f"스케치에서 잘라 낸 자리는 폭:높이 = {(x1 - x0) / (y1 - y0):.2f}:1 → {w}x{h}도트. 아래 자리는 ART의 (칸, 줄)이고 0부터 센다"]
    colors = {"e": OUTLINE, "l": "#c8a070"}
    where = lambda m: tuple(int(v) for v in (np.nonzero(m.any(0))[0][0] - left, np.nonzero(m.any(1))[0][0] - top, np.ptp(np.nonzero(m.any(0))[0]) + 1, np.ptp(np.nonzero(m.any(1))[0]) + 1))
    whole = max((art != ".").sum(), 1)
    wide = resize(tint, w, h)
    for k in range(1, min(len(kept), len(LETTERS)) + 1):
        m = art == LETTERS[k - 1]
        if not m.any():
            continue
        x, y, a, b = where(m)
        inside = m[2:2 + h, 2:2 + w]
        shade = np.median(wide[inside], axis=0) if inside.any() else np.ones(3)
        soft = np.linalg.norm(to_oklab(shade)[1:]) > 0.03  # 색연필로 칠한 자리면 그 색을 쓴다
        colors[LETTERS[k - 1]] = "#%02x%02x%02x" % (tuple(np.rint(to_srgb(shade) * 255).astype(int)) if soft else (232 - 14 * (k * 5 % 9),) * 3)
        lines.append(f"  {LETTERS[k - 1]}  {m.sum() / whole:4.0%}  ({x}, {y})부터 {a}x{b}{'  칠한 색 ' + colors[LETTERS[k - 1]] if soft else ''}")
    if loose.any():
        lines.append("  l  밖으로 홀로 뻗은 선. 한 도트 굵기다. 무엇인지 보고 색을 정한다")
    if thick.any():
        names, n = label(thick)
        spots = [where(names == k) for k in range(1, n + 1)]
        lines.append("  진하게 칠한 곳(그린 사람이 힘준 자리): " + ", ".join(f"({x}, {y}) {a}x{b}" for x, y, a, b in spots[:8]))
    names, count = label(_grow(inner))
    marks = [where((names == k) & inner) for k in range(1, count + 1)]
    marks = [m for m in marks if max(m[2:]) <= 5]
    if marks:
        lines.append("  작은 표시(눈, 입일 수 있다): " + ", ".join(f"({x}, {y}) {a}x{b}" for x, y, a, b in marks[:8]) + ". 이 크기에서는 모양이 뭉개지니 스케치를 보고 다시 찍으세요.")
    if lost:
        lines.append(f"  이 크기에서는 사라지는 작은 자리가 {lost}개입니다. 뜻이 있으면 --dots를 키우거나 손으로 찍으세요.")
    if (room > 0).mean() < 0.12:
        lines.append("  둘러싸인 자리가 거의 없습니다. 선이 끊겼으면 --close를 2쯤으로 올리세요.")
    photo = np.rint(to_srgb(tint) * 255).astype(np.uint8)
    return rows, colors, lines, photo


def match(canvas, rows):
    """그린 그림의 윤곽이 스케치의 윤곽과 겹치는 정도(0~1). 두세 도트 밀린 것은 봐준다."""
    a = np.array([[c is not None for c in row] for row in canvas])
    b = np.array([[c != "." for c in row] for row in rows])
    b = _grow(np.pad(b, 1))  # outline()이 두르는 한 도트
    h, w = max(a.shape[0], b.shape[0]) + 6, max(a.shape[1], b.shape[1]) + 6
    sit = lambda m: np.pad(m, ((h - m.shape[0] - 3, 3), ((w - m.shape[1]) // 2, w - m.shape[1] - (w - m.shape[1]) // 2)))
    a, b = sit(a), sit(b)
    return max((a & np.roll(b, s, (0, 1))).sum() / (a | np.roll(b, s, (0, 1))).sum() for s in ((y, x) for y in range(-3, 4) for x in range(-3, 4)))
