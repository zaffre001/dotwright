"""공기에 떠다니는 것. 도트마다 시작 시점만 다르고 한 바퀴에 정수 번 지나가므로 끝과 처음이 이어진다. 빛을 받지 않고 고른 색 그대로 나온다."""
import numpy as np

from .color import rgb
from .material import Material
from .noise import hash2
from .shape import Shape


def _ink(color):
    return Material(np.array([rgb(color)]), base=0, unlit=True)


def _dot(layer, x, y, w, h, ink, z):
    layer.paint(Shape(int(np.floor(x)), int(np.floor(y)), np.ones((h, w), bool)), ink, z=z, keep=True, plane=True)


def _fall(layer, count, falls, seed, clear, size, path):
    """떨어지는 것마다 (번호, 지금의 x, y, 난수). path(a, b, c, 내려온 정도, 한 바퀴의 어디)가 자리를 준다.
    falls가 1/2, 1/3이면 여러 바퀴에 걸쳐 내려온다. 같은 길을 나눠 걷는 송이를 그 수만큼 두므로 끝과 처음이 이어진다.
    clear의 네모를 지나는 길은 버리고 다른 길을 고른다. 네모 앞에서 사라지는 것이 아니라 처음부터 그 앞으로 떨어지지 않는다."""
    laps = max(round(1 / falls), 1)
    if abs(falls * laps - max(falls, 1)) > 1e-9 or falls >= 1 and falls != int(falls):
        raise ValueError(f"falls={falls}이면 끝과 처음이 이어지지 않습니다. 1, 2, 3이나 1/2, 1/3로 주세요.")
    boxes = [clear] if clear and np.isscalar(clear[0]) else list(clear or ())
    turns, now = np.linspace(0, 1, 241), layer.clock.cycle()

    def hits(a, b, c, lap):
        down = (b + lap / laps + turns * falls) % 1
        x, y = path(a, b, c, down, turns)
        x = x % layer.width
        return any(((x + size > x0 - 1) & (x < x1 + 1) & (y + size > y0) & (y < y1)).any() for x0, y0, x1, y1 in boxes)

    for k in range(-(-count // laps)):
        b, c = (float(hash2(k, n, seed)) for n in (1, 2))
        a = next((a for a in (float(hash2(k, 0, seed + 977 * luck)) for luck in range(40)) if not boxes or not any(hits(a, b, c, lap) for lap in range(laps))), None)
        for lap in range(laps) if a is not None else ():  # 마흔 번 골라도 비켜 갈 길이 없으면 내리지 않는다
            x, y = path(a, b, c, (b + lap / laps + now * falls) % 1, now)
            yield k, x % layer.width, y, c


def snow(layer, count, color="#f4f4ff", size=1, falls=1, drift=6, seed=0, floor=None, clear=()):
    """눈. size는 송이의 크기(도트), falls는 한 바퀴에 떨어지는 횟수다. 1/2이나 1/3이면 두 바퀴, 세 바퀴에 걸쳐 천천히 내려온다. 가까운 레이어일수록 크고 빠르게, 적게 준다.
    clear는 비울 자리 (왼쪽, 위, 오른쪽, 아래) 하나나 여럿이다. 인물보다 앞에 내리는 눈에는 얼굴이 움직이는 자리를 준다. 송이는 그 앞을 지나지 않는 길로만 떨어진다."""
    ink, span, times = _ink(color), layer.height + 2 * size, max(int(falls), 1)
    path = lambda a, b, c, down, turn: (a * layer.width + drift * np.sin(2 * np.pi * (turn * times + c)) + drift * down, down * span - size)
    for _, x, y, c in _fall(layer, count, falls, seed, clear, size, path):
        if floor is None or y <= floor - 14 * c:  # 저마다 다른 자리에 내려앉는다
            _dot(layer, x, y, size, size, ink, 0)


def rain(layer, count, color="#a8c4e0", long=6, falls=6, slant=0.3, seed=0, clear=()):
    """비. 한 도트 굵기의 짧은 금이다. slant는 한 도트 내려갈 때 옆으로 밀리는 양. clear는 snow와 같은 네모이고, 비는 빨라서 그 앞에서만 그리지 않는다."""
    clock, ink, span = layer.clock, _ink(color), layer.height + 2 * long
    for k in range(count):
        a, b = float(hash2(k, 0, seed)), float(hash2(k, 1, seed))
        y = clock.cycle(falls, b) * span - long
        steps = np.arange(long + int(3 * hash2(k, 2, seed)))
        xs = np.floor(steps * slant).astype(int)
        mask = np.zeros((len(steps), xs.max() + 1), bool)
        mask[steps, xs] = True
        x = int(a * (layer.width + span * slant) - span * slant + y * slant)
        if any(x + mask.shape[1] > x0 and x < x1 and y + len(steps) > y0 and y < y1 for x0, y0, x1, y1 in ([clear] if clear and np.isscalar(clear[0]) else clear)):
            continue
        layer.paint(Shape(x, int(y), mask), ink, keep=True, plane=True)


def petals(layer, count, colors=("#f8c8d8", "#f0a0b8"), falls=1, drift=30, seed=0, clear=()):
    """꽃잎이나 낙엽. 누웠다 섰다 하며 비스듬히 떨어진다. falls와 clear는 snow와 같다."""
    span, times = layer.height + 6, max(int(falls), 1)
    path = lambda a, b, c, down, turn: (a * layer.width + drift * down + 5 * np.sin(2 * np.pi * (3 * turn * times + c)), down * span - 3)
    for k, x, y, c in _fall(layer, count, falls, seed, clear, 3, path):
        flat = layer.clock.wave(4 * times, c) > 0
        _dot(layer, x, y, 3 if flat else 2, 1 if flat else 2, _ink(colors[k % len(colors)]), 0)


def embers(layer, x, y, count, reach=50, spread=14, colors=("#ffd868", "#ff9038"), times=2, seed=0):
    """불티. 불에서 피어올라 식으며 사라진다."""
    clock = layer.clock
    for k in range(count):
        age = clock.cycle(times, float(hash2(k, 0, seed)))
        if age < 0.8:
            side = (hash2(k, 1, seed) - 0.5) * 2 * spread * age + 2 * np.sin(6.3 * (age * 2 + hash2(k, 2, seed)))
            _dot(layer, x + side, y - reach * age, 2 if age < 0.4 else 1, 1, _ink(colors[age >= 0.4]), 0)


def wisp(layer, x, y, tall, color="#e8e4e0", thick=2.4, sway=2.5, wave=13, times=2, phase=0.0, z=0.0):
    """김 한 줄기. 구불거리는 모양이 위로 흘러간다. 밑동과 끝은 가늘다."""
    steps = np.arange(int(tall))
    up = steps / tall
    middle = sway * (0.35 + up) * np.sin(2 * np.pi * (steps / wave - layer.clock.cycle(times, phase)))
    half = thick / 2 * np.sin(np.pi * np.clip(up * 0.92 + 0.08, 0, 1)) ** 0.7
    wide = int(np.ceil(2 * sway + thick)) + 1
    xs = np.arange(-wide, wide + 1)
    mask = np.abs(xs[None, :] + 0.5 - middle[:, None]) <= half[:, None]
    layer.paint(Shape(int(x) - wide, int(y) - int(tall), mask[::-1]), _ink(color), z=z, plane=True)
