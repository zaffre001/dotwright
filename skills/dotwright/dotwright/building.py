"""짓는 것. 넓은 면에 무늬를 채워 오려 내지 않고, 돌과 나무를 하나씩 놓는다. 그래서 끝에서 잘린 조각이 나오지 않는다."""
import numpy as np

from .material import Material, bevel
from .noise import hash2
from .shape import ellipse, polygon, rect


def _shade(material, k, row, seed, odd):
    """대부분은 같은 색이고, 몇 개만 한 단계 밝거나 어둡다."""
    luck = float(hash2(k, row, seed))
    step = 1 / (len(material.ramp) - 1)
    return material.shifted(step if luck > 1 - odd / 2 else -step if luck < odd / 2 else 0)


def courses(layer, x, base, width, rows, material, block=(9, 6), z=4.0, seed=0, odd=0.35, top=1.0):
    """바닥에서부터 rows줄을 쌓은 돌벽. 한 줄은 온전한 돌로, 다음 줄은 양 끝에 반 장을 놓아 줄눈을 어긋나게 한다.

    width에 맞게 돌의 폭을 조금 바꾼다. top은 맨 윗줄에 남은 돌의 비율로, 무너진 벽에 쓴다.
    """
    w, h = block
    count = max(int(round(width / w)), 1)
    for row in range(rows):
        at = np.arange(count + 1) if row % 2 == 0 else np.concatenate([[0], np.arange(count) + 0.5, [count]])
        edges = np.rint(x + at * width / count).astype(int)
        if row == rows - 1:
            edges = edges[:int(np.ceil((len(edges) - 1) * top)) + 1]
        y = base - (row + 1) * h
        layer.paint(rect(x, y, edges[-1] - x, h), material.shifted(-0.25), z=z - 0.6)  # 줄눈
        for k, (a, b) in enumerate(zip(edges, edges[1:])):
            layer.paint(rect(a, y, b - a - (b != edges[-1]), h - 1), _shade(material, k, row, seed, odd), z=z, form=bevel(1, 0.6), seed=seed + 31 * row + k)


def arch(layer, cx, cy, inner, outer, start, stop, count, material, z=5.0, seed=0, odd=0.3):
    """쐐기돌을 부챗살로 놓은 아치. 각도는 오른쪽이 0, 위가 90이다. 한쪽 끝에서부터 온전한 돌만 놓는다."""
    at = lambda t, r: (cx + np.cos(t) * r, cy - np.sin(t) * r)
    edges = np.radians(np.linspace(start, stop, count + 1))
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        layer.paint(polygon(at(a, inner), at(a, outer), at(b, outer), at(b, inner)), material.shifted(-0.25), z=z - 0.6)
        gap = 0.7 / outer * np.sign(b - a)
        layer.paint(polygon(at(a + gap, inner), at(a + gap, outer), at(b - gap, outer), at(b - gap, inner)), _shade(material, k, 0, seed, odd), z=z, form=bevel(1, 0.6), seed=seed + k)


def logs(layer, x, base, width, rows, material, end, log=6, reach=4, z=6.0, seed=0, odd=0.3):
    """통나무를 눕혀 쌓은 벽. 모서리에서 옆벽의 통나무와 반 칸씩 어긋나게 맞물리므로, 그 마구리가 모서리마다 한 줄로 보인다.

    reach는 맞물린 자리 밖으로 나온 길이, end는 마구리의 재질이다.
    """
    for row in range(rows):
        y = base - (row + 1) * log
        luck = lambda k: int(round(float(hash2(row, k, seed)) * 2 - 1))  # 통나무마다 길이가 조금씩 다르다
        left, right = x - reach + luck(1), x + width + reach + luck(2)
        tone = np.zeros((log, right - left))
        tone[0], tone[-1] = 1, -2  # 등은 빛을 받고, 아래 통나무와 만나는 골은 어둡다
        paint = _shade(material, row, 0, seed, odd)
        layer.paint(rect(left, y, right - left, log), Material(paint.ramp, lambda u, v, s, p: (tone, tone * 0), paint.base), z=z, form=bevel(1, 0.6), seed=seed + row)
    for corner in (x + log / 2, x + width - log / 2):
        for row in range(1, rows):
            cy = base - row * log
            layer.paint(ellipse(corner, cy, log / 2, log / 2), material.shifted(-0.35), z=z + 1)  # 나무껍질
            layer.paint(ellipse(corner, cy, log / 2 - 1, log / 2 - 1), end, z=z + 1)


def shakes(layer, middle, eave, rows, count, material, width=(120, 108), tall=6, z=16.0, seed=0, odd=0.24):
    """너와지붕. 쪼갠 나무 널을 아랫줄부터 겹쳐 얹는다. 맞배지붕이라 모든 줄의 장수가 같다.

    width는 (처마, 용마루)의 폭으로, 먼 쪽이 조금 좁아 보인다. 한 줄 걸러 반 장으로 시작해서 위아래의 틈이 겹치지 않는다. 양 끝은 박공널로 덮는다.
    """
    for row in range(rows):
        y = eave - (row + 1) * tall
        across = width[0] + (width[1] - width[0]) * (row + 0.5) / rows
        at = np.arange(count + 1) if row % 2 == 0 else np.concatenate([[0], np.arange(count) + 0.5, [count]])
        edges = np.rint(middle - across / 2 + at * across / count).astype(int)
        layer.paint(rect(edges[0], y, edges[-1] - edges[0], tall), material.shifted(-0.4), z=z - 2 - row * 0.25)
        for k, (a, b) in enumerate(zip(edges, edges[1:])):
            long = tall + int(hash2(k, row, seed + 1) > 0.55)  # 널의 길이가 고르지 않아 아랫단이 들쭉날쭉하다
            paint = _shade(material, k, row, seed, odd)
            tone, lip = np.zeros((long, b - a)), np.linspace(0, 1.7, long)[:, None] * np.ones(b - a)
            if b - a > 5 and hash2(k, row, seed + 2) > 0.72:  # 쪼갠 결
                tone[1:long - 2, 1 + int(hash2(k, row, seed + 3) * (b - a - 3))] = -1
            layer.paint(rect(a, y, b - a, long), Material(paint.ramp, lambda u, v, s, p: (tone, lip), paint.base), z=z - row * 0.25)
            if b != edges[-1]:
                layer.paint(rect(b - 1, y, 1, tall - 1), material.shifted(-0.3), z=z - row * 0.25, keep=True)  # 널 사이의 틈
