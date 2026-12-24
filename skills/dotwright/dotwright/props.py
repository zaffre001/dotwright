"""자주 쓰는 자연물. 도형과 재질을 여러 번 겹쳐 칠하는 조합일 뿐, 새로운 기능은 없다."""
from dataclasses import replace
from functools import wraps

import numpy as np

from .material import Material, cylinder, plain
from .noise import fbm, hash2, value_noise
from .palette import tidy
from .rays import Ball
from .shape import Shape, ellipse, limb, polygon, rect


def _rng(seed, *key):
    return np.random.default_rng([int(seed), *map(int, key)])


def _one(draw):
    """한 번 부를 때마다 한 덩어리로 기록한다. (Layer.thing)"""
    @wraps(draw)
    def run(layer, *args, **options):
        with layer.thing(draw.__name__):
            return draw(layer, *args, **options)
    return run


# ---- 뭉치: 면으로 그리는 자연물 ---------------------------------------------------------------------------------------
# 빛은 큰 덩어리에서 한 번만 정하고, 작은 뭉치 하나는 한 가지 색으로만 칠한다. 어두운 뭉치부터 겹치면 같은 색끼리 합쳐져
# 큰 면이 되고, 면의 경계만 구름처럼 몽글몽글해진다.

def _facing(sun, nx, ny):
    """공의 표면에서 가운데로부터 (nx, ny)만큼 떨어진 자리가 해를 향하는 정도. 위쪽은 하늘빛을 받아 조금 더 밝다."""
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    return (nx * sun[0] + ny * sun[1] + nz * sun[2] - 0.28 * ny) / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-9)


def _stamp(x0, y0, w, h, cx, cy, r, tone, front):
    """도트마다 맨 위에 찍힌 뭉치의 번호, 빈 곳은 -1. 뒤에 있는 것, 어두운 것부터 찍는다."""
    top = np.full((h, w), -1)
    for i in np.lexsort((cy, tone, front)):
        k = int(np.ceil(r[i])) + 1
        ix, iy = int(np.floor(cx[i])) - x0, int(np.floor(cy[i])) - y0
        area = np.s_[max(iy - k, 0):max(iy + k + 1, 0), max(ix - k, 0):max(ix + k + 1, 0)]
        ys, xs = np.mgrid[:h, :w][(slice(None), *area)]
        top[area][(xs + x0 + 0.5 - cx[i]) ** 2 + ((ys + y0 + 0.5 - cy[i]) * 1.12) ** 2 <= r[i] ** 2] = i
    return top


