"""캐릭터가 주인공인 그림의 배경. 면의 수를 먼저 정하고 칠한다. 원칙은 docs/background.md의 "화면에 앞과 뒤를 둔다"를 본다."""
import numpy as np

from .noise import hash2, value_noise
from .palette import tidy
from .shape import Shape


def flat(shape):
    """한 면으로 묶는 번호. paint의 face에 준다. 빛을 계산하되 면 전체가 고르게 받는다."""
    return np.zeros(shape.mask.shape, int)


def treetops(width, low, tops, step=16, seed=0):
    """먼 숲의 윗선. tops는 나무 꼭대기의 (가장 높은 y, 흔들리는 폭)이다. 나무마다 높이와 좌우의 비탈이 다르고, 두 도트씩 계단을 이룬다."""
    x, line = np.arange(width), np.full(width, float(low))
    for k in range(width // step + 1):
        at, top = k * step + 12 * hash2(k, 0, seed) - 4, tops[0] + tops[1] * hash2(k, 1, seed)
        left, right = 1.7 + 1.9 * hash2(k, 2, seed), 1.7 + 1.9 * hash2(k, 3, seed)
        away = np.abs(x - np.rint(at)) // 2 * 2
        line = np.minimum(line, top + away * np.where(x < at, left, right))
    return np.rint(line)


def lit_edge(mask, light, reach=2):
    """위에서 비추는 빛을 마주 보는 가장자리. light는 빛의 가로 위치다. 빛의 왼쪽에 선 것은 오른쪽이, 오른쪽에 선 것은 왼쪽이 빛난다."""
    up = np.pad(mask, ((reach, 0), (reach, reach)), mode="edge")[:-reach]
    return Shape(0, 0, mask & ~np.where(np.arange(mask.shape[1]) < light, up[:, 2 * reach:], up[:, :-2 * reach]))


def spill(size, *spots, within=None, seed=5):
    """땅에 퍼진 것. size는 (폭, 높이), spots는 (x, y, 가로, 세로) 목록이다. 가장자리로 갈수록 가로로 누운 조각으로 흩어진다. 매끈한 타원으로 오리면 깔개로 보인다."""
    w, h = size
    xs, ys = np.meshgrid(np.arange(w, dtype=float), np.arange(h, dtype=float))
    grain = 0.7 * value_noise(xs / 9, ys / 2.4, seed + 6) + 0.3 * value_noise(xs / 4, ys / 1.4, seed + 1)
    away = np.min([np.hypot((xs - x) / rx, (ys - y) / ry) for x, y, rx, ry in spots], axis=0)
    inside = np.ones((h, w), bool)
    if within is not None:  # 크기가 다른 도형도 받는다
        a, b, c, d = max(within.y, 0), min(within.y + within.h, h), max(within.x, 0), min(within.x + within.w, w)
        inside = np.zeros((h, w), bool)
        inside[a:b, c:d] = within.mask[a - within.y:b - within.y, c - within.x:d - within.x]
    index = np.where(inside, away < 0.55 + 0.9 * grain, -1)
    # 떨어진 부스러기는 이웃에 붙인다. 네 도트만 넘으면 잡픽셀은 아니지만, 빈 땅에 놓이면 부스러기로 보인다.
    return Shape(0, 0, tidy(index, np.zeros((h, w), bool), np.array([[0, 0, 0], [1, 1, 1.0]]), small=12) == 1)
