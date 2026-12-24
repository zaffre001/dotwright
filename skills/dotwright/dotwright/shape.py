"""도형: 어느 도트를 칠할지 정하는 마스크."""
from dataclasses import dataclass

import numpy as np

from .noise import value_noise


@dataclass(frozen=True)
class Shape:
    x: int
    y: int
    mask: np.ndarray
    lies: object = None  # 공간의 어느 면에 놓였는가. 시점(View)이 만든 도형에만 있다

    @property
    def w(self):
        return self.mask.shape[1]

    @property
    def h(self):
        return self.mask.shape[0]

    def grid(self):
        """마스크 도트들의 화면 좌표 (x, y)."""
        return np.meshgrid(np.arange(self.w) + self.x, np.arange(self.h) + self.y)

    def moved(self, dx, dy=0):
        return Shape(self.x + int(dx), self.y + int(dy), self.mask)

    def inner(self, r, wobble=0.0, seed=0):
        """가장자리에서 r도트 넘게 들어간 안쪽. 얕은 물과 깊은 물, 풀밭의 한가운데처럼 면 안에 띠를 만든다.
        wobble을 주면 띠의 폭이 자리마다 그만큼 달라진다. 그림의 끝은 가장자리로 치지 않는다."""
        xs, ys = self.grid()
        need = r + (value_noise(xs / 19, ys / 19, seed) - 0.5) * 2 * wobble
        far, m, k = np.zeros(self.mask.shape), self.mask, 0
        while m.any() and k <= r + wobble:
            far += m
            p, k = np.pad(m, 1, mode="edge"), k + 1
            m = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
            if k % 2:  # 마름모로 깎이지 않게 한 번 걸러 모서리까지 본다
                m = m & p[:-2, :-2] & p[2:, 2:] & p[:-2, 2:] & p[2:, :-2]
        return Shape(self.x, self.y, self.mask & (far > need), self.lies)

    def grown(self, r):
        """사방으로 r도트 부풀린 도형. 섬 둘레의 거품처럼 두르는 것에 쓴다. 이것을 먼저 칠하고 그 위에 본래의 도형을 칠한다."""
        r = int(r)
        src = np.pad(self.mask, 2 * r)
        out = np.zeros((self.h + 2 * r, self.w + 2 * r), bool)
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r + 1:
                    out |= src[r + dy:r + dy + out.shape[0], r + dx:r + dx + out.shape[1]]
        return Shape(self.x - r, self.y - r, out)

    def _aligned(self, other):
        x0, y0 = min(self.x, other.x), min(self.y, other.y)
        x1, y1 = max(self.x + self.w, other.x + other.w), max(self.y + self.h, other.y + other.h)
        out = []
        for s in (self, other):
            m = np.zeros((y1 - y0, x1 - x0), bool)
            m[s.y - y0:s.y - y0 + s.h, s.x - x0:s.x - x0 + s.w] = s.mask
            out.append(m)
        return x0, y0, out

    def __or__(self, other):
        x0, y0, (a, b) = self._aligned(other)
        return Shape(x0, y0, a | b, self.lies if self.lies == other.lies else None)

    def __and__(self, other):
        x0, y0, (a, b) = self._aligned(other)
        return Shape(x0, y0, a & b, self.lies or other.lies)

    def __sub__(self, other):
        x0, y0, (a, b) = self._aligned(other)
        return Shape(x0, y0, a & ~b, self.lies)

    def rough(self, amp=2.0, cell=5.0, seed=0):
        """가장자리를 불규칙하게 만든다. amp는 흔들리는 폭, cell은 요철 하나의 크기(도트)."""
        pad = int(np.ceil(amp))
        src = np.pad(self.mask, pad * 2)
        ys, xs = np.mgrid[pad:src.shape[0] - pad, pad:src.shape[1] - pad]
        wx, wy = xs + self.x, ys + self.y
        dx = (value_noise(wx / cell, wy / cell, seed) - 0.5) * 2 * amp
        dy = (value_noise(wx / cell, wy / cell, seed + 57) - 0.5) * 2 * amp
        return Shape(self.x - pad, self.y - pad, src[np.rint(ys + dy).astype(int), np.rint(xs + dx).astype(int)])


def rect(x, y, w, h):
    return Shape(int(x), int(y), np.ones((int(h), int(w)), bool))


def ellipse(cx, cy, rx, ry):
    x0, y0 = int(np.floor(cx - rx)), int(np.floor(cy - ry))
    xs, ys = np.meshgrid(np.arange(x0, int(np.ceil(cx + rx)) + 1), np.arange(y0, int(np.ceil(cy + ry)) + 1))
    return Shape(x0, y0, ((xs + 0.5 - cx) / rx) ** 2 + ((ys + 0.5 - cy) / ry) ** 2 <= 1)


def polygon(*points):
    pts = np.asarray(points, dtype=float)
    x0, y0 = np.floor(pts.min(axis=0)).astype(int)
    x1, y1 = np.ceil(pts.max(axis=0)).astype(int)
    xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
    inside = np.zeros(xs.shape, bool)
    for (ax, ay), (bx, by) in zip(pts, np.roll(pts, -1, axis=0)):
        if ay != by:
            inside ^= ((ay > ys) != (by > ys)) & (xs < (bx - ax) * (ys - ay) / (by - ay) + ax)
    return Shape(int(x0), int(y0), inside)


def limb(x0, y0, x1, y1, r0, r1):
    """굵기가 변하는 막대. 가지나 기둥에 쓴다."""
    pad = max(r0, r1) + 1
    left, top = int(np.floor(min(x0, x1) - pad)), int(np.floor(min(y0, y1) - pad))
    xs, ys = np.meshgrid(np.arange(left, int(np.ceil(max(x0, x1) + pad))) + 0.5,
                         np.arange(top, int(np.ceil(max(y0, y1) + pad))) + 0.5)
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
    return Shape(left, top, np.hypot(xs - x0 - dx * t, ys - y0 - dy * t) <= r0 + (r1 - r0) * t)


def below(top, bottom, x0=0):
    """열마다 위쪽 선(top)이 주어진 땅. top은 x0부터 한 도트 간격의 y 값이다."""
    top = np.rint(np.asarray(top)).astype(int)
    y0 = int(top.min())
    ys = np.arange(y0, int(bottom))[:, None]
    return Shape(int(x0), y0, ys >= top[None, :])
