"""매달린 것. 두 점 사이에 늘어진 줄과, 바람에 나부끼는 천."""
import numpy as np

from .shape import Shape


def rope(a, b, sag, thick=1):
    """a에서 b까지 늘어진 줄. (도형, 점 목록). 점 목록으로 전구나 등을 매단다."""
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0), sag)) * 2 + 1
    t = np.linspace(0, 1, n)
    xs, ys = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 4 * sag * t * (1 - t)
    px, py = np.floor(xs).astype(int), np.floor(ys).astype(int)
    left, top = px.min(), py.min()
    mask = np.zeros((np.ptp(py) + thick, np.ptp(px) + 1), bool)
    for k in range(thick):
        mask[py - top + k, px - left] = True
    return Shape(int(left), int(top), mask), list(zip(px.tolist(), py.tolist()))


def banner(x, y, w, h, clock, wave=2.0, times=1, phase=0.0, top=True, notch=0):
    """나부끼는 천. top이면 윗변이 매였고 아래로 갈수록 흔들린다. 아니면 왼쪽 변이 매인 깃발이다.
    notch는 갈라진 끝의 깊이다. (도형, 접힌 주름) — 주름은 도형과 같은 크기의 -1, 0, 1이고 명암을 고르는 데 쓴다."""
    pad = int(np.ceil(wave)) + 1
    if top:
        ys, xs = np.mgrid[0:h, 0:w + 2 * pad]
        turn = 2 * np.pi * (ys / max(h, 1) * 0.6 - clock.cycle(times, phase))
        side = np.rint(wave * (ys / max(h - 1, 1)) ** 1.3 * np.sin(turn))
        inside = xs - pad - side
        mask = (inside >= 0) & (inside < w) & (ys < h - notch * (1 - np.abs(inside / max(w - 1, 1) * 2 - 1)))
        fold = np.sin(2 * np.pi * (inside / max(w, 1) * 1.5 + 0.1) + turn * 0.5)
        shape = Shape(int(x) - pad, int(y), mask)
    else:
        ys, xs = np.mgrid[0:h + 2 * pad, 0:w]
        turn = 2 * np.pi * (xs / max(w, 1) * 1.1 - clock.cycle(times, phase))
        side = np.rint(wave * (xs / max(w - 1, 1)) ** 0.8 * np.sin(turn))
        inside = ys - pad - side
        mask = (inside >= 0) & (inside < h) & (xs < w - notch * (1 - np.abs(inside / max(h - 1, 1) * 2 - 1)))
        fold = np.cos(turn)
        shape = Shape(int(x), int(y) - pad, mask)
    return shape, np.sign(fold) * (np.abs(fold) > 0.45)
