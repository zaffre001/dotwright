"""같은 모양이 되풀이되는지 본다. 시드가 달라도 그리는 방법이 같으면 닮은 것이 나온다. 숫자가 아니라 나온 모양을 비교한다.

상자에 맞춰 줄인 뒤 윤곽과 속을 견주는 생각은 pixelcore(https://github.com/xikhar/pixelcore, MIT)에서 배웠다.
"""
from itertools import combinations
from typing import NamedTuple

import numpy as np

GRID = 16
SMALL = 60  # 이보다 작으면(도트 수) 무엇이든 비슷해 보이므로 견주지 않는다


class Twin(NamedTuple):
    outline: float  # 윤곽이 겹치는 정도
    inside: float   # 속의 명암이 같은 정도
    layer: str
    kind: str
    first: tuple   # 한가운데 (x, y)
    second: tuple


class _Look(NamedTuple):
    x: float
    y: float
    area: int
    aspect: float
    filled: np.ndarray  # 칸마다 차 있는 정도
    tone: np.ndarray    # 칸마다의 밝기. 저마다의 가장 어두운 곳이 0, 밝은 곳이 1이다


def _look(parts):
    x0, y0 = (min(getattr(shape, k) for shape, _ in parts) for k in "xy")
    x1, y1 = max(shape.x + shape.w for shape, _ in parts), max(shape.y + shape.h for shape, _ in parts)
    mask, light = np.zeros((y1 - y0, x1 - x0), bool), np.zeros((y1 - y0, x1 - x0))
    for shape, tone in parts:
        at = np.s_[shape.y - y0:shape.y - y0 + shape.h, shape.x - x0:shape.x - x0 + shape.w]
        mask[at] |= shape.mask
        light[at] = np.where(shape.mask, tone, light[at])
    if not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    y0, x0, h, w = y0 + ys.min(), x0 + xs.min(), np.ptp(ys) + 1, np.ptp(xs) + 1
    # 격자보다 작은 것도 고르게 나뉘도록 격자의 배수로 늘린 뒤 칸마다 평균을 낸다
    fine = GRID * int(np.ceil(max(w, h) / GRID) + 1)
    pick = np.ix_(ys.min() + np.arange(fine) * h // fine, xs.min() + np.arange(fine) * w // fine)
    low, high = np.percentile(light[mask], (5, 95))
    m = mask[pick]
    tone = np.clip((light[pick] - low) / max(high - low, 1e-6), 0, 1) * m
    cells = lambda a: a.reshape(GRID, fine // GRID, GRID, fine // GRID).mean(axis=(1, 3))
    filled = cells(m)
    return _Look(x0 + w / 2, y0 + h / 2, len(ys), w / h, filled, cells(tone) / np.maximum(filled, 1e-6))


def likeness(a, b):
    """두 덩어리가 닮은 정도 (윤곽, 속). 1이면 같다. 좌우로 뒤집은 것도 같은 것으로 본다."""
    best = (0.0, 0.0)
    for turn in (1, -1):
        filled, tone = b.filled[:, ::turn], b.tone[:, ::turn]
        outline = np.minimum(a.filled, filled).sum() / np.maximum(a.filled, filled).sum() * min(a.aspect / b.aspect, b.aspect / a.aspect) ** 0.5
        both = np.minimum(a.filled, filled)
        inside = 1 - (np.abs(a.tone - tone) * both).sum() / max(both.sum(), 1e-6)
        best = max(best, (outline, inside), key=sum)
    return best


def groups(scene):
    """(레이어, 종류) -> [Twin]. 한 화면에 함께 보일 수 있는 것끼리만 견준다."""
    found = {}
    for layer in scene.layers:
        kinds = {}
        for kind, parts in layer.things:
            look = _look(parts)
            if look and look.area >= SMALL:
                kinds.setdefault(kind, []).append(look)
        for kind, looks in kinds.items():
            for a, b in combinations(looks, 2):
                away = abs(a.x - b.x)
                if (min(away, layer.width - away) if layer.wrap else away) < scene.view:
                    found.setdefault((layer.name, kind), []).append(Twin(*likeness(a, b), layer.name, kind, (int(a.x), int(a.y)), (int(b.x), int(b.y))))
    return found


COPY = 0.88   # 윤곽과 속이 모두 이만큼 같으면 베낀 것으로 보인다
SAME = 0.78   # 여럿의 윤곽이 보통 이만큼 겹치면 한 가지 모양만 있는 것으로 보인다


def check(scene):
    """닮은 것을 사람이 읽을 문장으로. 고칠 것이 없으면 빈 목록이다."""
    said = []
    for (layer, kind), pairs in groups(scene).items():
        middle = float(np.median([p.outline for p in pairs]))
        if len(pairs) >= 3 and middle >= SAME:
            said.append(f"{layer}의 {kind}: 윤곽이 보통 {middle:.2f}만큼 겹친다. 그리는 방법이 한 가지 모양만 낸다")
        said += [f"{layer}의 {kind}: {p.first}와 {p.second}가 닮았다 (윤곽 {p.outline:.2f}, 속 {p.inside:.2f})" for p in pairs if min(p.outline, p.inside) >= COPY]
    return said
