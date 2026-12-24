"""방과 바닥, 위에서 본 장면. 자리는 (x 오른쪽, y 안쪽, z 위)로 적고, 시점이 그것을 도트로 옮긴다.

시점은 셋이다. 방 안을 들여다보는 Perspective, 게임 지도처럼 위에서 보는 Topdown, 모서리를 앞에 둔 Iso.
상자, 널, 창으로 든 볕은 세 시점이 함께 쓴다. 장면에 Rays가 있으면 면마다 받는 빛을 계산하고, 없으면 윗면, 앞면, 옆면의 색을 손으로 정한다.
"""
from dataclasses import dataclass, field, replace

import numpy as np

from .color import hexa, hues, lift, rgb, to_oklab
from .noise import hash2, value_noise
from .material import matte, paper
from .shape import Shape, polygon


@dataclass(frozen=True)
class Plane:
    """공간의 평평한 면. n은 보는 사람 쪽을 향한 방향이고, n과 자리의 곱이 c다."""
    view: object
    n: tuple
    c: float
    pin: tuple = None  # 세운 그림 하나가 통째로 같은 빛을 받게 하는 자리

    def where(self, sx, sy):
        """화면의 도트가 놓인 (자리, 방향, 넓이, 면의 번호)."""
        start, away = self.view.ray(sx, sy)
        n = np.array(self.n)
        slant = away @ n
        slant = np.where(np.abs(slant) < 1e-6, -1e-6, slant)
        u = (self.c - start @ n) / slant
        if self.pin:
            return np.broadcast_to(self.pin, start.shape), np.zeros(start.shape), np.zeros(len(start)), hash(self.pin) % (1 << 40) + 1
        return start + u[:, None] * away, np.broadcast_to(n, start.shape), self.view.dot(u) / np.abs(slant), hash((self.n, round(self.c))) % (1 << 40) + 1 + self.view.tag


@dataclass(frozen=True)
class Round:
    """둥근 기둥의 옆면. 여섯 폭으로 깎아서 폭마다 한 방향을 본다."""
    view: object
    x: float
    y: float
    r: float
    left: float
    right: float

    def where(self, sx, sy):
        side, front = self.view.across
        s = np.clip((sx - self.left) / max(self.right - self.left, 1) * 2 - 1, -0.98, 0.98)
        facet = np.floor((s + 1) * 3)
        turn = (facet + 0.5) / 3 - 1
        n = np.append(np.outer(turn, side) + np.outer(np.sqrt(1 - turn ** 2), front), np.zeros((len(sx), 1)), 1)
        flat = Plane(self.view, (*front, 0.0), float(np.dot(front, (self.x, self.y)) + self.r * 0.8))
        p, _, area, name = flat.where(sx, sy)
        p[:, :2] = np.array([self.x, self.y]) + n[:, :2] * self.r
        return p, n, area, name + facet.astype(int) + 1


