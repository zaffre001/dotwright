"""재질과 입체. 재질은 도트마다 색 단계(tone)와 높이(relief)만 정하고, 명암은 칠하지 않는다.

무늬 함수는 (u, v, seed, period)를 받아 (tone, relief)를 돌려준다. tone은 램프에서 몇 칸 옮길지, relief는 앞으로 튀어나온 도트 수다.
period는 배경이 좌우로 이어지는 폭이고, 이어지지 않으면 0이다. u를 cells()로 세면 이음매가 생기지 않는다.
"""
from dataclasses import dataclass, replace
from typing import Callable

import numpy as np

from .color import ramp
from .noise import cells, fbm, hash2, turn, value_noise


def plain(u, v, seed, period):
    return np.zeros(u.shape), np.zeros(u.shape)


@dataclass(frozen=True)
class Material:
    ramp: np.ndarray
    pattern: Callable = plain
    base: float = 0.5  # 램프에서 기본으로 쓰는 위치 (0 어두움 ~ 1 밝음)
    gloss: float = 0.0  # 광택. 해나 등불을 되비추는 자리가 한 면으로 하얗게 뜬다
    through: float = 0.0  # 비침. 뒤에 있는 등불의 빛이 새어 나온다. 천막, 종이, 잎
    unlit: bool = False  # 빛을 계산하지 않고 고른 색 그대로 나간다. 눈송이, 김, 간판

    def shifted(self, amount):
        return replace(self, base=self.base + amount)


def _spread(h, levels):
    """0~1 난수를 -levels~levels 정수로."""
    return np.floor(h * (2 * levels + 1)) - levels


def blotches(cell=7, relief=1.0, amount=0.33):
    def pattern(u, v, seed, period):
        x, nx = cells(u, cell, period)
        n = fbm(x, v / cell, seed, nx=nx)
        return (n > 1 - amount).astype(float) - (n < amount), n * relief
    return pattern


def bricks(w=12, h=6, jitter=0.35, relief=2.0, levels=1):
    def pattern(u, v, seed, period):
        row = np.floor(v / h)
        x, nx = cells(u, w, period)
        x = x + row * 0.5
        col = np.floor(x)
        shift = lambda c: (hash2(turn(c, nx), row, seed) - 0.5) * jitter
        col = np.where(x < col + shift(col), col - 1, np.where(x >= col + 1 + shift(col + 1), col + 1, col))
        joint = ((x - col - shift(col)) * w < 1) | (v - row * h < 1)
        col = turn(col, nx)
        stain, ns = cells(u, 3, period)
        tone = _spread(hash2(col, row, seed + 9), levels) + (value_noise(stain, v / 2, seed + 5, ns) > 0.74)
        return np.where(joint, -2, tone), np.where(joint, 0, relief + hash2(col, row, seed + 3))
    return pattern


def shingles(w=8, h=5, relief=2.5, levels=1):
    """겹쳐 얹은 기와나 너와. 각 줄은 아래쪽이 두껍다."""
    def pattern(u, v, seed, period):
        row = np.floor(v / h)
        x, nx = cells(u, w, period)
        x = x + row * 0.5 + (hash2(row, 0, seed) - 0.5) * 0.4
        col = np.floor(x)
        drop = np.floor(v - row * h)
        joint = (x - col) * w < 1
        tone = _spread(hash2(turn(col, nx), row, seed + 9), levels) - 1.0 * joint
        return tone, np.where(joint, 0, relief * (drop + 1) / h)
    return pattern


def planks(w=7, relief=1.5, vertical=True, levels=1):
    def pattern(u, v, seed, period):
        a, b, across, along = (u, v, period, 0) if vertical else (v, u, 0, period)
        x, nx = cells(a, w, across)
        col = np.floor(x)
        joint = (x - col) * w < 1 if across else a - col * w < 1
        col = turn(col, nx)
        (fine, nf), (long, nl) = cells(a, 1.3, across), cells(b, 11, along)
        grain = value_noise(fine, long + hash2(col, 1, seed) * 40, seed + 3, nf, nl)
        tone = _spread(hash2(col, 0, seed), levels) + (grain > 0.8) - 1.0 * (grain < 0.2)
        return np.where(joint, -2, tone), np.where(joint, 0, relief)
    return pattern


