"""그림을 넘기기 전에 기계가 볼 수 있는 잘못을 찾는다. 예쁜지는 못 본다. 걸린 자리는 확대해서 직접 본다.

손으로 찍지 않고 도형으로 때운 자리(매끈한 타원, 네모), 자로 접은 듯한 대칭, 떨어진 도트, 많은 색을 센다.
"""
import numpy as np

from .color import to_linear, to_oklab
from .mold import _eyes
from .stamp import OUTLINE, black, blank, pixels, stamp

ROUND, BOXY, MIRROR, TONES, CRUMBS = 0.93, 0.95, 0.97, 20, 40  # 모범 그림(검사와 짐승 여덟)이 모두 지나가는 선


def _parts(mask, corners=False):
    """상하좌우로 이어진 덩어리들. corners면 모서리로 닿은 것도 잇는다."""
    steps = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if corners else [])
    left, out = {(int(y), int(x)) for y, x in zip(*np.nonzero(mask))}, []
    while left:
        edge, part = [left.pop()], []
        while edge:
            y, x = edge.pop()
            part.append((y, x))
            for q in ((y + j, x + i) for j, i in steps):
                if q in left:
                    left.remove(q)
                    edge.append(q)
        out.append(np.array(part))
    return out


def _fit(part):
    """덩어리가 꽉 찬 타원, 네모와 얼마나 겹치는가 (0~1)."""
    (y0, x0), (y1, x1) = part.min(0), part.max(0)
    h, w = y1 - y0 + 1, x1 - x0 + 1
    m = np.zeros((h, w), bool)
    m[part[:, 0] - y0, part[:, 1] - x0] = True
    ys, xs = np.mgrid[0:h, 0:w]
    disc = ((ys + 0.5 - h / 2) / (h / 2)) ** 2 + ((xs + 0.5 - w / 2) / (w / 2)) ** 2 <= 1
    return (m & disc).sum() / (m | disc).sum(), m.mean(), h, w


def mirror(canvas):
    """좌우로 접었을 때 겹치는 정도. 가장 잘 접히는 자리를 찾는다."""
    solid = np.pad(pixels(canvas)[..., 3] > 0, ((0, 0), (4, 4)))
    fold = solid[:, ::-1]
    return max((solid & np.roll(fold, k, 1)).sum() / (solid | np.roll(fold, k, 1)).sum() for k in range(-4, 5))


def loose(canvas, least=30):
    """몸에서 떨어진 덩어리들 [(x, y, 폭, 높이)]. 검은 테두리로만 닿은 것은 떨어진 것으로 친다.
    머리와 어깨 사이에 테두리만 있으면 이어져 보이지 않고 머리가 떠 있는 것으로 보인다."""
    a = canvas if isinstance(canvas, np.ndarray) else pixels(canvas)
    fill = (a[..., 3] > 0) & ~(a[..., :3] == tuple(bytes.fromhex(OUTLINE[1:]))).all(-1)
    parts = sorted(_parts(fill), key=len, reverse=True)
    return [(int(p[:, 1].min()), int(p[:, 0].min()), int(np.ptp(p[:, 1])) + 1, int(np.ptp(p[:, 0])) + 1) for p in parts[1:] if len(p) >= least]


