"""공간에서 계산하는 빛. 면마다 (오른쪽, 안쪽, 위)의 자리를 기억해 두었다가 해, 창, 등불에서 오는 빛을 도트마다 잰다.

재는 것은 정밀하게, 칠하는 것은 면으로 한다. 잰 빛을 몇 단계로 나누고, 한 면에서 같은 단계인 도트는 모두 한 색이 된다.
그래서 볕의 가장자리, 책상 밑의 그늘, 볕이 닿은 바닥이 둘레를 데우는 빛까지 나오면서도 번지거나 점으로 흩어지지 않는다.
"""
from dataclasses import dataclass, field

import numpy as np

from .color import from_oklab, luminance, rgb, to_oklab
from .light import Light, blur
from .palette import tidy

_CHUNK = 1 << 22  # 한 번에 재는 (도트 x 물건)의 수


def hue(color):
    """세기를 뺀 빛깔. 밝기가 1이 되게 맞춘다."""
    c = rgb(color)
    return c / max(luminance(c), 1e-6)


def facing(d, n):
    """면이 빛 쪽을 보는 정도. 방향이 없는 것(세운 그림)은 둥글다고 보고 어느 쪽에서 와도 절반 남짓 받는다."""
    return np.where((n * n).sum(1) > 0, np.clip((d * n).sum(1), 0, 1), 0.6)


def _spread(level, inside):
    """빈 곳(-1)에 합쳐진 조각을 옆의 단계로 메운다. 면의 가장자리에 닿은 작은 띠가 되살아나지 않는다."""
    level = level.copy()
    while True:
        around = np.pad(level, 1, constant_values=-1)
        near = np.max([around[1:-1, :-2], around[1:-1, 2:], around[:-2, 1:-1], around[2:, 1:-1]], axis=0)
        fill = inside & (level < 0) & (near >= 0)
        if not fill.any():
            return np.maximum(level, 0)
        level[fill] = near[fill]


def ease(light):
    """아주 밝은 빛을 눌러 색이 하얗게 타거나 노랗게 뭉개지지 않게 한다."""
    much = np.maximum(luminance(light), 1e-6)
    held = np.where(much < 0.9, much, 0.9 + 0.75 * (1 - np.exp(-(np.maximum(much, 0.9) - 0.9) / 0.75)))
    light = light * (held / much)[:, None]
    return light + (held[:, None] - light) * np.clip((much - 0.9) / 2, 0, 0.5)[:, None]


@dataclass(frozen=True)
class Bulb:
    """등불, 촛불, 아궁이. (x, y, z)는 공간의 자리, reach는 빛이 닿는 거리."""
    x: float
    y: float
    z: float
    color: str = "#ffc070"
    reach: float = 120
    strength: float = 1.2


@dataclass(frozen=True)
class Ball:
    """둥근 것(위에서 본 나무, 바위)이 그늘을 드리우게 한다. r은 (x, y, z)의 반지름 셋."""
    x: float
    y: float
    z: float
    r: tuple