def bark(cell=3.0, relief=2.0):
    def pattern(u, v, seed, period):
        (x, nx), (slow, ns) = cells(u, cell, period), cells(u, 9, period)
        n = value_noise(x, v / (cell * 4) + value_noise(slow, v / 9, seed + 1, ns), seed, nx)
        return (n > 0.72).astype(float) - (n < 0.3), n * relief
    return pattern


def strata(h=9, relief=2.0):
    """흙이 쌓인 층과 박힌 돌."""
    def pattern(u, v, seed, period):
        (slow, ns), (x, nx) = cells(u, 30, period), cells(u, 9, period)
        bend = v + (value_noise(slow, v / 40, seed, ns) - 0.5) * h * 1.6
        layer = np.floor(bend / h)
        n = fbm(x, v / 5, seed + 2, nx=nx)
        tone = _spread(hash2(layer, 0, seed), 1) + (n > 0.68) - 1.0 * (n < 0.32)
        return tone, n * relief
    return pattern


def facets(cell=9, slope=0.55, levels=1):
    """깎인 바위 면. 칸마다 기울기가 다른 평면이다."""
    def pattern(u, v, seed, period):
        x, nx = cells(u, cell, period)
        width = period / nx if period else cell
        cu, cv = np.floor(x), np.floor(v / cell)
        best, tone, relief = np.full(u.shape, np.inf), np.zeros(u.shape), np.zeros(u.shape)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                gx, gy = turn(cu + dx, nx), cv + dy
                px, py = (cu + dx + hash2(gx, gy, seed)) * width, (gy + hash2(gx, gy, seed + 1)) * cell
                dist = np.hypot(u - px, (v - py) * 1.2)
                near = dist < best
                sx, sy = hash2(gx, gy, seed + 2) - 0.5, hash2(gx, gy, seed + 3) - 0.4
                best = np.where(near, dist, best)
                tone = np.where(near, _spread(hash2(gx, gy, seed + 4), levels), tone)
                relief = np.where(near, cell * 0.5 + 2 * slope * ((u - px) * sx + (v - py) * sy), relief)
        return tone, relief
    return pattern


def tufts(h=5):
    """풀잎처럼 세로로 갈라진 결."""
    def pattern(u, v, seed, period):
        x, nx = cells(u, 1.6, period)
        n = value_noise(x, v / h, seed, nx)
        return (n > 0.66).astype(float) - (n < 0.34), n * 1.5
    return pattern


# ---- 입체: 도형 전체의 높이 -------------------------------------------------------------------------------------------

def dome(height):
    """가운데가 볼록한 덩어리."""
    def form(shape):
        ys, xs = np.mgrid[0:shape.h, 0:shape.w]
        nx, ny = (xs + 0.5) / shape.w * 2 - 1, (ys + 0.5) / shape.h * 2 - 1
        return height * np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    return form


def cylinder(height, upright=True):
    """줄마다 폭을 재서 둥글린다. 굵기가 변하는 기둥에도 맞는다."""
    def form(shape):
        mask = shape.mask if upright else shape.mask.T
        n = mask.shape[1]
        any_ = mask.any(axis=1)
        lo = np.where(any_, mask.argmax(axis=1), 0)
        hi = np.where(any_, n - mask[:, ::-1].argmax(axis=1), n)
        t = (np.arange(n)[None, :] + 0.5 - lo[:, None]) / np.maximum(hi - lo, 1)[:, None] * 2 - 1
        out = height * np.sqrt(np.clip(1 - t * t, 0, 1))
        return out if upright else out.T
    return form


def bevel(width, height=None):
    """가장자리에서 width 도트까지 비스듬히 올라온다."""
    def form(shape):
        left, depth = np.pad(shape.mask, 1), np.zeros(shape.mask.shape)
        for _ in range(int(width)):
            depth += left[1:-1, 1:-1]
            left[1:-1, 1:-1] &= left[:-2, 1:-1] & left[2:, 1:-1] & left[1:-1, :-2] & left[1:-1, 2:]
        return depth * ((height or width) / width)
    return form


def matte(color):
    """흰 빛 아래에서 이 색으로 보이는 재질. 공간의 빛(Rays)을 받아 밝기와 빛깔이 달라진다."""
    return Material(ramp(color, steps=1), base=0)


def paper(color):
    """빛을 따지지 않고 이 색 그대로 나오는 재질. 면의 색을 손으로 정하는 장면에 쓴다."""
    return Material(ramp(color, steps=1), base=0, unlit=True)