class View:
    """시점이 함께 쓰는 것. at(x, y, z)는 화면의 자리, ground(sx, sy)는 거꾸로 바닥(z=0)의 자리다."""

    def face(self, *points):
        """공간의 점들을 이은 면."""
        return replace(polygon(*(self.at(*p) for p in points)), lies=self._plane(points))

    def _plane(self, points):
        p = np.array([(*q, 0)[:3] for q in points], float)
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0)
        size = np.linalg.norm(n)
        if size < 1e-9:
            return None
        middle = p.mean(0)
        away = self.ray(*(np.array([v]) for v in self.at(*middle)))[1][0]
        n = np.round(n / size * (-1 if n @ away > 0 else 1), 4) + 0.0
        return Plane(self, tuple(n.tolist()), round(float(middle @ n), 2))

    def lay(self, shape, z=0):
        """화면에 그린 도형을 높이 z에 눕힌다. 위에서 본 지도의 길과 물처럼 글자로 만든 땅에 쓴다."""
        return replace(shape, lies=Plane(self, (0.0, 0.0, 1.0), float(z)))

    def stand(self, shape, x, y):
        """화면에 그린 도형을 바닥의 (x, y)에 세운다. 보는 사람을 마주 본다."""
        n = (*self.across[1], 0.0)
        return replace(shape, lies=Plane(self, n, float(np.dot(n[:2], (x, y)))))

    def dot(self, u):
        """길 u만큼 떨어진 곳에서 도트 하나가 덮는 넓이."""
        return np.ones_like(u)

    across = (1.0, 0.0), (0.0, -1.0)  # 바닥에서 화면의 오른쪽, 보는 사람 쪽
    close = -400.0  # 눈에서 면까지 가는 길이 시작하는 곳
    tag = 0  # 거울에 비친 벽과 진짜 벽의 빛을 따로 나누려고 면의 번호에 더한다

    def mirror(self, *quad, haze="#8494b0"):
        """벽에 건 거울. quad는 유리의 네 점이다. 거울 속을 그리는 시점을 준다. 자리는 방의 것을 그대로 적는다."""
        plane = self._plane(quad)
        return Mirror(self, plane.n, plane.c, replace(self.face(*quad), lies=None), haze)

    def floor(self, x, y, w, d, z=0):
        return self.face(*rug(x, y, w, d, z))

    def wall(self, x, y, w, h, z=0):
        """보는 사람을 마주한 벽."""
        return self.face(*upright(x, y, w, h, z))

    def side(self, x, y, d, h, z=0):
        """안쪽으로 뻗은 벽."""
        return self.face((x, y, z), (x, y + d, z), (x, y + d, z + h), (x, y, z + h))

    def poster(self, layer, canvas, *quad):
        """찍은 그림을 벽의 네모에 붙인다. 옆벽처럼 기운 벽에서도 벽을 따라 기운다. quad는 (왼쪽 아래, 오른쪽 아래, 오른쪽 위, 왼쪽 위)로 보이는 대로 적는다.
        그림은 화면에 놓일 크기와 비슷하게 찍는다. 크게 찍어 줄이면 한 도트짜리 선이 빠진다."""
        shape = self.face(*quad)
        if shape.lies is None:
            return shape
        xs, ys = shape.grid()
        p = shape.lies.where(xs.ravel() + 0.5, ys.ravel() + 0.5)[0]
        o, a, b = (np.array((*q, 0)[:3], float) for q in (quad[0], quad[1], quad[3]))
        u, v = ((p - o) @ (e - o) / ((e - o) @ (e - o)) for e in (a, b))
        rows, cols = len(canvas), len(canvas[0])
        i, j = np.clip((u * cols).astype(int), 0, cols - 1), np.clip(((1 - v) * rows).astype(int), 0, rows - 1)
        seen = np.array([[c or "" for c in row] for row in canvas])[j, i].reshape(shape.mask.shape)
        for color in sorted(set(seen[shape.mask]) - {""}):
            layer.paint(replace(shape, mask=shape.mask & (seen == color)), matte(str(color)) if layer.rays else paper(str(color)), plane=True, keep=True)
        return shape

    def box(self, layer, x, y, z, w, d, h, colors, edge=True, **options):
        """상자. colors는 (윗면, 앞면, 옆면)이나 색 하나. 색 하나는 공간의 빛(Rays)이 있을 때 쓴다. 보이는 면만 칠하고 {이름: 도형}으로 준다. 나중에 칠한 것이 앞에 오므로 안쪽 것부터 놓는다.
        edge: 앞 모서리의 빛 한 줄과 바닥에 닿은 그늘 한 줄. 이어 붙일 상자에는 False를 준다."""
        corners = {
            "top": ((x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)),
            "bottom": rug(x, y, w, d, z), "front": upright(x, y, w, h, z),
            "left": ((x, y, z), (x, y + d, z), (x, y + d, z + h), (x, y, z + h)), "back": upright(x, y + d, w, h, z),
            "right": ((x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h))}
        colors, skin = (colors,) * 3 if isinstance(colors, str) else colors, matte if layer.rays else paper
        if layer.rays and not self.tag:
            layer.solids.append((x, y, z, w, d, h))
        tones = {"top": colors[0], "front": colors[1], "back": colors[1], "left": colors[2], "right": colors[2], "bottom": colors[2]}
        shown = {}
        for name in self.seen(x, y, z, w, d, h):
            shown[name] = self.face(*corners[name])
            layer.paint(shown[name], skin(tones[name]), plane=True, **options)
        if edge and layer.rays:
            self._edges(layer, shown, tones)
        return shown

    def _edges(self, layer, shown, tones):
        """앞 모서리에 앉은 빛 한 줄과 바닥에 닿은 그늘 한 줄. 상자가 종이가 아니라 두께 있는 것으로 보인다."""
        front = next((name for name in ("front", "back") if name in shown), None)
        if front is None or shown[front].h < 5 or shown[front].w < 7:
            return
        face = shown[front]
        self._lips(layer, face, tones["top"] if "top" in shown else None, tones[front] if face.h > 9 else None)

    def _lips(self, layer, face, head=None, foot=None):
        """면의 맨 윗도트에 앉은 빛과 맨 아랫도트의 그늘. 칸마다 한 도트라 비스듬한 면에서도 끊기거나 튀어나오지 않는다."""
        rows, some = np.arange(face.h)[:, None], face.mask.any(0)
        lines = (head, 0.09, layer.rays.sun or "#ffe0b0", face.mask.argmax(0)), (foot, -0.09, layer.rays.shade, face.h - 1 - face.mask[::-1].argmax(0))
        for color, amount, toward, row in lines:
            if color:
                layer.paint(replace(face, mask=face.mask & some & (rows == row)), matte(lift(color, amount, toward)), plane=True, keep=True)

    def rail(self, layer, quad, color, foot=True):
        """벽에 붙은 띠. 허리띠, 걸레받이, 창턱, 액자의 테. 윗선에 빛 한 줄, 아랫선에 그늘 한 줄이 앉는다."""
        face = self.face(*quad)
        layer.paint(face, matte(color), plane=True, keep=True)
        if face.mask.any() and layer.rays:
            self._lips(layer, face, color, color if foot else None)
        return face

    # ── 되풀이되는 것 ──

    def tiles(self, layer, quad, across, deep, colors, seed=0):
        """타일 바닥. colors는 (바탕, 얹는 색). 칸마다 색상이 조금씩 달라 바닥이 한 장의 종이로 보이지 않는다.
        볕은 색의 차이를 키우므로, 볕이 닿은 칸은 두 색의 사이로 모여 볕이 한 웅덩이로 보인다."""
        light, dark = sorted((to_oklab(rgb(c)) for c in colors), key=lambda c: -c[0])
        pool = hexa(light * 0.75 + dark * 0.25)
        for odd, color in enumerate(colors):
            family = hues(color, 3, 0.014, seed + odd)
            for j in range(deep):
                for i in range(across):
                    if (i + j) % 2 == odd:
                        cell = [_across(quad, u / across, v / deep) for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                        layer.paint(self.face(*cell), matte(family[int(hash2(i, j, seed) * 3) % 3]), plane=True, pool=pool)

    def wallpaper(self, layer, quad, count, colors, seed=0):
        """세로 줄 벽지. colors는 밝기가 비슷하고 색상이 다른 두 색이 좋다(잿빛 풀색과 장밋빛). 줄마다 조금씩 바랜 정도가 다르다."""
        families = [hues(c, 3, 0.006, seed + k) for k, c in enumerate(colors)]
        for k in range(count):
            strip = [_across(quad, u, v) for u, v in ((k / count, 0), ((k + 1) / count, 0), ((k + 1) / count, 1), (k / count, 1))]
            family = families[k % len(families)]
            layer.paint(self.face(*strip), matte(family[int(hash2(k, 3, seed) * 3) % 3]), plane=True)

    def panels(self, layer, quad, count, color, seed=0):
        """판자벽, 서랍 앞, 문짝. 판자마다 색상이 조금 다르고, 틈은 어두운 한 줄, 그 옆은 모서리 빛 한 줄이다."""
        family = hues(color, 3, 0.014, seed)
        layer.paint(self.face(*quad), matte(color), plane=True)
        for k in range(count):
            strip = [_across(quad, u, v) for u, v in ((k / count, 0), ((k + 1) / count, 0), ((k + 1) / count, 1), (k / count, 1))]
            layer.paint(self.face(*strip), matte(family[int(hash2(k, 5, seed) * 3) % 3]), plane=True)
        for k in range(1, count):
            low, high = _across(quad, k / count, 0), _across(quad, k / count, 1)
            gap = self.line(low, high)
            layer.paint(gap & self.face(*quad), matte(lift(color, -0.13, layer.rays.shade if layer.rays else None)), plane=True, keep=True)
            beside = replace(gap, x=gap.x + 1)
            layer.paint(beside & self.face(*quad), matte(lift(color, 0.05, layer.rays.sun if layer.rays else None)), plane=True, keep=True)

    def line(self, *points):
        """점들을 잇는 한 도트 선. 문살, 마루 틈, 줄눈처럼 비스듬해도 끊기면 안 되는 것에 쓴다. 칠할 때 keep=True를 준다.
        넓은 면을 겹치고 남은 틈으로 선을 만들면 군데군데 끊긴다."""
        dots = set()
        for a, b in zip(points, points[1:]):
            (x0, y0), (x1, y1) = self.at(*a), self.at(*b)
            n = max(int(np.ceil(max(abs(x1 - x0), abs(y1 - y0)))), 1)
            dots |= {(int(np.floor(x0 + (x1 - x0) * k / n)), int(np.floor(y0 + (y1 - y0) * k / n))) for k in range(n + 1)}
        xs, ys = zip(*dots)
        mask = np.zeros((max(ys) - min(ys) + 1, max(xs) - min(xs) + 1), bool)
        mask[np.array(ys) - min(ys), np.array(xs) - min(xs)] = True
        return Shape(min(xs), min(ys), mask)

    def drum(self, layer, x, y, z, r, h, colors, top=None, flat=1.0, **options):
        """둥근 기둥. 탑, 통, 그루터기, 둥근 탁자. (x, y, z)는 바닥의 한가운데, top은 윗면의 반지름으로 0이면 고깔이다.
        colors는 (윗면, 밝은 옆, 어두운 옆). flat을 줄이면 바닥의 동그라미가 납작해진다. 지도에서는 0.4쯤이 보기 좋다."""
        top = r if top is None else top
        low, high = (ring(x, y, a, b, b * flat) for a, b in ((z, r), (z + h, top)))
        ends = [[pick(points) for pick in (min, max)] for points in ([self.at(*p) for p in low], [self.at(*p) for p in high])]
        body = self.face(*low) | polygon(ends[0][0], ends[0][1], ends[1][1], ends[1][0])
        if top:
            body |= self.face(*high)
        split = [a[0] + (b[0] - a[0]) * 0.66 for a, b in ends]
        foot, head = max(p[1] for p in (self.at(*q) for q in low)) + 1, min(p[1] for p in (self.at(*q) for q in high)) - 1
        far = max(b[0] for _, b in ends) + 1
        if layer.rays:
            color = colors if isinstance(colors, str) else colors[1]
            None if self.tag else layer.solids.append((x - r * 0.75, y - r * 0.75, z, r * 1.5, r * 1.5, h))
            layer.paint(replace(body, lies=Round(self, x, y, r, ends[0][0][0], ends[0][1][0])), matte(color), plane=True, **options)
            if top and "top" in self.seen(x - r, y - r, z, 2 * r, 2 * r, h):
                layer.paint(self.face(*high), matte(colors if isinstance(colors, str) else colors[0]), plane=True, **options)
            return body
        layer.paint(body, paper(colors[1]), plane=True, **options)
        layer.paint(body & polygon((split[0], foot), (far, foot), (far, head), (split[1], head)), paper(colors[2]), plane=True, **options)
        if top and "top" in self.seen(x - r, y - r, z, 2 * r, 2 * r, h):
            layer.paint(self.face(*high), paper(colors[0]), plane=True, **options)
        return body

    def pool(self, size, x, y, rx, ry, seed=0, wobble=0.5):
        """바닥에 고인 빛이나 그늘. 바닥을 따라 눕고, 가장자리는 가로로 누운 조각으로 풀린다."""
        sx, sy = np.meshgrid(np.arange(size[0]) + 0.5, np.arange(size[1]) + 0.5)
        gx, gy = self.ground(sx, sy)
        away = np.hypot((gx - x) / rx, (gy - y) / ry)
        grain = value_noise(sx / 9, sy / 2.4, seed) - 0.5
        return Shape(0, 0, np.nan_to_num(away, nan=9.0) < 1 + wobble * grain)


@dataclass(frozen=True)
class Perspective(View):
    """방 안을 들여다본다. 가까운 끝(y=0)에서는 공간의 한 도트가 화면의 한 도트다.
    cx: 선이 모이는 가로 자리. horizon: 눈높이가 놓이는 줄. 화면 위로 나가도 된다. 높이 둘수록 바닥이 넓게 보인다.
    front: y=0인 바닥이 놓이는 줄. 화면 아래로 나가도 된다. far: 눈에서 가까운 끝까지의 거리. 작을수록 안쪽이 급히 작아진다."""
    cx: float
    horizon: float
    front: float
    far: float = 150

    def scale(self, y):
        """안쪽 y에서 한 도트가 몇 도트로 보이는가. 물건을 새로 찍을 크기를 정할 때 쓴다."""
        return self.far / (self.far + y)

    def at(self, x, y, z=0):
        t = self.scale(y)
        return self.cx + (x - self.cx) * t, self.horizon + (self.front - self.horizon - z) * t

    close = 0.5

    def ray(self, sx, sy):
        """도트를 지나는 눈길. (떠나는 자리, 1만큼 갈 때 움직이는 양). y=0의 면은 1에 있다."""
        start = np.array([self.cx, -self.far, self.front - self.horizon], float)
        return np.broadcast_to(start, (len(sx), 3)), np.stack([sx - self.cx, np.full(len(sx), float(self.far)), self.horizon - sy], 1)

    def dot(self, u):
        return u * u * self.far

    def ground(self, sx, sy):
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(sy > self.horizon, (sy - self.horizon) / (self.front - self.horizon), np.nan)
            return self.cx + (sx - self.cx) / t, self.far / t - self.far

    def seen(self, x, y, z, w, d, h):
        eye = self.front - self.horizon
        yield from (["top"] if z + h < eye else []) + (["bottom"] if z > eye else [])
        yield from (["left"] if x > self.cx else []) + (["right"] if x + w < self.cx else [])
        yield "front"


@dataclass(frozen=True)
class Topdown(View):
    """게임 지도처럼 위에서 비스듬히 본다. 바닥은 줄지 않고, 벽은 앞면이 보인다. front는 y=0인 바닥이 놓이는 줄."""
    front: float
    tilt: float = 1.0  # 바닥이 눌린 정도. 1이면 바닥의 네모가 네모로 보인다

    def scale(self, y):
        return 1.0

    def at(self, x, y, z=0):
        return x, self.front - y * self.tilt - z

    def ray(self, sx, sy):
        zero = np.zeros(len(sx))
        return np.stack([sx, zero, self.front - sy], 1), np.stack([zero, zero + 1, zero - self.tilt], 1)

    def rise(self, shape, low=0):
        """화면에 그린 도형을 높이 low에서 똑바로 솟은 벽으로 본다. 절벽과 기슭에 쓴다. 발밑의 줄은 칸마다 다르다."""
        return replace(shape, lies=Cliff(self, low, shape.x, tuple((shape.y + shape.h - shape.mask[::-1].argmax(0)).tolist())))

    def ground(self, sx, sy):
        return sx, (self.front - sy) / self.tilt

    def seen(self, x, y, z, w, d, h):
        return "top", "front"


@dataclass(frozen=True)
class Iso(View):
    """모서리를 앞에 두고 내려다본다. x는 오른쪽 아래로, y는 오른쪽 위로 간다. 선은 모두 두 칸에 한 줄이라 계단이 고르다.
    (x0, y0)은 공간의 (0, 0, 0)이 놓이는 자리다. 자리와 크기를 짝수로 적어야 이음매가 맞는다."""
    x0: float
    y0: float

    def scale(self, y):
        return 1.0

    def at(self, x, y, z=0):
        return self.x0 + x + y, self.y0 + 0.5 + (x - y) / 2 - z  # 반 줄을 내려야 모서리의 첫 계단도 두 칸이 된다

    across = (0.7071, 0.7071), (0.7071, -0.7071)

    def ray(self, sx, sy):
        a, b = sx - self.x0, 2 * (sy - self.y0 - 0.5)
        return np.stack([(a + b) / 2, (a - b) / 2, np.zeros(len(a))], 1), np.broadcast_to([-1.0, 1.0, -1.0], (len(a), 3))

    def ground(self, sx, sy):
        a, b = sx - self.x0, 2 * (sy - self.y0 - 0.5)
        return (a + b) / 2, (a - b) / 2

    def seen(self, x, y, z, w, d, h):
        return "top", "front", "right"

    def order(self, x, y):
        """앞뒤 순서. 클수록 앞이다."""
        return x - y

    def hang(self, layer, canvas, x, y, z, wall="front"):
        """정면으로 찍은 그림(창, 문, 간판, 빨래)을 벽에 붙인다. 두 칸마다 한 줄씩 밀 뿐이라 도트가 뭉개지지 않는다.
        front는 x를 따라 오른쪽 아래로 흐르는 벽, right는 y를 따라 오른쪽 위로 흐르는 벽이다. (x, y, z)는 그림의 왼쪽 아래가 닿는 자리다."""
        h, w = len(canvas), len(canvas[0])
        drop = [k // 2 if wall == "front" else (w - 1) // 2 - k // 2 for k in range(w)]
        out = [[None] * w for _ in range(h + max(drop))]
        for k, d in enumerate(drop):
            for row in range(h):
                out[row + d][k] = canvas[row][k]
        foot = int(np.ceil(self.at(x, y, z)[1])) + max(drop) - (0 if wall == "front" else (w - 1) // 2)
        layer.stamp(out, int(self.x0 + x + y) + w // 2, foot)


CLOUD = 0.32


@dataclass(frozen=True)
class Mirror(View):
    """거울 속의 방. 진짜 방의 자리를 적으면 유리에 비친 자리에 그린다. 유리 밖은 잘리고, 빛은 진짜 자리의 것을 받는다."""
    view: object
    n: tuple
    c: float
    glass: Shape = field(compare=False)
    haze: str = "#8494b0"  # 유리의 빛깔. 비친 것은 이 색이 CLOUD만큼 섞인다

    tag = 1 << 41

    def flip(self, p):
        """거울 너머의 자리."""
        p, n = np.asarray((*p, 0)[:3], float), np.array(self.n)
        return p - 2 * (p @ n - self.c) * n

    def at(self, x, y, z=0):
        return self.view.at(*self.flip((x, y, z)))

    def scale(self, y):
        """방의 안쪽 y에 있는 것이 거울 속에서 몇 배로 보이는가. 뒷모습을 새로 찍을 크기를 정한다."""
        return self.view.scale(self.flip((0, y, 0))[1])

    def ray(self, sx, sy):
        start, away = self.view.ray(sx, sy)
        n = np.array(self.n)
        return start - 2 * (start @ n - self.c)[:, None] * n, away - 2 * (away @ n)[:, None] * n

    def hit(self, sx, sy):
        """눈길이 유리에 닿은 자리."""
        start, away = self.view.ray(sx, sy)
        n = np.array(self.n)
        return start + ((self.c - start @ n) / (away @ n))[:, None] * away

    def dot(self, u):
        return self.view.dot(u)

    @property
    def across(self):
        n = np.array(self.n)[:2]
        return tuple(tuple((np.array(v) - 2 * (np.array(v) @ n) * n).tolist()) for v in self.view.across)

    @property
    def close(self):
        return self.view.close

    def ground(self, sx, sy):
        shape = np.shape(sx)
        start, away = self.ray(np.ravel(sx), np.ravel(sy))
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(away[:, 2] < -1e-6, -start[:, 2] / away[:, 2], np.nan)
        p = start + t[:, None] * away
        return p[:, 0].reshape(shape), p[:, 1].reshape(shape)

    def face(self, *points):
        return super().face(*points) & self.glass

    def line(self, *points):
        return super().line(*points) & self.glass

    def seen(self, x, y, z, w, d, h):
        for name, n in (("top", (0, 0, 1)), ("bottom", (0, 0, -1)), ("left", (-1, 0, 0)), ("right", (1, 0, 0)), ("back", (0, 1, 0)), ("front", (0, -1, 0))):
            q = np.array([x + w / 2, y + d / 2, z + h / 2]) + np.array(n) * (w / 2, d / 2, h / 2)
            away = self.ray(*(np.array([v]) for v in self.at(*q)))[1][0]
            if away @ np.array(n) < 0:
                yield name

    def tint(self, color, cloud=CLOUD):
        """유리에 비친 색. 인물은 살빛이 잿빛이 되지 않게 절반만 섞는다."""
        a, b = (np.array(list(bytes.fromhex(c[1:])), float) for c in (color, self.haze))
        return "#" + bytes(np.rint(a * (1 - cloud) + b * cloud).astype(int).tolist()).hex()

    def shine(self, layer, *bands, strength=0.22):
        """유리를 비스듬히 가로지르는 빛줄. bands는 (왼쪽에서의 비율, 폭의 비율)들이다. 거울 속을 다 그린 뒤에 부른다. 이것이 없으면 거울이 창문으로 보인다."""
        g = self.glass
        xs, ys = g.grid()
        u = (xs - g.x + (ys - g.y) * 0.6) / g.w
        on = np.zeros(layer.mask.shape, bool)
        here = g.mask & np.any([(u >= a) & (u < a + w) for a, w in bands], axis=0) & (xs >= 0) & (xs < layer.width) & (ys >= 0) & (ys < layer.height)
        on[ys[here], xs[here]] = True
        on &= np.isfinite(layer.hit[..., 0])
        layer.albedo[on] = layer.albedo[on] * (1 - strength) + rgb("#fff4f0") * strength

    def stamp(self, layer, canvas, x, y, z=0):
        """찍은 그림을 거울 속의 (x, y, z)에 놓는다. 비친 모습을 비친 크기로 찍어 온다."""
        sx, sy = self.at(x, y, z)
        left, top, g = int(sx) - len(canvas[0]) // 2, int(sy) - len(canvas), self.glass
        inside = lambda i, j: 0 <= j - g.y < g.h and 0 <= i - g.x < g.w and g.mask[j - g.y, i - g.x]
        layer.stamp([[self.tint(c) if c and inside(left + i, top + j) else None for i, c in enumerate(row)] for j, row in enumerate(canvas)], int(sx), int(sy))


@dataclass(frozen=True)
class Cliff:
    """앞을 보는 절벽. 발밑의 줄(foot)이 칸마다 다르다."""
    view: object
    low: float
    left: int
    foot: tuple

    def where(self, sx, sy):
        foot = np.array(self.foot)[np.floor(sx).astype(int) - self.left]
        y = (self.view.front - foot - self.low) / self.view.tilt
        p = np.stack([sx, y, self.low + foot - sy], 1)
        return p, np.broadcast_to([0.0, -1.0, 0.0], p.shape), np.ones(len(p)), round(self.low) + 1


def rug(x, y, w, d, z=0):
    """바닥에 누운 네모의 네 점."""
    return (x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)


def upright(x, y, w, h, z=0):
    """마주 선 네모의 네 점."""
    return (x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h)


def ring(x, y, z, a, b=None, on="floor", start=0, stop=360):
    """동그라미의 점들. (x, y, z)가 한가운데이고 a, b는 두 방향의 반지름이다. on은 누운 면(floor), 마주 선 벽(front), 안쪽으로 뻗은 벽(side).
    벽시계는 face(*ring(...))로, 아치는 바닥의 두 점 뒤에 ring(..., 0, 180)을 이어서 만든다. 글자로 찍어 hang으로 걸면 윗선이 톱니가 된다."""
    b = a if b is None else b
    turn = np.radians(np.linspace(start, stop, 41)[:-1 if stop - start == 360 else None])
    u, v = a * np.cos(turn), b * np.sin(turn)
    return [{"floor": (x + p, y + q, z), "front": (x + p, y, z + q), "side": (x, y + p, z + q)}[on] for p, q in zip(u.tolist(), v.tolist())]


def steps(x, y, w, d, low, high, count):
    """안쪽으로 오르는 계단. (앞에 선 면의 네 점, 디디는 면의 네 점)을 먼 단부터 준다. 그대로 차례로 칠하면 된다."""
    run, rise = d / count, (high - low) / count
    return [(upright(x, y + k * run, w, rise, low + k * rise), rug(x, y + k * run, w, run, low + (k + 1) * rise)) for k in reversed(range(count))]


def gable(x, y, z, w, d, rise, over=4):
    """맞배지붕의 점들. 용마루는 x를 따라간다. (앞 비탈, 뒤 비탈, 왼쪽 박공, 오른쪽 박공). over는 처마가 밖으로 나온 길이다.
    비탈은 처마 왼쪽, 용마루 왼쪽, 용마루 오른쪽, 처마 오른쪽의 순서라 boards()에 그대로 넣으면 아랫줄부터 쌓인다."""
    mid, top, slip = y + d / 2, z + rise, over * rise / (d / 2)
    a, b = x - over, x + w + over
    front = (a, y - over, z - slip), (a, mid, top), (b, mid, top), (b, y - over, z - slip)
    back = (b, y + d + over, z - slip), (b, mid, top), (a, mid, top), (a, y + d + over, z - slip)
    return front, back, ((x, y, z), (x, mid, top), (x, y + d, z)), ((x + w, y, z), (x + w, mid, top), (x + w, y + d, z))


def attic(x, y, z, w, d, rise, tiers=6):
    """맞배지붕이 드리울 그늘. 비탈 안쪽에 층층이 쌓은 상자들이다. layer.solids.extend(attic(...))로 더한다. 값은 gable과 같다."""
    return [(x, y + d / 2 * k / tiers + 1, z + rise * (k - 1) / tiers, w, d * (1 - k / tiers) - 2, rise / tiers) for k in range(1, tiers)]


def _across(quad, u, v):
    a, b, c, d = (np.array([*p, 0][:3], float) for p in quad)
    return tuple(((a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v).tolist())


def checks(quad, across, deep):
    """바둑판의 한 색 칸들. 타일 바닥, 체크무늬 식탁보. 바탕색을 먼저 칠하고 이 칸들을 얹는다. 칸마다 네 점이다."""
    return [tuple(_across(quad, u / across, v / deep) for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)))
            for j in range(deep) for i in range(across) if (i + j) % 2]


def stripes(quad, count, share=0.5):
    """한 칸 걸러 선 세로 띠들. 벽지, 커튼, 판자벽. share는 띠가 차지하는 비율이라 0.12쯤이면 판자의 틈이 된다."""
    return [tuple(_across(quad, u, v) for u, v in ((k / count, 0), ((k + share) / count, 0), ((k + share) / count, 1), (k / count, 1))) for k in range(count)]


def boards(quad, rows, across=1, seed=0, uneven=0.3):
    """네모를 널이나 기와 같은 온전한 부재로 나눈다. (네 점, 0~1 난수, 몇째 줄) 목록.
    quad는 네 점이고, 첫 점에서 둘째 점으로 줄이 늘어서며, 넷째 점 쪽으로 across장씩 이어진다. 이음매는 줄마다 어긋난다."""
    a, b, c, d = (np.asarray(p, float) for p in quad)
    at = lambda u, v: tuple((a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v)
    wide = 1 + uneven * 2 * (hash2(np.arange(rows), 0, seed) - 0.5)
    edge = np.concatenate([[0], np.cumsum(wide)]) / wide.sum()
    out = []
    for k in range(rows):
        shift = (0.5 if k % 2 else 0) + 0.3 * float(hash2(k, 1, seed)) if across > 1 else 0
        joints = [0, *(v for v in ((j + 1 - shift) / across for j in range(across + 1)) if 0.35 / across < v < 1 - 0.35 / across), 1]
        for j, (v0, v1) in enumerate(zip(joints, joints[1:])):
            out.append(((at(edge[k], v0), at(edge[k + 1], v0), at(edge[k + 1], v1), at(edge[k], v1)), float(hash2(k, j + 2, seed)), k))
    return out


def cast(points, toward, z=0):
    """창으로 든 볕이 바닥에 떨어지는 자리. 창의 점들을 빛이 가는 방향(dx, dy, dz<0)으로 z까지 밀어 내린다."""
    dx, dy, dz = toward
    if dz >= 0:
        raise ValueError("빛은 아래로 가야 바닥에 닿습니다. toward의 셋째 값은 음수입니다.")
    return [(x + dx * (h - z) / -dz, y + dy * (h - z) / -dz, z) for x, y, h in points]
