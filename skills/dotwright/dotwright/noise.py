"""시드가 같으면 항상 같은 값을 내는 노이즈. 전역 난수를 쓰지 않는다."""
import numpy as np


def smoothstep(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def hash2(x, y, seed=0):
    """정수 좌표마다 고정된 0~1 값."""
    n = (np.asarray(x, dtype=np.int64) * 374761393 + np.asarray(y, dtype=np.int64) * 668265263 + np.asarray(seed, dtype=np.int64) * 974634777) & 0xFFFFFFFF
    n = np.asarray(n, dtype=np.uint64)  # 32비트 수끼리의 곱이 넘치지 않는다
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 15)) & 0xFFFFFF) / 0x1000000


def cells(x, size, period=0):
    """x를 size 간격의 칸으로 센다. (칸 단위 좌표, 한 바퀴의 칸 수)를 준다.

    period(도트)가 있으면 칸이 한 바퀴에 딱 맞게 들어가도록 size를 조금 바꾼다. 칸 수를 노이즈에 넘기면 끝과 처음이 이어진다.
    """
    if not period:
        return x / size, None
    count = np.maximum(np.rint(period / size), 1).astype(np.int64)
    return x * count / period, count


def turn(cell, count):
    """한 바퀴를 넘은 칸 번호를 되돌린다. count가 None이면 이어지지 않는 무늬다."""
    return cell if count is None else np.mod(cell, count)


def value_noise(x, y, seed=0, nx=None, ny=None):
    """0~1 노이즈. nx, ny는 그 방향으로 몇 칸마다 되풀이할지 정한다."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    x0, x1, y0, y1 = turn(ix, nx), turn(ix + 1, nx), turn(iy, ny), turn(iy + 1, ny)
    top = hash2(x0, y0, seed) * (1 - fx) + hash2(x1, y0, seed) * fx
    bottom = hash2(x0, y1, seed) * (1 - fx) + hash2(x1, y1, seed) * fx
    return top * (1 - fy) + bottom * fy


def fbm(x, y, seed=0, octaves=3, nx=None):
    total, amp, norm = 0.0, 1.0, 0.0
    for k in range(octaves):
        total = total + amp * value_noise(np.asarray(x) * 2 ** k, np.asarray(y) * 2 ** k, seed + k * 101, None if nx is None else nx * 2 ** k)
        norm += amp
        amp *= 0.5
    return total / norm