def faces(canvas):
    """점눈으로 찾은 얼굴들 [(왼쪽, 위, 오른쪽, 아래)]. 두 눈의 둘레를 이마와 턱까지 넓힌 네모다. 옆얼굴이면 눈 하나로 찾고, 세로로 달린 단추는 눈으로 세지 않는다."""
    a = canvas if isinstance(canvas, np.ndarray) else pixels(canvas)
    solid = a[..., 3] > 0
    eyes = _eyes(solid & (a[..., :3] == tuple(bytes.fromhex(OUTLINE[1:]))).all(-1), solid)
    at = sorted(((p[:, 1].min(), p[:, 0].min(), p[:, 1].max() + 1, p[:, 0].max() + 1) for p in _parts(eyes, corners=True) if len(p) > 1), key=lambda b: b[1])
    pairs = [(p, q) for n, p in enumerate(at) for q in at[n + 1:] if abs(p[1] - q[1]) <= 2 and 2 < abs(p[0] - q[0]) <= max(a.shape[1] * 0.6, 12)]
    out = []
    for group in pairs or [at[:1]] * bool(at):
        x0, y0, x1, y1 = min(b[0] for b in group), min(b[1] for b in group), max(b[2] for b in group), max(b[3] for b in group)
        wide = max(x1 - x0, 6)
        box = tuple(int(v) for v in (x0 - wide * 0.3, y0 - wide * 0.35, x1 + wide * 0.3 + 1, y1 + wide * 0.6 + 1))
        if not any(box[0] < o[2] and o[0] < box[2] and box[1] < o[3] and o[1] < box[3] for o in out):  # 겹치면 위의 것이 얼굴이다
            out.append(box)
    return out


