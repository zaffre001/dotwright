"""도트 그림이나 게임 화면을 읽는다. 사람이 이미 줄여 놓은 그림이므로, 무엇을 얼마나 줄였는지를 재서 새 그림이 그 규칙을 따르게 한다.

키워진 화면이면 원래 도트의 크기로 되돌리고, 색, 재질마다의 단계, 조각의 크기, 테두리, 빛의 쪽을 숫자로 내놓는다.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import reference
from .color import hexa, rgb, to_linear, to_oklab, to_srgb
from .mold import _dark, _way
from .palette import build, snap
from .stamp import pixels

NOISY = 600  # 색이 이보다 많으면 압축으로 색이 번진 그림이다


def _edges(lab, axis):
    """이웃한 도트가 달라지는 정도를 줄마다 모은 것."""
    step = np.linalg.norm(np.diff(lab, axis=axis), axis=-1)
    return np.minimum(step, 0.12).sum(1 - axis)


def grid(image, scale=None):
    """도트 하나가 몇 칸으로 키워졌는가. (배율, x 어긋남, y 어긋남, 확신 0~1). 키우지 않은 그림이면 배율이 1이다. scale을 주면 그 배율로 어긋남만 찾는다."""
    lab = to_oklab(to_linear(image[..., :3] / 255))
    lines = [_edges(lab, 1), _edges(lab, 0)]
    if min(map(len, lines)) < 8 or min(e.sum() for e in lines) < 1e-6:
        return 1.0, 0, 0, 0.0
    found, given = [], scale
    top = min(24, min(image.shape[:2]) / 8)
    for scale in [float(scale)] if scale else sorted({*np.round(np.arange(1.5, top, 0.01), 2), *range(2, int(top) + 1)}):
        score, offs = 1.0, []
        for e in lines:
            best = (-1, 0)
            for off in np.arange(0, scale, max(scale / 12, 0.5) if scale != int(scale) else 1):
                at = np.rint(off + np.arange(int((len(e) - off) / scale) + 1) * scale).astype(int) - 1
                at = at[(at >= 0) & (at < len(e))]
                share, luck = e[at].sum() / e.sum(), len(at) / len(e)
                best = max(best, ((share - luck) / (1 - luck), float(off)))
            score, offs = min(score, best[0]), [*offs, best[1]]
        found.append((score, scale, *offs))
    best = max(found)[0]
    if best < 0.3 and not given:
        return 1.0, 0, 0, max(best, 0.0)
    whole = [f for f in found if f[1] == int(f[1]) and f[0] > best * 0.75]  # 배율이 3이면 1.5로도 맞는다. 정수로 맞는 것 가운데 가장 큰 것이 참이다
    if whole:
        score, scale, x, y = max(whole, key=lambda f: f[1])
    else:
        top = max((f for f in found if f[0] > best * 0.93), key=lambda f: f[1])[1]
        score, scale, x, y = max(f for f in found if abs(f[1] - top) < 0.06)
    clear = []
    for e, off in zip(lines, (x, y)):  # 확신: 칸의 경계가 칸 안보다 얼마나 또렷한가
        at = np.rint(off + np.arange(int((len(e) - off) / scale) + 1) * scale).astype(int) - 1
        on = np.zeros(len(e), bool)
        on[at[(at >= 0) & (at < len(e))]] = True
        clear.append(1 - e[~on].mean() / max(e[on].mean(), 1e-9))
    sure = float(np.clip(min(clear), 0, 1))
    if not (given or whole) and sure < 0.6:  # 키우지 않은 그림에서도 소수 배율은 우연히 반쯤 맞는다
        return 1.0, 0, 0, 1 - sure
    return float(scale), x, y, sure


def _calm(image):
    """압축으로 번진 색을 96색으로 모은다. 색이 적은 그림은 그대로 둔다."""
    on = image[..., 3] > 127
    if len(np.unique(image[on][:, :3], axis=0)) <= NOISY:
        return image
    out, flat = image.copy(), to_linear(image[..., :3] / 255)
    table = build(flat[on], 96)
    out[..., :3] = np.rint(to_srgb(table)[snap(flat, table)] * 255)
    return out


def native(image, scale=None):
    """원래 도트의 크기로 되돌린 그림과 (배율, 확신). 칸의 한가운데만 읽으므로 압축에 번진 가장자리가 섞이지 않는다."""
    scale, x, y, sure = grid(image, scale)
    if scale == 1:
        return image, 1.0, sure
    h, w = image.shape[:2]
    middle = lambda off, size: (off + (np.arange(int(round((size - off) / scale))) + 0.5) * scale)
    pull = max(int(scale / 5), 0)
    rows, cols = (np.clip(np.floor(middle(*v)).astype(int), 0, v[1] - 1) for v in ((y, h), (x, w)))
    out = np.median([image[np.clip(rows + j, 0, h - 1)][:, np.clip(cols + i, 0, w - 1)] for j in (-pull, 0, pull) for i in (-pull, 0, pull)], axis=0)
    return out.astype(np.uint8), scale, sure


def _names(image):
    """(색 (N, 3) uint8, 도트마다의 번호, 색마다의 도트 수). 투명한 곳은 -1이다."""
    on = image[..., 3] > 127
    flat = image[on][:, :3]
    names, index, count = np.unique(flat, axis=0, return_inverse=True, return_counts=True)
    out = np.full(on.shape, -1)
    out[on] = index.ravel()
    return names, out, count


def _hex(color):
    return "#" + bytes(int(v) for v in color).hex()


def families(names, count):
    """색을 재질처럼 묶는다. [(어두운 색부터 (색들), 비율)]. 색상이 이웃한 것끼리 한 줄이 된다."""
    lab, share = to_oklab(to_linear(names / 255)), count / count.sum()
    rich, turn = np.hypot(lab[:, 1], lab[:, 2]), np.arctan2(lab[:, 2], lab[:, 1])
    groups = []
    for k in np.argsort(-share):
        for g in groups:
            other = g[0]
            grey = rich[k] < 0.025 and rich[other] < 0.025
            near = abs((turn[k] - turn[other] + np.pi) % (2 * np.pi) - np.pi) < 0.42
            if grey or near and min(rich[k], rich[other]) >= 0.025:
                g.append(k)
                break
        else:
            groups.append([k])
    return [([_hex(names[k]) for k in sorted(g, key=lambda k: lab[k, 0])], float(share[g].sum())) for g in sorted(groups, key=lambda g: -share[g].sum())]


def _inside(who):
    pad = np.pad(who, 1)
    return who & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]


def subject(part):
    """잘라 낸 자리에서 테두리가 둘러싼 것. 둘레보다 어두운 선에 막힐 때까지 밖에서 들어온다. 닫힌 테두리가 없으면 배경과 다른 색으로 찾는다."""
    lab = to_oklab(to_linear(part[..., :3] / 255))
    light = np.pad(lab[..., 0], 1, mode="edge")
    near = np.max([light[1 + j:light.shape[0] - 1 + j, 1 + i:light.shape[1] - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1)], axis=0)
    line = lab[..., 0] < near - 0.1
    names, n = reference.label(~line)
    edge = np.unique(np.concatenate([names[0], names[-1], names[:, 0], names[:, -1]]))
    held = ~np.isin(names, edge[edge > 0]) | line
    names, n = reference.label(held)
    if n:
        size = np.bincount(names.ravel(), minlength=n + 1)[1:]
        best = names == size.argmax() + 1
        solid = _near(_inside(best)) & best  # 밖으로 뻗은 배경의 선은 떼어 낸다
        if solid.mean() > 0.12:
            return solid
    return reference.subject(lab, step=0.02, hue=0.03)


def _near(who):
    pad = np.pad(who, 1)
    return who | pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]


def border(image, who):
    """그림의 바깥 한 도트를 어떻게 맺었는가. ("검은 한 색" | "재질의 짙은 색" | "없음", 으뜸 색)"""
    light = to_oklab(to_linear(image[..., :3] / 255))[..., 0]
    edge = who & ~_inside(who)
    edge &= np.pad(np.ones(np.array(who.shape) - 2, bool), 1)  # 화면에 잘린 쪽은 테두리가 아니다
    body = np.where(who, light, np.nan)
    line, lined = [], 0
    for y, x in zip(*np.nonzero(edge)):
        top = np.nanmax(body[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3])
        for r in (0, 1, 2):  # 바깥 두 도트 안에 둘레보다 짙은 선이 있는가. 가까운 것부터 본다
            a, b = max(y - r, 0), max(x - r, 0)
            near = body[a:y + r + 1, b:x + r + 1]
            j, i = np.unravel_index(np.nanargmin(near), near.shape)
            if top - near[j, i] > 0.13:
                lined += 1
                line.append(tuple(int(v) for v in image[a + j, b + i, :3]))
                break
    if edge.sum() < 8 or lined < edge.sum() * 0.6:
        return "없음", None
    names, count = np.unique(np.array(line), axis=0, return_counts=True)
    lab = to_oklab(to_linear(names / 255))
    black = lab[:, 0] < 0.34
    lines = lab[:, 0] < np.nanmedian(body)  # 몸의 가운데 밝기보다 밝은 것은 선이 아니라 빛에 밀린 몸이다
    if count[black].sum() > count[lines].sum() * 0.5:  # 압축에 갈린 검정들은 한 색이다. 빛 받는 쪽에는 두르지 않은 그림도 있어 반만 넘어도 된다
        return "한 색", _hex(names[np.where(black, count, 0).argmax()])
    near = np.linalg.norm(lab - lab[count.argmax()], axis=1) < 0.02
    return ("한 색" if count[near].sum() / count.sum() > 0.6 else "재질의 짙은 색"), _hex(names[count.argmax()])


def measure(image, who=None):
    """그림의 규칙. {colors, crumbs, dither, families, edge, light, size}"""
    names, index, count = _names(image)
    around = [np.pad(index, 1, constant_values=-2)[1 + j:index.shape[0] + 1 + j, 1 + i:index.shape[1] + 1 + i] for j, i in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1))]
    on = index >= 0
    alone = on & np.all([a != index for a in around[:4]], axis=0)
    lost = alone & np.all([a != index for a in around[4:]], axis=0)  # 테두리의 계단은 모서리로 이어져 있다
    facts = dict(names=names, count=count, colors=len(names), alone=float(lost.sum() / max(on.sum(), 1)),
                 dither=float((alone & (around[4] == index) & (around[5] == index)).sum() / max(on.sum(), 1)), families=families(names, count))
    if who is not None and who.any():
        ys, xs = np.nonzero(who)
        light = to_oklab(to_linear(image[..., :3] / 255))[..., 0]
        core = _inside(who)
        ys2, xs2 = np.nonzero(core)
        lean = (0.0, 0.0)
        if len(ys2) > 20:
            v = light[core] - light[core].mean()
            lean = tuple(float((v * (p - p.mean())).mean() / (v.std() * p.std() + 1e-9)) for p in (xs2, ys2))
        facts.update(size=(int(np.ptp(xs)) + 1, int(np.ptp(ys)) + 1), edge=border(image, who), lean=lean, own=len(np.unique(image[who][:, :3], axis=0)))
    return facts


def side(lean):
    x, y = lean
    parts = [("왼쪽" if x < 0 else "오른쪽") if abs(x) > 0.12 else "", ("위" if y < 0 else "아래") if abs(y) > 0.12 else ""]
    return " ".join(p for p in parts if p) or "뚜렷하지 않음"


def study(image, box=None, scale=None):
    """(원래 크기 그림, 배율, 대상 마스크, 문장들). box를 주면 그 안의 인물이나 물건 하나를 따로 잰다. box는 0~1이다."""
    raw, scale, sure = native(image, scale)
    small = _calm(raw)
    h, w = small.shape[:2]
    lines = [f"보이는 크기 {image.shape[1]}x{image.shape[0]} → 원래 도트 {w}x{h} (도트 하나가 {scale:g}칸, 확신 {sure:.0%})" if scale != 1 else f"키우지 않은 그림입니다. {w}x{h}"]
    lab = to_oklab(to_linear(small[..., :3] / 255))
    flat = (np.linalg.norm(np.diff(lab, axis=1), axis=-1) < 0.012).mean()
    facts = measure(small)
    if scale == 1 and (flat < 0.3 or facts["colors"] >= 90 and flat < 0.6):
        lines.append("  도트 그림이 아닌 것 같습니다(옆 도트와 같은 색인 곳이 적습니다). 사진이나 그림이면 photo를 쓰세요.")
    lines.append(f"색 {facts['colors']}개, 홀로 뜬 도트 {facts['alone']:.1%}, 디더 {facts['dither']:.1%}")
    lines.append("재질처럼 묶은 색 (어두운 색부터, 넓은 순서)")
    for colors, share in facts["families"][:8]:
        few = colors if len(colors) <= 7 else [colors[round(i * (len(colors) - 1) / 6)] for i in range(7)]
        lines.append(f"  {share:4.0%}  {len(colors)}단계  {' '.join(few)}")
    who = None
    if box or image[..., 3].min() < 128:
        who = small[..., 3] > 127 if image[..., 3].min() < 128 else np.zeros((h, w), bool)
        if box:
            x0, y0, x1, y1 = (int(round(v * n)) for v, n in zip(box, (w, h, w, h)))
            part = small[y0:y1, x0:x1]
            inside = part[..., 3] > 127 if image[..., 3].min() < 128 else subject(part)
            who = np.zeros((h, w), bool)
            who[y0:y1, x0:x1] = inside
        one = measure(small, who)
        if "size" in one:
            kind, color = one["edge"]
            lines.append(f"고른 자리: {one['size'][0]}x{one['size'][1]}도트, 색 {one['own']}개, 테두리 {kind}{f' {color}' if color else ''}, 밝은 쪽 {side(one['lean'])}")
    return raw, scale, who, lines


@lru_cache(maxsize=8)
def _read(path):
    return native(reference.load(path))[0]


def colors(path):
    """참고 그림의 색 전부. Scene(palette=colors(경로))로 주면 배경이 그 색만 쓴다."""
    return tuple(_hex(c) for c in _names(_calm(_read(str(path))))[0])


def into(canvas, palette):
    """찍은 그림의 색을 참고 그림의 색 가운데 가장 가까운 것으로 바꾼다."""
    table = to_oklab(to_linear(np.array([list(bytes.fromhex(c[1:])) for c in palette]) / 255))
    swap = {}
    for c in {c for row in canvas for c in row if c}:
        swap[c] = palette[int(np.linalg.norm(table - to_oklab(to_linear(np.array(list(bytes.fromhex(c[1:]))) / 255)), axis=1).argmin())]
    return [[swap.get(c) for c in row] for row in canvas]


def check(canvas, path, box=None):
    """새로 찍은 그림이 참고 그림의 규칙을 벗어난 곳을 문장으로."""
    image = _calm(_read(str(path)))
    names = _names(image)[0]
    table, found = to_oklab(to_linear(names / 255)), []
    art = pixels(canvas)
    on = art[..., 3] > 0
    own, count = np.unique(art[on][:, :3], axis=0, return_counts=True)
    far = []
    for c, n in zip(own, count):
        gap = np.linalg.norm(table - to_oklab(to_linear(c / 255)), axis=1)
        if gap.min() > 0.045:
            far.append(f"{_hex(c)}({n}도트) → {_hex(names[gap.argmin()])}")
    if far:
        found.append(f"참고 그림에 없는 색이 {len(far)}개입니다. style.into(canvas, style.colors(경로))로 한꺼번에 바꾸거나 하나씩 고르세요: {', '.join(far[:6])}")
    whole, mine = measure(image), measure(art, on)
    if mine["alone"] > whole["alone"] * 2 + 0.02:
        found.append(f"홀로 뜬 도트가 {mine['alone']:.1%}로 참고 그림({whole['alone']:.1%})보다 많습니다.")
    if box:
        _, _, who, _ = study(image, box)
        one = measure(image, who) if who is not None and who.any() else {}
        if "edge" in one:
            if one["edge"][0] != mine["edge"][0]:
                found.append(f"테두리가 다릅니다. 참고 그림은 {one['edge'][0]}, 새 그림은 {mine['edge'][0]}입니다.")
            if mine["own"] > one["own"] * 1.6 + 2:
                found.append(f"색이 {mine['own']}개로 고른 자리({one['own']}개)보다 많습니다.")
            a, b = mine["lean"], one["lean"]
            if a[0] * b[0] < 0 and min(abs(a[0]), abs(b[0])) > 0.2:
                found.append(f"빛이 반대쪽에서 옵니다. 참고 그림은 {side(b)}, 새 그림은 {side(a)}이 밝습니다.")
    return found


def trace(canvas, palette=(), light=None, amount=0.6):
    """재질의 짙은 색으로 바깥 테두리를 두른다. 참고 그림의 테두리가 "재질의 짙은 색"일 때 outline 대신 쓴다. palette를 주면 그 그림의 색에서 고른다.
    light는 빛이 있는 쪽 (오른쪽, 아래)이다. 주면 그쪽 가장자리에는 두르지 않는다. amount가 작을수록 짙다."""
    h, w = len(canvas), len(canvas[0])
    ink, table = {}, {c: to_oklab(rgb(c)) for c in palette}

    def dark(c):
        if c not in ink:
            lab = to_oklab(rgb(c))
            want = np.array(_dark(*lab, lab[0] * amount, _way("#8088d0")))
            ink[c] = min(table, key=lambda k: np.linalg.norm(table[k] - want)) if table else hexa(want)
        return ink[c]
    out, before = [row[:] for row in canvas], canvas
    for y in range(h):
        for x in range(w):
            if before[y][x]:
                continue
            near = [(i, j) for i, j in ((0, 1), (0, -1), (1, 0), (-1, 0)) if 0 <= y + j < h and 0 <= x + i < w and before[y + j][x + i]]
            if near and not (light and sum(-i * light[0] - j * light[1] for i, j in near) > 0.3 * max(abs(light[0]), abs(light[1]))):
                out[y][x] = dark(before[y + near[0][1]][x + near[0][0]])
    return out


def rimless(canvas):
    """바깥 테두리에만 쓴 색들. 화면을 따라 두른 테두리의 계단을 조각으로 세지 않게 한다."""
    art = pixels(canvas)
    who = art[..., 3] > 0
    edge = who & ~_inside(who)
    names, count = np.unique(art[who][:, :3], axis=0, return_counts=True)
    return [_hex(c) for c, n in zip(names, count) if (edge & (art[..., :3] == c).all(-1)).sum() > n * 0.6]


def place(canvas, path, x, y, front=None):
    """참고 화면의 (x, y)에 발밑 한가운데가 오게 놓아 본 그림 (H, W, 3). 원래 도트의 자리다.
    front는 화면에서 새것보다 앞에 있는 물건을 두른 네모 (x0, y0, x1, y1)들이다. 그 물건이 새것을 가린다."""
    image = _read(str(path))
    out, art = image[..., :3].copy(), pixels(canvas)
    h, w = art.shape[:2]
    for j, i in zip(*np.nonzero(art[..., 3])):
        if 0 <= y - h + j < out.shape[0] and 0 <= x - w // 2 + i < out.shape[1]:
            out[y - h + j, x - w // 2 + i] = art[j, i, :3]
    for x0, y0, x1, y1 in [front] if front and np.ndim(front) == 1 else front or ():
        who = subject(_calm(image)[y0:y1, x0:x1])
        out[y0:y1, x0:x1][who] = image[y0:y1, x0:x1][who][:, :3]
    return out


def close_up(placed, canvas, x, y, margin=14, wide=960):
    """놓은 자리의 둘레만 크게."""
    h, w = len(canvas), len(canvas[0])
    part = placed[max(y - h - margin, 0):y + margin, max(x - w // 2 - margin, 0):x + w // 2 + margin]
    grow = max(wide // max(part.shape[:2]), 1)
    return np.repeat(np.repeat(part, grow, 0), grow, 1)


def swatches(names, count, height, wide=12):
    """색을 재질 묶음대로 늘어놓은 판 (height, 폭, 3)."""
    rows = families(names, count)[:10]
    out = np.full((height, wide * 8, 3), 240, np.uint8)
    tall = max(height // max(len(rows), 1), 1)
    for r, (colors_, _) in enumerate(rows):
        few = colors_ if len(colors_) <= 8 else [colors_[round(i * (len(colors_) - 1) / 7)] for i in range(8)]
        for i, c in enumerate(few):
            out[r * tall:(r + 1) * tall, i * wide:(i + 1) * wide] = tuple(bytes.fromhex(c[1:]))
    return out