@dataclass(frozen=True)
class Shine:
    """빛을 되쏘는 면. 거울, 물, 놋쟁반. quad는 네 점이고 볕과 등불을 받아 맞은편 벽이나 천장에 빛 조각을 던진다.
    ripple에 clock을 주면 물이다. 되쏜 빛이 흔들리는 그물 무늬가 된다. lamps는 등불을 되쏘는 정도다. 밤의 벽에 고리 얼룩이 남으면 0으로 낮춘다."""
    quad: tuple
    strength: float = 0.45
    ripple: object = None
    lamps: float = 1.0

    def frame(self):
        o, a, _, b = (np.asarray(q, float) for q in self.quad)
        n = np.cross(a - o, b - o)
        return o, a - o, b - o, n / np.linalg.norm(n)

    def hit(self, p, e):
        """p에서 e 쪽으로 가다 이 면에 닿는 곳. (거리, 자리, 닿는가)"""
        o, a, b, n = self.frame()
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((o - p) @ n) / (e @ n)
        t = np.where(np.isfinite(t), t, -1.0)
        q = p + t[:, None] * e
        u, v = (q - o) @ a / (a @ a), (q - o) @ b / (b @ b)
        return t, q, (t > 1) & (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)

    def web(self, q):
        """물결이 모은 빛의 세기 (N,). 잔물결 사이의 밝은 그물이다."""
        if self.ripple is None:
            return np.ones(len(q))
        o, a, b, _ = self.frame()
        x, y = (q - o) @ a / np.linalg.norm(a), (q - o) @ b / np.linalg.norm(b)
        one = self.ripple.noise(x / 13, y / 8, 3, 0, 31)
        two = self.ripple.noise(x / 9 + 5, y / 6, 2, 0.4, 32)
        return (np.abs(one + 0.5 * two - 0.75) < 0.085).astype(float)