def spread(image):
    """밝기가 어디에 모였는지. (가장자리, 가운데, 어두운 곳의 넓이, 밝은 곳의 넓이). 밝기는 0~1이다."""
    tone = to_oklab(to_linear(np.asarray(image)[..., :3] / 255.0))[..., 0]
    h, w = tone.shape
    rim = np.ones((h, w), bool)
    m = max(h // 13, 1)
    rim[m:-m, m:-m] = False
    return float(tone[rim].mean()), float(tone[h // 3:2 * h // 3, w // 4:3 * w // 4].mean()), float((tone < 0.35).mean()), float((tone > 0.8).mean())


def gaze(canvas, head, target):
    """점눈이 보아야 할 곳을 보는가. head는 머리의 (x, y, 폭, 높이), target은 보는 곳의 (x, y)로 그림 밖이어도 된다.
    점눈에는 눈동자가 없다. 보는 쪽은 눈이 얼굴의 어디에 놓였는지로만 읽힌다."""
    a = pixels(canvas)
    clear = np.pad(a[..., 3] == 0, 1, constant_values=True)
    open_air = clear[:-2, 1:-1] | clear[2:, 1:-1] | clear[1:-1, :-2] | clear[1:-1, 2:]
    dark = (a[..., 3] > 0) & (a[..., :3] == tuple(bytes.fromhex(OUTLINE[1:]))).all(-1)
    x, y, w, h = head
    free = np.zeros(dark.shape, bool)
    for p in _parts(dark):
        free[p[:, 0], p[:, 1]] = not open_air[p[:, 0], p[:, 1]].any() and len(p) <= 16
    eyes = [p for p in _parts(free, corners=True) if x <= p[:, 1].mean() < x + w and y <= p[:, 0].mean() < y + h]
    if not eyes:
        return ["머리에서 눈을 못 찾았습니다. 뒷모습이 아니면 눈이 윤곽선이나 머리카락에 붙었는지 보세요."]
    found = []
    size = [(int(np.ptp(p[:, 1])) + 1, int(np.ptp(p[:, 0])) + 1, len(p)) for p in eyes]
    if all(ew >= 3 and (eh == 1 or n < ew * eh * 0.75) for ew, eh, n in size):
        found.append("눈이 감겨 있어 아무 데도 보지 않습니다. 보는 사람이면 점 둘로 뜨게 하세요.")
    middle = np.concatenate(eyes).mean(0)
    side, down = (middle[1] + 0.5 - x - w / 2) / w, (middle[0] + 0.5 - y - h / 2) / h
    tx, ty = target[0] - x - w / 2, target[1] - y - h / 2
    turn = np.sign(tx)
    if abs(tx) > abs(ty) * 0.5 and side * turn < 0.12:
        found.append(f"정면을 보고 있습니다. 두 눈을 {'오른쪽' if turn > 0 else '왼쪽'}으로 {int(np.ceil((0.16 - side * turn) * w))}도트 옮기고, 볼과 수염도 함께 옮기세요.")
    if ty > abs(tx) * 0.5 and down < 0.1:
        found.append(f"아래를 보아야 하는데 눈이 높습니다. {int(np.ceil((0.14 - down) * h))}도트 내리고 이마를 넓히세요.")
    if ty < -abs(tx) * 0.5 and down > 0.02:
        found.append(f"위를 보아야 하는데 눈이 낮습니다. {int(np.ceil((down + 0.02) * h))}도트 올리세요.")
    return found


def bare(scene, cast=()):
    """벽마다 아무것도 없는 가장 넓은 네모 [(벽의 이름, 화면에서의 비율, 그 벽에서의 비율, (x, y, 폭, 높이))]. 넓은 것부터.
    벽을 가로질러 이어지는 색(벽지의 띠, 판자, 몰딩)은 빈 것으로 치고, 걸린 것과 앞에 선 것은 찬 것으로 친다. cast는 세운 인물의 (그림, x, y)다."""
    out, (h, w) = [], (scene.height, scene.view)
    for layer in scene.layers if scene.rays else ():
        side, flat = layer.side[:, :w], np.round(layer.albedo[:, :w] * 255).astype(int)
        there = np.isnan(layer.hit[:, :w, 0]) & layer.mask[:, :w] & (np.abs(layer.turned[:, :w, 2]) < 0.1) & ((layer.turned[:, :w] ** 2).sum(-1) > 0.5)
        for name in np.unique(side[there]):
            wall = there & (side == name)
            if wall.mean() < 0.04:
                continue
            across = np.nonzero(wall.any(0))[0]
            wide = across.max() - across.min() + 1
            if wide < 20:  # 화면 끝에 조금 걸친 벽은 비어도 된다
                continue
            plain = np.zeros(wall.shape, bool)
            for color in np.unique(flat[wall], axis=0):
                on = wall & (flat == color).all(-1)
                xs = np.nonzero(on.any(0))[0]
                if xs.max() - xs.min() + 1 > wide * 0.7 and on.sum() > wall.sum() * 0.02:
                    plain |= on
            for art, x, y in cast:
                ah, aw = np.shape(art)[:2]
                plain[max(y - ah, 0):max(y, 0), max(x - aw // 2, 0):max(x + aw // 2, 0)] = False
            share, box = hole(~plain)
            n = layer.turned[:, :w][wall][0]
            out.append(("왼벽" if n[0] > 0.5 else "오른벽" if n[0] < -0.5 else "뒷벽", share, share / wall.mean(), box))
    return sorted(out, key=lambda b: -b[1])


def hole(busy):
    """아무것도 없는 가장 큰 네모의 넓이 (0~1)와 그 자리 (x, y, w, h). 네 도트 칸으로 재고, 칸에 무엇이든 있으면 찬 것으로 친다."""
    rows, cols = busy.shape[0] // 4, busy.shape[1] // 4
    small = busy[:rows * 4, :cols * 4].reshape(rows, 4, cols, 4).any((1, 3))
    h, w = small.shape
    run, best = np.zeros(w, int), (0, (0, 0, 0, 0))
    for y in range(h):
        run = np.where(small[y], 0, run + 1)
        for x in range(w):
            low = run[x]
            for k in range(x, w):
                low = min(low, run[k])
                if not low:
                    break
                if low * (k - x + 1) > best[0]:
                    best = low * (k - x + 1), (x * 4, int(y - low + 1) * 4, (k - x + 1) * 4, int(low) * 4)
    return best[0] / small.size, best[1]


def look(canvas, face=(), whole=True, apart=0):
    """찍은 그림에서 의심스러운 곳을 문장으로 준다. face는 작아도 되는 색(눈, 볼)이다. apart는 일부러 떼어 놓은 덩어리의 수다."""
    a, found, crumbs, alone = pixels(canvas), [], [], []
    solid = a[..., 3] > 0
    colors = {c for row in canvas for c in row if c}
    if len(colors) > TONES:
        found.append(f"색이 {len(colors)}개입니다. 재질마다 두세 개로 줄이세요.")
    islands = loose(canvas)
    if len(islands) > apart:
        found.append("몸과 검은 테두리로만 닿았거나 떨어진 덩어리가 있습니다. 머리면 목이 끊긴 것입니다. 일부러 뗀 것이면 파일에 APART = 개수를 적으세요: " + ", ".join(f"({x}, {y}) {w}x{h}" for x, y, w, h in islands[:4]))
    if whole:
        disc, box, h, w = _fit(max(_parts(solid), key=len))
        if disc > ROUND:
            found.append(f"윤곽이 매끈한 타원입니다({disc:.0%}). 눌리거나 튀어나온 곳을 만드세요.")
        if box > BOXY:
            found.append(f"윤곽이 네모입니다({box:.0%}).")
        if mirror(canvas) > MIRROR:
            found.append(f"윤곽이 좌우로 똑같습니다({mirror(canvas):.0%}). 고개, 팔, 무게를 한쪽으로 옮기세요.")
    for color in sorted(colors):
        mask = (a[..., :3] == tuple(bytes.fromhex(color[1:]))).all(-1) & solid
        for part in _parts(mask):
            y, x = part.min(0)
            if len(part) < 4 and color != OUTLINE and color not in face:
                crumbs.append(f"({x}, {y}) {color}")
                around = {canvas[j][i] for p, q in part for j, i in ((p + 1, q), (p - 1, q), (p, q + 1), (p, q - 1)) if 0 <= j < len(canvas) and 0 <= i < len(canvas[0])} - {color}
                alone += crumbs[-1:] if len(around) == 1 else []  # 한 색 속에 홀로 뜬 점. 꽃잎처럼 여러 색이 맞물린 조각보다 먼저 치운다
            elif len(part) >= 40:
                disc, box, h, w = _fit(part)
                if disc > ROUND and min(h, w) > 4:  # 널빤지처럼 가는 것은 타원으로 재면 늘 걸린다
                    found.append(f"({x}, {y}) {color}: {w}x{h} 면이 매끈한 타원입니다({disc:.0%}).")
                elif box > BOXY:
                    found.append(f"({x}, {y}) {color}: {w}x{h} 면이 네모입니다({box:.0%}).")
    if len(crumbs) > CRUMBS:
        found.append(f"네 도트가 안 되는 조각이 {len(crumbs)}개이고 그중 한 색 속에 홀로 뜬 것이 {len(alone)}개입니다. 홀로 뜬 것부터 옆 면에 합치고, 대각선으로만 이어진 결은 위아래나 옆으로 맞닿게 다시 찍으세요: {', '.join((alone or crumbs)[:12])} …")
    return found


def compare(canvases, scale=6, gap=3, back="#5c7c74"):
    """후보를 한 장에. 위는 원래 크기, 가운데는 확대, 아래는 실루엣. (H, W, 3) 배열."""
    grow = lambda c, s: [[p for p in row for _ in range(s)] for row in c for _ in range(s)]
    high, wide = max(map(len, canvases)), [len(c[0]) for c in canvases]
    sheet = blank(sum(wide) * scale + gap * scale * (len(wide) + 1), high * (1 + scale + scale // 2) + gap * scale * 4)
    x = gap * scale
    for c, w in zip(canvases, wide):
        down = high - len(c)
        y = gap * scale
        stamp(sheet, c, x, y + down)
        y += high + gap * scale
        stamp(sheet, grow(c, scale), x, y + down * scale)
        y += high * scale + gap * scale
        stamp(sheet, grow(black(c), scale // 2), x, y + down * (scale // 2))
        x += (w + gap) * scale
    a = pixels(sheet)
    a[a[..., 3] == 0] = (*bytes.fromhex(back[1:]), 255)
    return a[..., :3]