def patches(layer, field, box, material, clump=(3, 5), cuts=(0.3, 0.66, 0.98), z=4.0, lift=None, seed=0, wind=None):
    """field(x, y)가 주는 밝기를 뭉치로 묶어 면으로 칠한다. field는 그리지 않을 곳에서 NaN을 준다.

    box는 (왼쪽, 위, 오른쪽, 아래), clump는 뭉치의 반지름 범위, cuts는 면을 나누는 밝기다. 재질의 base는 가장 어두운 면의 색이다.
    lift(x, y)는 그 자리의 뭉치가 앞으로 나온 거리다.
    """
    rng = _rng(seed, 1)
    x0, y0, x1, y1 = (int(np.floor(v)) for v in box)
    step = sum(clump) * 0.4
    gx, gy = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step * 0.86))
    gx = gx + (np.arange(len(gx))[:, None] % 2) * step * 0.5
    cx, cy = ((g + rng.uniform(-0.3, 0.3, g.shape) * step).ravel() for g in (gx, gy))
    r, v = rng.uniform(*clump, len(cx)), field(cx, cy)
    seen = ~np.isnan(v)
    cx, cy, r, tone = cx[seen], cy[seen], r[seen], np.digitize(v[seen], cuts)
    if not len(cx):
        return
    pad = int(np.ceil(clump[1])) + 6
    x0, y0, w, h = x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
    front = lift(cx, cy) if lift else np.zeros(len(cx))
    # 끝에 -1번(빈 곳)의 값을 붙여 두면 번호로 바로 꺼낼 수 있다.
    tones, fronts = np.append(tone, -1), np.append(front, 0.0)
    top = _stamp(x0, y0, w, h, cx + (wind(cx) if wind else 0), cy, r, tone, front)
    level, high = tones[top], fronts[top]
    body = level >= 0
    rows, cols = np.nonzero(body.any(axis=1))[0], np.nonzero(body.any(axis=0))[0]
    cut = np.s_[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    level = np.maximum(level[cut], 0).astype(float)
    shape = Shape(int(x0 + cols[0]), int(y0 + rows[0]), body[cut])
    height = high[cut]
    for left in range(0, shape.w, layer.width):  # 이어지는 레이어에는 폭보다 넓은 도형을 한 번에 칠할 수 없다
        part = np.s_[:, left:left + layer.width]
        layer.paint(Shape(shape.x + left, shape.y, shape.mask[part]),
                    replace(material, pattern=lambda u, v, s, p: (level[part], height[part])), z=z, seed=seed, plane=True)


def heap(shape, big, small):
    """도형을 겹치는 공으로 채운다. 가운데는 크고 가장자리로 갈수록 작다. (x, y, 반지름)을 뒤에서 앞 순서로 준다."""
    inner = np.pad(shape.mask, 1)
    core = inner[1:-1, 1:-1] & inner[:-2, 1:-1] & inner[2:, 1:-1] & inner[1:-1, :-2] & inner[1:-1, 2:]
    ey, ex = np.nonzero(shape.mask & ~core)
    ys, xs = np.nonzero(shape.mask)
    depth = np.sqrt(((ys[:, None] - ey) ** 2 + (xs[:, None] - ex) ** 2).min(axis=1)) + 1
    free, balls = np.ones(len(ys), bool), []
    while free.any():
        k = int(np.where(free, np.minimum(depth, big) + 0.02 * hash2(xs, ys, 5), -1).argmax())
        if depth[k] < small * 0.55:
            break
        r = float(np.clip(depth[k] * 1.08, small, big))
        balls.append((shape.x + xs[k], shape.y + ys[k], r))
        free &= np.hypot(xs - xs[k], ys - ys[k]) > r * 0.84
    return sorted(balls, key=lambda b: b[1] + b[2] * 0.35)


@_one
def foliage(layer, balls, material, z=6.0, whole=0.32, gap=0.5, seed=0, **options):
    """구름처럼 부푼 잎 덩어리. balls는 (x, y, 반지름)이고 뒤에서 앞 순서다. 도형에서 만들려면 heap()을 쓴다.
    네 번째 값을 주면 그 공이 앞으로 나온 거리다. 앞의 덩어리가 뒤의 덩어리와 가지에 그림자를 드리운다.

    whole은 나무 전체의 볼륨을 섞는 정도, gap은 앞 덩어리의 둘레가 뒤를 가려 어두워지는 정도다. 나머지는 patches()와 같다.
    """
    balls = np.asarray(balls, float)
    size = balls[:, 2:3]
    lo, hi = (balls[:, :2] - size).min(axis=0), (balls[:, :2] + size).max(axis=0)
    sun = layer.light.toward

    def field(x, y):
        v = np.full(x.shape, np.nan)
        for bx, by, r in balls[:, :3]:
            nx, ny = (x - bx) / r, (y - by) / (r * 0.92)
            d = nx * nx + ny * ny
            v = np.where(d <= 1, _facing(sun, nx, ny), v - gap * np.clip((1.45 - d) / 0.45, 0, 1))
        return v * (1 - whole) + whole * _facing(sun, *((p - (a + b) / 2) / ((b - a) / 2) for p, a, b in zip((x, y), lo, hi)))

    def lift(x, y):
        out = np.zeros(x.shape)
        for bx, by, r, forward in balls:
            out = np.where(((x - bx) / r) ** 2 + ((y - by) / (r * 0.92)) ** 2 <= 1, forward, out)
        return out

    patches(layer, field, (*lo, *hi), material, z=z, seed=seed, lift=lift if balls.shape[1] > 3 else None, **options)


def stem(start, end, bow, thick, sway=np.zeros_like, bump=np.ones_like):
    """휘면서 가늘어지는 줄기나 가지. bow는 휘는 쪽의 점, thick은 (밑동, 끝)의 반지름이다. sway(t)만큼 옆으로 흔들리고, 굵기에는 bump(t)를 곱한다."""
    t = np.linspace(0, 1, 9)
    xs, ys = ((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(start, bow, end))
    dx, dy = end[0] - start[0], end[1] - start[1]
    side = sway(t) * np.sin(np.pi * t)  # 양 끝은 제자리에 둔다
    xs, ys = xs - dy * side, ys + dx * side
    r = np.maximum((thick[0] + (thick[1] - thick[0]) * t) * bump(t), 0.7)
    parts = [limb(xs[k], ys[k], xs[k + 1], ys[k + 1], r[k], r[k + 1]) for k in range(len(t) - 1)]
    shape = parts[0]
    for part in parts[1:]:
        shape = shape | part
    return shape


@_one
def tree(layer, x, base, height, spread, leaf, shade, trunk, girth=5, seed=0, wind=None, clump=(2.7, 4.5)):
    """활엽수. seed마다 다른 나무가 자라고, 좌우에 짝이 없다.

    가지의 수와 나오는 순서는 시드로 섞는다. 길이, 굵기, 휘어짐은 이어지는 노이즈에서 얻으므로 이웃한 가지끼리 비슷하게 자라서,
    한쪽이 무성하고 다른 쪽이 성긴 나무가 된다. 뒤쪽 잎, 가지, 앞쪽 잎 덩어리를 차례로 겹쳐서 틈으로 속이 보인다.
    """
    luck = lambda k, what: float(hash2(k, what, seed * 131 + 7))  # 하나하나 따로 정해지는 0~1
    drift = lambda u, what: np.clip((fbm(np.asarray(u, float) + 40, what * 9.7, seed * 131 + what, 3) - 0.5) * 2.6, -1, 1)  # 이어지는 -1~1

    lean = float(drift(0.3, 1))
    fork = (x + spread * 0.2 * lean, base - height * (0.52 + 0.04 * float(drift(0.8, 2))))
    knee = (x - spread * (0.10 * lean + 0.08 * float(drift(1.7, 1))), base - height * 0.27)
    along = lambda t: tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip((x, base), knee, fork))
    mx, my = fork[0] + spread * 0.10 * lean, base - height * 1.0  # 잎이 모이는 곳의 가운데

    count = 4 + int(luck(0, 3) * 3)
    order = np.argsort([luck(k, 4) for k in range(count)])  # 줄기에서 나오는 순서. 각도와 상관없다
    ahead, behind, boughs = [], [], []
    for k in range(count):
        turn = -16 + 212 * (k + 0.5 + 0.38 * float(drift(k * 0.9, 5))) / count
        a, vigor = np.radians(turn), 1 + 0.42 * float(drift(turn / 70, 6))
        reach = spread * (0.62 - 0.08 * np.sin(a)) * vigor * (0.92 + 0.16 * luck(k, 7))
        r = spread * (0.33 - 0.02 * (count - 4)) * vigor * (0.9 + 0.2 * luck(k, 8))
        cx, cy = mx + np.cos(a) * reach, my - np.sin(a) * reach * height / spread * 0.55
        near, b = 1.5 + 2.5 * (np.sin(a) < 0.5) + luck(k, 9), 2 * np.pi * luck(k, 10)
        ahead += [(cx, cy, r, near), (cx + np.cos(b) * r * 0.75, cy + np.sin(b) * r * 0.5, r * (0.58 + 0.24 * luck(k, 11)), near)]
        behind.append((mx + (cx - mx) * 0.62, my + (cy - my) * 0.62, r * 1.12))
        boughs.append((cx, cy + r * 0.3, 0.60 + 0.40 * (order[k] + luck(k, 12)) / count, r))
    r = spread * (0.31 + 0.04 * float(drift(2.2, 13)))
    heart = (mx + spread * 0.20 * float(drift(3.1, 13)), my + height * 0.05 * float(drift(4.4, 13)))
    ahead += [(*heart, r, 5.5), (heart[0] + r * 0.8 * (1 if luck(0, 14) < 0.5 else -1), heart[1] + r * 0.6 * (luck(1, 14) - 0.5), r * 0.72, 5.5)]
    ahead.append((mx + spread * 0.30 * float(drift(5.6, 13)), my + height * (0.19 + 0.06 * luck(2, 14)), spread * (0.19 + 0.07 * luck(3, 14)), 4.5))
    behind += [(mx, my, spread * 0.44), (mx, my + height * 0.14, spread * 0.32)]
    if luck(0, 15) < 0.45:  # 일부는 수관 아래로 가지 하나를 따로 뻗는다
        way = 1 if luck(1, 15) < 0.5 else -1
        ex, ey, r = x + way * spread * (0.52 + 0.2 * luck(2, 15)), base - height * (0.66 + 0.08 * luck(3, 15)), spread * (0.17 + 0.05 * luck(4, 15))
        ahead += [(ex, ey, r, 4.0), (ex + way * r * 0.8, ey - r * 0.4 * luck(5, 15), r * 0.75, 4.0)]
        boughs.append((ex, ey + 1, 0.60 + 0.2 * luck(6, 15), r))

    foliage(layer, sorted(behind, key=lambda b: b[1]), shade, z=4, clump=tuple(c * 0.8 for c in clump), cuts=(0.45, 0.95), seed=seed + 1, wind=wind)
    for k, (ex, ey, t, r) in enumerate(boughs):
        sx, sy = along(t)
        thick = girth * (0.16 + 0.95 * r / spread) * (1 + 0.25 * float(drift(k * 0.7, 16)))  # 잎을 많이 단 가지일수록 굵다
        bow = (sx + (ex - sx) * (0.42 + 0.14 * float(drift(k * 0.8, 17))), sy + (ey - sy) * (0.65 + 0.12 * float(drift(k * 0.8, 18))))
        layer.paint(stem((sx, sy), (ex, ey), bow, (thick, 0.8), lambda t: 0.10 * drift(t * 2.5 + k * 5, 19), lambda t: 1 + 0.2 * drift(t * 4 + k * 5, 20)),
                    trunk, z=5 + 0.1 * k, form=cylinder(1.5), seed=seed + k)
    # 줄기를 나중에 칠해야 가지가 줄기 뒤에서 갈라져 나온 것처럼 이어진다. 뿌리목은 한쪽으로 더 벌어진다.
    wide = 1.1 + 0.3 * float(drift(6.3, 21))
    roots = limb(x, base - 5, x + girth * wide, base + 3, girth * 0.7, 1.2) | limb(x, base - 3, x - girth * (2.2 - wide), base + 3, girth * 0.7, 1.2)
    layer.paint(stem((x, base + 3), fork, knee, (girth, girth * 0.5), lambda t: 0.05 * drift(t * 3, 22), lambda t: 1 + 0.12 * drift(t * 5, 23)) | roots,
                trunk, z=5.6, form=cylinder(girth * 0.7), seed=seed)
    foliage(layer, sorted(ahead, key=lambda b: (b[3], b[1])), leaf, z=6, clump=clump, cuts=(0.2, 0.6, 0.96), seed=seed, wind=wind)


@_one
def crown(layer, x, base, w, h, leaf, trunk, seed=0, foot=0.2, clump=(2.4, 4), **options):
    """위에서 비스듬히 내려다본 둥근 나무. 잎이 줄기를 거의 덮고 밑동만 보인다. 옆에서 보는 장면에는 tree를 쓴다.
    (x, base)는 밑동의 자리, w와 h는 전체의 폭과 높이, foot은 밑동이 드러나는 비율이다."""
    pick, at = _rng(seed, 71), base - h * (1 + foot) / 2
    if layer.rays:  # 땅에 둥근 그늘을 드리운다
        gx, gy = layer.rays.view.ground(x, base)
        layer.solids.append(Ball(float(gx), float(gy), h * (1 + foot) / 2, (w * 0.44, w * 0.3, h * (1 - foot) / 2)))
    girth = max(w * 0.07, 2)
    layer.paint((limb(x, base, x + pick.uniform(-2, 2), at, girth, girth * 0.8) | limb(x - girth, base, x + girth, base, 1.6, 1.6)) - rect(int(x - w), int(base), int(2 * w), int(w)), trunk, z=1, form=cylinder(3))
    tall = h * (1 - foot) / 2
    lean = pick.choice([-1, 1])
    blob = ellipse(x, at, w * 0.4, tall)
    for side, low, size in ((lean, 0.35, 0.62), (-lean, -0.1, 0.52), (lean * 0.35, -0.45, 0.6)):
        blob |= ellipse(x + side * w * pick.uniform(0.16, 0.24), at + low * tall * pick.uniform(0.7, 1.1), w * size / 2, tall * size)
    foliage(layer, heap(blob, w * 0.24, w * 0.1), leaf, clump=clump, seed=seed, **options)


def conifer(layer, x, base, height, width, material, z=4.0, clump=(1.8, 3), cuts=(0.2, 0.62, 0.98), seed=0, **options):
    """침엽수. 가지 층이 아래층을 덮어서, 층마다 윗부분은 그늘지고 아랫단은 빛을 받는다.

    층의 간격, 좌우의 길이, 줄기의 기울기, 전체의 부푼 정도가 나무마다 다르다. 이웃한 층끼리는 닮는다.
    """
    rng = _rng(seed, 4)
    tiers = max(int(height / 11 * rng.uniform(0.8, 1.15)), 3)
    sun = layer.light.toward
    ends = np.append(0, np.cumsum(rng.uniform(0.7, 1.3, tiers)))
    ends = ends / ends[-1]
    lean, bend = rng.uniform(-0.05, 0.05), rng.uniform(-0.04, 0.04)
    axis = lambda up: x + height * (lean * up + bend * np.sin(np.pi * up))  # up은 밑에서 0, 꼭대기에서 1
    swell, skirt = rng.uniform(0.8, 1.35), rng.uniform(0.78, 1.0)
    bare = rng.integers(1, tiers), rng.integers(2)  # 가지가 짧은 층과 그쪽
    for k in reversed(range(tiers)):
        top, deep = base - height + height * ends[k] * 0.98, height * (ends[k + 1] - ends[k]) * 1.35
        half = width / 2 * (0.26 + 0.8 * ((k + 1) / tiers) ** swell) * (skirt if k == tiers - 1 else 1)
        left, right = (half * (0.74 + 0.52 * float(value_noise(k * 0.6, 3 + side, seed))) * (0.62 if bare == (k, side) else 1) for side in (0, 1))
        middle = float(axis(1 - ends[k]))
        tilt = rng.uniform(-0.22, 0.22)

        def field(px, py):
            f = (py - top) / deep
            n = (px - middle) / np.maximum(np.where(px < middle, left, right) * ((0.0 if k == 0 else 0.2) + (1.0 if k == 0 else 0.8) * np.clip(f, 0, 1)), 1)
            v = n * sun[0] + np.sqrt(np.clip(1 - n * n, 0, 1)) * sun[2] + 0.75 * (f - 0.45)
            return np.where((np.abs(n) <= 1) & (f >= 0) & (f <= 1 - 0.22 * n * n + tilt * n), v, np.nan)

        patches(layer, field, (middle - left, top, middle + right, top + deep * 1.2), material, tuple(c * (0.55 + 0.45 * (k + 1) / tiers) for c in clump), cuts, z=z + (tiers - k) * 0.2, seed=seed * 31 + k, **options)
    tip, x = int(clump[1] * 1.5) + 2, float(axis(1))
    layer.paint(polygon((x - 1.6, base - height + tip), (x + 0.5, base - height - tip * 0.25), (x + 2.6, base - height + tip)), replace(material, pattern=plain, base=material.base + 1 / (len(material.ramp) - 1)), z=z + tiers * 0.2)


@_one
def bush(layer, x, y, rx, ry, material, z=6.0, clump=(1.8, 3), cuts=(0.3, 0.72, 1.06), seed=0, **options):
    """덤불. (x, y)를 중심으로 폭 2rx, 높이 2ry 안에 크기가 다른 더미 두세 개를 한쪽으로 쏠리게 겹친다."""
    rng = _rng(seed, 5)
    way = rng.choice((-1, 1))
    wide = rx * rng.uniform(0.38, 0.66)
    shape = ellipse(x + way * (rx - wide) * rng.uniform(0.2, 1.0), y, wide, ry)  # 가장 높은 곳은 한가운데가 아니다
    for side, low, most in ((-way, 0.2, 0.8), (way, 0.15, 0.6)):
        wide, tall = rx * rng.uniform(0.25, 0.55), ry * rng.uniform(low, most)
        shape = shape | ellipse(x + side * (rx - wide), y + ry - tall, wide, tall)
    foliage(layer, heap(shape, ry * 0.55, max(ry * 0.3, 2.2)), material, z=z, clump=clump, cuts=cuts, seed=seed, **options)


@_one
def rock(layer, x, base, w, h, material, z=3.0, cuts=(0.25, 0.62, 0.92), seed=0):
    """땅에 놓인 바위. 흙에 박힌 바위와 같은 방법으로 깎고, 땅에 묻힌 아랫부분만 자른다."""
    rng = _rng(seed, 2)
    deep = rng.uniform(0.4, 0.8)  # 묻힌 정도. 가장 넓은 곳이 땅 가까이에 있어야 떠 보이지 않는다
    tall = h * (1 + deep)
    _cut_stone(layer, x, base - h + tall / 2, w * 1.08, tall * 1.06, material, rng.uniform(-24, 24), int(rng.integers(5, 8)), rng.choice((0.0, 0.3, 0.5)), z, cuts, seed, floor=base + 2)


@_one
def boulder(layer, x, y, w, h, material, lean=0.0, sides=6, front=0.5, z=3.0, cuts=(0.25, 0.62, 0.92), seed=0):
    """흙에 박힌 바위. (x, y)는 한가운데, lean은 시계 방향으로 기운 각도(도)다.

    평면 sides개로 옆을 깎아 내고 앞면 하나를 남긴다. front는 앞면이 차지하는 정도이고, 0이면 옆면끼리 모서리에서 만난다.
    """
    _cut_stone(layer, x, y, w, h, material, lean, sides, front, z, cuts, seed)


def _cut_stone(layer, x, y, w, h, material, lean, sides, front, z, cuts, seed, floor=np.inf):
    """평면으로 깎은 돌. floor보다 아래는 그리지 않는다."""
    rng = _rng(seed, 3)
    turn = np.radians(lean)
    way = 2 * np.pi * (np.arange(sides) + rng.uniform(-0.28, 0.28, sides)) / sides + np.pi * rng.integers(2)  # 긴 쪽 끝을 먼저 깎아야 창날처럼 뾰족해지지 않는다
    out = rng.uniform(0.74, 1.0, sides)
    steep = rng.uniform(0.7, 1.6, sides)
    reach = int(np.hypot(w, h) / 2 / 0.6) + 2
    left, top = int(x) - reach, int(y) - reach
    ys, xs = np.mgrid[0:2 * reach, 0:2 * reach] + 0.5
    dx, dy = xs + left - x, ys + top - y
    u, v = (dx * np.cos(turn) + dy * np.sin(turn)) * 2 / w, (dy * np.cos(turn) - dx * np.sin(turn)) * 2 / h
    depth = np.array([o - u * np.cos(a) - v * np.sin(a) for a, o in zip(way, out)])  # 옆면마다 안쪽으로 들어온 깊이
    tilt = rng.uniform(-0.25, 0.25, 2)
    cap = (1 - front) * (1 + tilt[0] * u + tilt[1] * v) if front else np.full(u.shape, np.inf)
    face = np.argmin([*(d * s for d, s in zip(depth, steep)), cap], axis=0)
    nx, ny = np.cos(way) / w, np.sin(way) / h  # 눌린 만큼 면의 방향도 바뀐다
    size = np.hypot(nx, ny) / (0.62 + 0.2 * np.minimum(steep, 1.4))
    nx, ny = (nx * np.cos(turn) - ny * np.sin(turn)) / size, (nx * np.sin(turn) + ny * np.cos(turn)) / size
    tone = np.digitize(_facing(layer.light.toward, np.append(nx, -tilt[0]), np.append(ny, -tilt[1])), cuts).astype(float)
    layer.paint(Shape(left, top, (depth > 0).all(axis=0) & (ys + top < floor)), replace(material, pattern=lambda a, b, s, p: (tone[face], np.zeros(face.shape))), z=z, seed=seed, plane=True)


def crag(layer, shape, material, size=22, squash=1.4, slope=(0.7, 1.8), cuts=(0.35, 0.68, 0.9), z=0.0, form=None, seed=0):
    """바위벽. 모난 덩어리를 겹쳐 쌓고 shape로 잘라 보인다. 깎인 면 하나는 색도 밝기도 하나다. 재질의 base는 가장 어두운 면의 색이다.

    덩어리는 앞면과 비스듬한 옆면 대여섯 개로 깎은 볼록한 돌이다. size는 덩어리의 간격, squash는 가로로 누운 정도, slope는 옆면의 가파른 정도다.
    """
    rng = _rng(seed, 3)
    turn = layer.width if layer.wrap else 0
    xs, ys = shape.grid()
    xs, ys = xs + 0.5, ys + 0.5
    height, face = np.full(shape.mask.shape, -np.inf), np.zeros(shape.mask.shape, int)
    left, right = (0, turn) if turn else (shape.x - size, shape.x + shape.w + size)
    columns = max(int(round((right - left) / size)), 1)
    step, rise = (right - left) / columns, size / squash
    facing = []
    for row, cy in enumerate(np.arange(shape.y - rise, shape.y + shape.h + rise * 2, rise)):
        for column in range(columns):
            x = left + (column + 0.5 * (row % 2) + rng.uniform(-0.35, 0.35)) * step
            y = cy + rng.uniform(-0.35, 0.35) * rise
            sides = rng.integers(5, 7)
            angles = (np.arange(sides) + rng.uniform(-0.3, 0.3, sides)) / sides * 2 * np.pi + rng.uniform(0, np.pi)
            steep = rng.uniform(*slope, sides)
            # 면마다 (x 기울기, y 기울기, 가운데 높이). 가장 낮은 면을 따라 깎으면 볼록한 돌이 된다.
            top, r = size * rng.uniform(0, 0.8), size * rng.uniform(0.35, 0.65, sides)
            gx = np.append(rng.uniform(-0.2, 0.2), -steep * np.cos(angles))
            gy = np.append(rng.uniform(-0.2, 0.2), -steep * np.sin(angles) * squash)
            rest = np.append(top, top + steep * r)
            first = len(facing)
            facing += list(np.stack([-gx, -gy, np.ones(sides + 1)], axis=1) @ layer.light.toward / np.sqrt(gx ** 2 + gy ** 2 + 1))
            for shift in ((-turn, 0, turn) if turn else (0,)):
                dx, dy = xs - x - shift, ys - y
                near = np.hypot(dx, dy * squash) < size * 2.5
                planes = gx[:, None] * dx[near] + gy[:, None] * dy[near] + rest[:, None]
                which = planes.argmin(axis=0)
                h = planes.min(axis=0)
                up = h > height[near]
                height[near] = np.where(up, h, height[near])
                face[near] = np.where(up, first + which, face[near])
    tone = np.minimum(np.digitize(facing, cuts), len(material.ramp) - 1).astype(float)
    # 다른 돌에 거의 다 가려진 면은 옆의 면에 합치고, 도형의 끝에서 떨어져 나와 떠 있는 부스러기는 뺀다
    seen = tidy(np.where(shape.mask, face, -1), np.zeros(face.shape, bool), material.ramp[tone.astype(int)], small=16, wrap=bool(turn))
    shape, face = Shape(shape.x, shape.y, shape.mask & (seen >= 0)), np.maximum(seen, 0)
    layer.paint(shape, replace(material, pattern=lambda u, v, s, p: (tone[face], height)), z=z, form=form, seed=seed, face=face)


def grass(layer, top, x0, material, thick=7, clump=(2, 3.4), blade=4, z=2.0, seed=0, wind=None):
    """땅의 윗선을 덮는 풀. 이끼처럼 둥근 뭉치로 덮고, 군데군데 풀잎을 세운다. top은 x0부터 열마다의 y 값이다."""
    top = np.asarray(top, float)
    n = len(top)
    deep = thick * (0.7 + 0.6 * layer.noise(np.arange(n) + x0, 17, seed + 2, 3))

    def field(x, y):
        at = np.floor(x - x0).astype(int)
        inside = (at >= 0) & (at < n)
        at = np.clip(at, 0, n - 1)
        f = (y - top[at]) / deep[at]
        return np.where(inside & (f >= 0) & (f <= 1), 1.15 - 1.1 * f, np.nan)

    patches(layer, field, (x0, top.min(), x0 + n, (top + deep).max()), material, clump, z=z, seed=seed)
    if not blade:
        return
    rng, blades = _rng(seed, 5), replace(material, pattern=plain, base=material.base + 2 / (len(material.ramp) - 1))
    for left in range(4, n - 4, 13):
        at = left + int(rng.integers(0, 9))
        if at >= n - 3 or rng.random() < 0.3:
            continue
        sway = int(wind(at + x0)) if wind else 0
        for dx, tall in ((-1, 0.6), (0, 1.0), (2, 0.7)):
            tall = max(int(round(blade * tall * rng.uniform(0.8, 1.2))), 2)
            rows = np.arange(tall + 1)
            leaf = np.zeros((tall + 1, 3), bool)
            leaf[rows, 1 + np.where(rows < tall / 2, np.sign(sway), 0)] = True  # 바람에는 풀 끝만 밀린다
            layer.paint(Shape(int(x0 + at + dx - 1), int(round(top[at])) - tall, leaf), blades, z=z)


def ridge(layer, base, amp, cell, seed=0, detail=0.35):
    """레이어의 폭 전체를 지나는 산등성이나 언덕의 윗선."""
    xs = np.arange(layer.width)
    return base - amp * (layer.noise(xs, cell, seed) + detail * layer.noise(xs, cell / 3.1, seed, 5)
                         + detail * 0.35 * layer.noise(xs, cell / 9, seed, 9)) / (1 + detail * 1.35)