@dataclass
class Rays:
    """장면의 빛 하나. Scene(..., rays=Rays(view, ...))로 준다.

    view: 시점. toward: 볕이 가는 방향 (오른쪽, 안쪽, 위). 위는 음수다. sun: 볕의 색, 비우면 해가 없다.
    windows: 볕과 하늘빛이 드는 구멍. 하나가 네 점이다. 창살의 그림자를 원하면 유리 한 장마다 하나씩 준다. 비우면 바깥이라 하늘이 트여 있다.
    shade, dim: 그늘의 색과 세기. 1이면 고른 색 그대로 보인다. 볕을 특별하게 하려면 낮춘다.
    tint: 창으로 드는 하늘빛의 색. 비우면 shade와 같다. 노을이면 주황을 주어 창 가까운 벽부터 방이 물들게 한다.
    sky: 창으로 드는 하늘빛의 세기. bounce: 볕이 닿은 곳이 둘레를 데우는 세기. air: 공기에 뜬 빛줄기의 세기.
    step: 빛을 나누는 폭. 크면 면이 넓고 적어진다.
    adapt: tint를 준 방에서 눈이 그 빛깔에 익숙해지는 정도. 0이면 노을빛이 청록을 회색으로 덮고, 0.45면 노을 속에서도 청록은 청록이다.
    shift: 그늘은 shade 쪽으로, 볕은 sun 쪽으로 색상이 옮겨 가는 정도. 0이면 같은 색이 밝고 어두워지기만 한다."""
    view: object
    toward: tuple = (0.8, -0.35, -1)
    sun: str = "#ffe0a8"
    power: float = 1.2
    windows: tuple = ()
    bulbs: tuple = ()
    shade: str = "#a8b0d8"
    dim: float = 0.5
    tint: str = None
    sky: float = 1.0
    bounce: float = 1.0
    air: float = 0.0
    step: float = 0.1
    adapt: float = 0.45
    shift: float = 1.0
    solids: list = field(default_factory=list)  # 손으로 더하는 가리개. (x, y, z, w, d, h) 또는 Ball
    shines: tuple = ()  # 빛을 되쏘는 면(Shine)
    relief: np.ndarray = None  # 위에서 본 지도의 높이. [줄, 칸]이 땅(솟기 전)의 자리다

    def __post_init__(self):
        away = -np.asarray(self.toward, float)
        if self.sun and away[2] <= 0:
            raise ValueError("볕은 아래로 가야 합니다. toward의 셋째 값은 음수입니다.")
        self.away = away / np.linalg.norm(away)

    @property
    def outdoors(self):
        return not self.windows

    def light(self):
        """자리를 모르는 것(나무, 바위벽)이 받을 화면의 빛. 해의 방향을 맞춘다."""
        a, b = np.array(self.view.at(0, 40, 40)), np.array(self.view.at(*(np.array([0, 40, 40]) + self.away * 20)))
        dx, dy = b - a
        return Light(sky=self.shade, ground="#6c6470", key=self.sun or "#ffffff", key_intensity=1.0 if self.sun else 0, azimuth=float(np.degrees(np.arctan2(-dy, dx))),
                     elevation=42, ambient=0.75, occlusion=0.3, bloom=0, bands=8)

    def color(self, albedo, light):
        """재질의 색이 이 빛 아래에서 보이는 색 (..., 3). 밝기만 바뀌지 않고 색상도 옮겨 간다."""
        much = luminance(light)[..., None]
        lab = to_oklab(albedo * (light + (much - light) * self.adapt if self.tint else light))
        way = lambda c: (lambda ab: ab / max(np.hypot(*ab), 0.03))(to_oklab(rgb(c))[1:])
        step, rich = much ** (1 / 2.2), np.hypot(lab[..., 1], lab[..., 2])[..., None]
        ab = lab[..., 1:] + self.shift * (way(self.shade) * 0.016 * np.clip((0.66 - step) / 0.35, 0, 1) + way(self.sun or "#ffd8a0") * 0.014 * np.clip((step - 0.8) / 0.4, 0, 1))
        now = np.maximum(np.hypot(ab[..., 0], ab[..., 1])[..., None], 1e-6)
        lab[..., 1:] = ab * np.maximum(1, 0.2 + 0.8 * rich / now)  # 맞은편 색이 섞여도 탁해지지 않고 색상만 돈다
        return from_oklab(lab)

    def lead(self, p):
        """자리 p에서 으뜸가는 빛. (그쪽을 가리키는 방향, 거리, 색). 없으면 None."""
        if self.sun:
            return self.away, np.inf, self.sun
        if not self.bulbs:
            return None
        d = np.array([self.bulbs[0].x, self.bulbs[0].y, self.bulbs[0].z]) - p
        return d / np.linalg.norm(d), np.linalg.norm(d), self.bulbs[0].color

    def side_of(self, p):
        """화면에서 볼 때 자리 p의 으뜸가는 빛이 있는 쪽 (오른쪽, 아래). 빛이 없으면 위에서 온다."""
        source = self.lead(p)
        if not source:
            return -0.3, -1.0
        (x0, y0), (x1, y1) = self.view.at(*p), self.view.at(*(p + source[0] * min(source[1], 30)))
        return (x1 - x0, y1 - y0) if np.hypot(x1 - x0, y1 - y0) > 1 else (-0.3, -1.0)

    # ── 가리개 ──

    def gather(self, layers):
        """상자로 그린 것은 저절로 빛을 가린다."""
        every = [*self.solids, *(s for layer in layers for s in layer.solids)]
        self._boxes = np.array([s for s in every if not isinstance(s, Ball)], float).reshape(-1, 6)
        self._balls = [s for s in every if isinstance(s, Ball)]

    def blocked(self, p, d, far=np.inf):
        """p (N, 3)에서 d 쪽으로 far까지 가는 길에 가리는 것이 있는가. d와 far는 하나이거나 도트마다 다르다."""
        d = np.broadcast_to(np.asarray(d, float), p.shape)
        far = np.broadcast_to(np.asarray(far, float), len(p))
        hit = np.zeros(len(p), bool)
        size = max(_CHUNK // max(len(self._boxes), 1), 1)
        with np.errstate(divide="ignore", invalid="ignore"):
            for i in range(0, len(p) if len(self._boxes) else 0, size):
                a, v = p[i:i + size, None], 1 / np.where(np.abs(d[i:i + size, None]) < 1e-9, 1e-9, d[i:i + size, None])
                t0, t1 = (self._boxes[None, :, :3] - a) * v, (self._boxes[None, :, :3] + self._boxes[None, :, 3:] - a) * v
                near, last = np.minimum(t0, t1).max(-1), np.maximum(t0, t1).min(-1)
                hit[i:i + size] = ((near < last) & (last > 1e-3) & (near < far[i:i + size, None])).any(1)
        for ball in self._balls:
            r = np.asarray(ball.r, float)
            o, v = (p - (ball.x, ball.y, ball.z)) / r, d / r
            a, b, c = (v * v).sum(1), (o * v).sum(1), (o * o).sum(1) - 1
            root = b * b - a * c
            t = (-b + np.sqrt(np.maximum(root, 0))) / a
            hit |= (root > 0) & (t > 1e-3) & ((-b - np.sqrt(np.maximum(root, 0))) / a < far)
        return hit

    def _under(self, p):
        """높이 지도에서 해 쪽에 더 높은 땅이 있는가."""
        if self.relief is None:
            return np.zeros(len(p), bool)
        h, w = self.relief.shape
        flat = np.hypot(*self.away[:2])
        step, climb, hit = self.away[:2] / max(flat, 1e-6), self.away[2] / max(flat, 1e-6), np.zeros(len(p), bool)
        for t in range(1, int(np.ceil(self.relief.max() / max(climb, 1e-6))) + 1):
            x, y = p[:, 0] + step[0] * t, p[:, 1] + step[1] * t
            row = np.clip(np.floor(h - y).astype(int), 0, h - 1)
            hit |= self.relief[row, np.clip(np.floor(x).astype(int), 0, w - 1)] > p[:, 2] + climb * t + 0.5
        return hit

    # ── 볕 ──

    def _through(self, p):
        """p에서 해를 볼 때 창을 지나는가."""
        if self.outdoors:
            return np.ones(len(p), bool)
        seen = np.zeros(len(p), bool)
        for quad in self.windows:
            o, a, _, b = (np.asarray(q, float) for q in quad)
            e, f = a - o, b - o
            n = np.cross(e, f)
            slant = self.away @ n
            if abs(slant) < 1e-9:
                continue
            t = ((o - p) @ n) / slant
            q = p + t[:, None] * self.away - o
            u, v = q @ e / (e @ e), q @ f / (f @ f)
            seen |= (t > -0.01) & (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
        return seen

    def sunny(self, p, n=None):
        """볕이 닿는 정도 (N,). n은 면의 방향이다. 비우면 닿는지만 본다."""
        if not self.sun:
            return np.zeros(len(p))
        face = np.ones(len(p)) if n is None else facing(self.away[None], n)
        on = face > 0.02
        on[on] = self._through(p[on])
        on[on] = ~self.blocked(p[on], self.away)
        on[on] = ~self._under(p[on])
        return face * on

    # ── 고른 빛 ──

    def _open(self, p, n):
        """둘레가 막힌 정도에 따라 그늘이 깊어진다. 면 위의 반구로 빛을 열여섯 갈래 보내 본다."""
        n = np.where((n * n).sum(1, keepdims=True) > 0, n, [[0.0, 0.0, 1.0]])
        k = np.arange(16) + 0.5
        z, turn = 1 - k / 16 * 0.92, k * 2.399963
        side = np.sqrt(1 - z * z)
        local = np.stack([side * np.cos(turn), side * np.sin(turn), z], 1)
        up = np.where(np.abs(n[:, 2:]) < 0.9, [[0.0, 0, 1]], [[1.0, 0, 0]])
        a = np.cross(up, n)
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        b = np.cross(n, a)
        free = np.zeros(len(p))
        for u, v, w in local:
            free += w * ~self.blocked(p, u * a + v * b + w * n, 46)
        return free / local[:, 2].sum()

    def _panes(self, p, n):
        """창에서 드는 하늘빛 (N,). 창 가까이는 밝고 구석은 어둡다."""
        total = np.zeros(len(p))
        for quad in self.windows:
            o, a, _, b = (np.asarray(q, float) for q in quad)
            e, f = a - o, b - o
            cross = np.cross(e, f)
            size = np.linalg.norm(cross)
            for u in (1 / 6, 0.5, 5 / 6):
                for v in (1 / 6, 0.5, 5 / 6):
                    d = o + u * e + v * f - p
                    far = np.linalg.norm(d, axis=1) + 1e-6
                    d /= far[:, None]
                    part = facing(d, n) * np.abs(d @ cross) / size * size / 9 / (np.pi * (far ** 2 + 900))  # 창에 바짝 붙은 벽이 동그랗게 타지 않게 한다
                    on = part > 0.004
                    part[on] *= ~self.blocked(p[on], d[on], far[on] - 1)
                    total += part * on
        return total

    def _bulb(self, p, n, bulb, shadows=True):
        d = np.array([bulb.x, bulb.y, bulb.z]) - p
        far = np.linalg.norm(d, axis=1) + 1e-6
        d /= far[:, None]
        toward = facing(d, n)
        part = bulb.strength * (0.25 + 0.75 * toward) * (toward > 0) * np.clip(1 - (far / bulb.reach) ** 2, 0, 1) ** 2
        on = part > 0.01
        if shadows:
            part[on] *= ~self.blocked(p[on], d[on], far[on] - 3)
        return part * on

    def _bounce(self, p, n, sun, albedo, area):
        """볕이 닿은 자리들이 다시 등불이 되어 둘레를 비춘다."""
        lit = np.flatnonzero(sun > 0.05)
        if not len(lit) or not self.bounce:
            return np.zeros((len(p), 3))
        some = lit[np.linspace(0, len(lit) - 1, min(len(lit), 90)).astype(int)]
        glow = albedo[some] * hue(self.sun) * (sun[some] * self.power * area[some] * len(lit) / len(some))[:, None]
        out = np.zeros((len(p), 3))
        for q, m, g in zip(p[some], n[some], glow):
            d = q - p
            far2 = (d * d).sum(1) + 1e-6
            d /= np.sqrt(far2)[:, None]
            out += (facing(d, n) * np.clip(-(d @ m), 0, 1) / (np.pi * (far2 + 200)))[:, None] * g
        return out * self.bounce

    def _glint(self, p, n):
        """거울과 물이 되쏜 빛 (N, 3). 볕이 면에 닿아 꺾여 오는 길이 트인 곳만 밝다."""
        out = np.zeros((len(p), 3))
        for s in self.shines:
            o, *_, m = s.frame()
            sources = [(None, hue(self.sun) * self.power)] if self.sun else []
            sources += [(np.array([b.x, b.y, b.z]), hue(b.color) * b.strength * s.lamps) for b in self.bulbs if s.lamps]
            for at, color in sources:
                side = (self.away if at is None else at - o) @ m
                if abs(side) < 1e-6:
                    continue
                if at is None:
                    e = np.broadcast_to(self.away - 2 * (self.away @ m) * m, p.shape)
                else:  # 등불은 거울 뒤의 맞은편에 하나 더 있는 것처럼 비친다
                    e = at - 2 * side * m - p
                    e = e / (np.linalg.norm(e, axis=1)[:, None] + 1e-9)
                face = facing(e, n)
                on = ((p - o) @ m * side > 0) & (face > 0.03)
                if not on.any():
                    continue
                t, q, ok = s.hit(p[on], e[on])
                k = np.flatnonzero(on)[ok]
                t, q = t[ok], q[ok]
                up = q + m * np.sign(side) * 0.8
                clear = ~self.blocked(p[k], e[k], t - 1.5)
                if at is None:
                    clear &= self.sunny(up) > 0
                    fall = 1.0
                else:
                    d = at - up
                    far = np.linalg.norm(d, axis=1)
                    clear &= ~self.blocked(up, d / far[:, None], far - 3)
                    fall = np.clip(1 - ((t + far) / 160) ** 2, 0, 1)
                out[k] += (clear * s.web(q) * face[k] * s.strength * fall)[:, None] * color
        return out

    def _cut(self, light, sides, known):
        """되쏜 빛을 면마다 두 단계로 나누고 작은 조각을 지운다."""
        level, out = np.zeros(known.shape, int), np.zeros((*known.shape, 3))
        much = luminance(light)
        if much.max() < 0.02:
            return light * 0
        level[known] = np.where(much < 0.04, 0, np.where(much < 0.45 * much.max(), 1, 2))
        gray, side = np.repeat(np.linspace(0, 1, 3)[:, None], 3, 1), np.where(known, sides, 0)
        for name in np.unique(side[level > 0]):
            m = known & (side == name)
            level[m] = np.maximum(tidy(np.where(m, level, -1), np.zeros(m.shape, bool), gray, small=6), 0)[m]
        flat, tint = level[known], light.sum(0) / max(much.sum(), 1e-9)
        return np.where(flat == 0, 0, np.where(flat == 1, 0.3, 0.75) * much.max())[:, None] * tint

    # ── 모으기 ──

    def on(self, layer):
        """레이어가 받는 빛. ((H, W, 3) 빛, (H, W, 3) 으뜸가는 빛이 없을 때의 빛, 자리를 아는 도트)"""
        known = layer.mask & (layer.side > 0) & ~layer.unlit
        full, dusk = np.zeros((*known.shape, 3)), np.zeros((*known.shape, 3))
        if not known.any():
            return full, dusk, known
        p, n = layer.spot[known].astype(float), layer.turned[known].astype(float)
        off = p + n * 0.8
        sun = self.sunny(off, n)
        free = self._open(off, n)
        soft = hue(self.shade) * (self.dim * (0.45 + 0.55 * free) * (0.86 + 0.14 * n[:, 2] + 0.1 * n[:, 0]))[:, None]  # 왼쪽 벽과 오른쪽 벽의 밝기를 갈라 모서리가 보이게 한다
        if not self.outdoors:
            soft = soft + hue(self.tint or self.shade) * (self._panes(off, n) * 2.2 * self.sky)[:, None]
        if self.outdoors and self.sun:  # 볕을 받은 땅이 그늘진 벽을 아래에서 데운다
            soft = soft + hue(self.sun) * (0.13 * self.bounce * (1 - np.abs(n[:, 2])) * free)[:, None]
        soft = self._upright(soft + self._bounce(p, n, sun, layer.albedo[known], layer.grain[known].astype(float)), p, n, layer.side[known])
        bulbs = [hue(b.color) * self._bulb(off, n, b)[:, None] for b in self.bulbs]
        warm = sum(bulbs, np.zeros((len(p), 3)))
        rest = soft + (warm - bulbs[0] if bulbs and not self.sun else warm)
        walls = np.unique(layer.side[known][np.abs(n[:, 2]) < 0.1])
        full[known] = self._flat(soft + warm, sun, layer.side, known, walls)
        dusk[known] = self._flat(rest, np.zeros(len(p)), layer.side, known, walls)
        if self.shines:
            glint = self._cut(self._glint(off, n), layer.side, known)
            full[known] += glint
            dusk[known] += glint * 0.4
        return full, dusk, known

    @staticmethod
    def _upright(light, p, n, side):
        """벽에 고르게 드는 빛은 위아래로 편다. 단계로 나눌 때 벽에 둥근 얼룩이 남지 않고, 창에서 멀어지는 세로 면이 된다."""
        wall = (np.abs(n[:, 2]) < 0.1) & ((n * n).sum(1) > 0)
        if not wall.any():
            return light
        along = np.floor((p[wall, 1] * n[wall, 0] - p[wall, 0] * n[wall, 1]) / 6).astype(int)
        _, group = np.unique(np.stack([side[wall], along]), axis=1, return_inverse=True)
        group = group.ravel()
        out, count = light.copy(), np.bincount(group)
        out[wall] = np.stack([(np.bincount(group, light[wall, k]) / count)[group] for k in range(3)], 1)
        return out

    def _even(self, soft, sun, sides, known, walls=()):
        """면마다 빛을 안에서 고르게 펴고 단계를 나눈 뒤, 작은 섬을 둘레에 합친다. (고른 빛, 단계, 볕)"""
        wide, level, lit = np.zeros((*known.shape, 3)), np.zeros(known.shape, int), np.zeros(known.shape)
        wide[known], lit[known] = soft, sun
        steps = lambda a: np.rint(np.maximum(luminance(a), 1e-4) ** (1 / 2.2) / self.step).astype(int)
        level[known] = steps(soft)
        names, count = np.unique(sides[known], return_counts=True)
        for name in names[count > 80]:
            on = known & (sides == name)
            ys, xs = np.nonzero(on)
            box = np.s_[max(ys.min() - 1, 0):ys.max() + 2, max(xs.min() - 1, 0):xs.max() + 2]
            m = on[box]
            weight = np.maximum(blur(m.astype(float), 9), 1e-6)[..., None]
            smooth = blur(wide[box] * m[..., None], 9) / weight
            few = steps(smooth)
            low = few[m].min()
            gray = lambda n: np.repeat(np.linspace(0, 1, n)[:, None], 3, 1)
            merged = tidy(np.where(m, few - low, -1), np.zeros(m.shape, bool), gray(few[m].max() - low + 1), small=max(40, int(m.sum() * (0.12 if name in walls else 0.03))))  # 넓은 면일수록 큰 얼룩만 남긴다. 벽의 좁은 세로 띠는 창 위아래에 빛기둥처럼 남는다
            few = np.where(m, _spread(merged, m) + low, few)
            top = lit[box][m].max()
            if top > 0:
                sunny = tidy(np.where(m, (lit[box] > 0).astype(int), -1), np.zeros(m.shape, bool), gray(2), small=9)
                lit[box][m] = np.where(sunny >= 0, sunny, lit[box] > 0)[m] * top
            wide[box][m], level[box][m] = smooth[m], few[m]
        return wide[known], level[known], lit[known]

    def _flat(self, soft, sun, sides, known, walls=()):
        """빛을 단계로 나누고, 같은 면의 같은 단계를 한 색으로 편다."""
        soft, level, sun = self._even(soft, sun, sides, known, walls)
        side, lit = sides[known], np.rint(sun * 20).astype(int)
        _, group = np.unique(np.stack([side, level, lit]), axis=1, return_inverse=True)
        group = group.ravel()
        count = np.bincount(group)
        flat = np.stack([(np.bincount(group, soft[:, k]) / count)[group] for k in range(3)], 1)
        return ease(flat + hue(self.sun or "#ffffff") * (sun * self.power)[:, None])

    def shafts(self, layer_spot, layer_known, size):
        """공기에 뜬 빛줄기 (H, W, 3). 눈에서 면까지 가는 길에 볕을 지난 길이를 재서 세 단계로 나눈다."""
        if not (self.air and self.sun and self.windows):
            return None
        h, w = size
        sx, sy = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
        start, away = self.view.ray(sx.ravel(), sy.ravel())
        far = np.where(layer_known.ravel(), ((layer_spot.reshape(-1, 3) - start) * away).sum(1) / (away * away).sum(1), 0)
        near, count, length = self.view.close, 90, np.zeros(h * w)
        for k in range(count):
            u = near + (far - near) * (k + 0.5) / count
            length += self._through(start + u[:, None] * away)
        length *= np.maximum(far - near, 0) / count * np.linalg.norm(away, axis=1)
        if not (length > 1).any():
            return None
        length = blur(length.reshape(h, w), 3)
        level = np.clip(np.rint(length / np.percentile(length[length > 1], 90) * 3), 0, 3).astype(int)
        level = np.maximum(tidy(level, np.zeros((h, w), bool), np.repeat(np.linspace(0, 1, 4)[:, None], 3, 1), small=60), 0) / 3
        return level[..., None] * hue(self.sun) * self.air
