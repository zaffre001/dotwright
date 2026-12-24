"""움직이는 부품. 새 떼, 흔들리는 등, 물결, 까딱거리는 것. 모두 한 반복에 정수 번 돌아 끝과 처음이 이어진다.

움직임은 정수 도트로만 간다. 모두가 같은 박자로 움직이면 기계처럼 보이므로 저마다 phase를 다르게 준다.
"""
import numpy as np

from .clock import mix
from .color import rgb
from .hang import rope
from .material import paper
from .noise import hash2, value_noise
from .shape import Shape
from .stamp import rows

BIRD = ("""
#.....#
.##.##.
...#...
""", """
.......
##.#.##
..###..
""", """
...#...
.#####.
#.....#
""")


def _shape(art, x, y):
    lines = rows(art)
    wide = max(map(len, lines))
    return Shape(int(x), int(y), np.array([[c == "#" for c in line.ljust(wide, ".")] for line in lines]))


def flock(layer, y, count=5, color="#4c4868", spread=26, high=10, crossings=1, flap=6, leftward=False, seed=0, poses=BIRD, x=None):
    """화면을 가로지르는 새 떼. 6초보다 짧은 반복에서는 주인공보다 빨라지므로 crossings=0을 주어 x 둘레에서 맴돌게 한다. 두세 마리씩 몰려 날고 저마다 날갯짓이 어긋난다. 해 질 녘이면 하늘보다 조금 짙은 색을 준다."""
    clock, w = layer.clock, layer.width
    if not crossings:
        x = w * 0.7 if x is None else x
        for k in range(count):
            turn, wide = hash2(k, 5, seed), spread * (0.5 + 0.5 * hash2(k, 6, seed))
            wing = clock.cycle(flap, hash2(k, 4, seed))
            layer.paint(_shape(poses[0 if wing < 0.3 else 1], x + wide * clock.wave(1, turn), y + high * (hash2(k, 2, seed) - 0.5) + 2.5 * clock.wave(1, turn + 0.25)), paper(color), plane=True, keep=True)
        return
    far = w + spread * count + 20
    for k in range(count):
        clump = k // 3
        back = clump * spread * 1.7 + (k % 3) * 9 + hash2(k, 1, seed) * 5
        x = clock.cycle(crossings) * far - back - 10
        x = (x + 10) % far - 10
        up = (k % 3) * 3 + hash2(k, 2, seed) * high + 1.2 * clock.wave(crossings * 2, hash2(k, 3, seed))
        wing = clock.cycle(flap, hash2(k, 4, seed))
        pose = poses[0] if wing < 0.34 else poses[1] if wing < 0.5 else poses[2] if wing < 0.84 else poses[1]
        layer.paint(_shape(pose, w - x if leftward else x, y + up), paper(color), plane=True, keep=True)


def swing(clock, reach=2.0, times=1, phase=0.0):
    """매달린 것이 밀리는 도트 수(정수). 흔들림이 끝에서 잠깐 머문다."""
    return int(np.rint(reach * np.sin(np.pi / 2 * clock.wave(times, phase))))


def pendulum(layer, x, y, length, art, colors, clock=None, reach=2.0, times=1, phase=0.0, string="#3c3040", glow=0.0):
    """(x, y)에 줄로 매달려 흔들리는 물건. art는 글자 그림이다. 물건의 한가운데 (x, y)를 돌려주므로 그 자리에 등불을 둔다."""
    dx = swing(clock or layer.clock, reach, times, phase)
    lines = rows(art)
    wide = max(map(len, lines))
    end = x + dx, y + length
    layer.paint(rope((x, y), end, 0)[0], paper(string), plane=True, keep=True)
    for letter in sorted({c for line in lines for c in line} - {"."}):
        mask = np.array([[c == letter for c in line.ljust(wide, ".")] for line in lines])
        layer.paint(Shape(end[0] - wide // 2, end[1], mask), paper(colors[letter]), plane=True, keep=True, glow=glow if glow and letter in glow_letters(colors) else 0.0)
    return end[0], end[1] + len(lines) // 2


def glow_letters(colors):
    """가장 밝은 색의 글자. 등의 유리다."""
    lum = {k: float(rgb(c).sum()) for k, c in colors.items()}
    return {k for k, v in lum.items() if v > max(lum.values()) * 0.8}


def rings(layer, x, y, color, reach=16, times=2, count=2, phase=0.0, flat=0.36, within=None, born=None, life=0.9):
    """물에 번지는 동그란 물결. born(초)을 주면 그때 한 번 태어나 life초 동안 번진다. 찌, 돌, 물방울에 쓴다. 비우면 한 반복에 times번 되풀이한다. 온전한 타원으로 그리지 않고 앞뒤가 끊긴 호로 그린다. within을 주면 그 도형(물) 안에만 그린다."""
    for k in range(count):
        t = layer.clock.cycle(times, phase + k / count) if born is None else layer.clock.within(born + k * life * 0.3, born + k * life * 0.3 + life)
        if t is None:
            continue
        r = 3 + (reach - 3) * t
        if t > 0.86:  # 다 번지면 사라진다
            continue
        if r * flat < 1.5:  # 갓 태어난 물결은 고리가 아니라 짧은 줄이다
            dash = Shape(int(x - r), int(y), np.ones((1, int(2 * r) + 1), bool))
            layer.paint(dash if within is None else dash & within, paper(color), plane=True)
            continue
        ys, xs = np.mgrid[-int(r * flat) - 2:int(r * flat) + 3, -int(r) - 2:int(r) + 3]
        far = np.hypot(xs / r, ys / max(r * flat, 1))
        turn = np.arctan2(ys / flat, xs)
        gap = np.abs(np.sin(turn + 0.18 * (-1) ** k)) > 0.12 + 0.62 * t  # 옆이 먼저 끊기고 앞뒤의 누운 호가 남는다. 옆이 남으면 괄호처럼 보인다
        full = np.pad(far < 1, 1)
        line = full & ~np.all([np.roll(full, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)  # 바깥 한 도트
        shape = Shape(int(x) + int(xs.min()), int(y) + int(ys.min()), line[1:-1, 1:-1] & gap)
        if within is not None:
            shape = shape & within
        layer.paint(shape, paper(color), plane=True)


def cloud(layer, x, y, wide, thick, body, lit, seed=0):
    """옆으로 누운 노을 구름. (x, y)는 왼쪽 끝과 밑면의 줄이다. 부푼 덩어리 여럿을 합치고 두 끝을 여위게 한다. 해가 낮으면 lit이 밑면에 든다.
    셋쯤을 폭과 두께가 다르게, 서로 다른 높이에 둔다. 해에 가까울수록 얇고 밝게 고른다. x에 round(clock.wave(1) * 3)을 더하면 흐른다."""
    xs = np.arange(int(wide))
    n = 4 + int(wide) // 24
    lumps = [((k + 0.2 + 0.6 * hash2(k, 1, seed)) / n * wide, wide / n * (0.7 + 0.7 * hash2(k, 2, seed)), thick * (0.55 + 0.75 * hash2(k, 3, seed))) for k in range(n)]
    lumps = [(at, half, tall * min(1, 0.35 + 2.4 * min(at, wide - at) / wide)) for at, half, tall in lumps]  # 끝의 덩어리일수록 낮다
    puff = lambda slide: np.max([np.sqrt(np.clip(1 - ((xs - slide - at) / half) ** 2, 0, 1)) * tall for at, half, tall in lumps], axis=0)
    edge = np.minimum(xs, wide - 1 - xs)
    up = np.where(edge < 4, 0, np.minimum(np.rint(puff(0)), np.rint(2.1 * np.sqrt(np.clip(edge - 3, 0, None)))))
    down = np.rint(1 + thick * 0.28 * np.sin(np.pi * (xs + 0.5) / wide) ** 0.7 * value_noise(xs / 17, 3, seed + 5))
    down = np.where(edge < 7, 0, np.where(edge < 13, np.minimum(down, 1), down))
    even = lambda a: np.median([np.roll(a, k) for k in (-2, -1, 0, 1, 2)], axis=0)  # 한두 도트짜리 혹을 지운다
    up, down = even(up), even(down)
    ys = np.arange(-2 * int(thick) - 1, int(thick) + 2)[:, None]
    whole = (ys >= -up) & (ys <= down)
    put = lambda mask, color: layer.paint(Shape(int(x), int(y) + int(ys[0, 0]), mask), paper(color), plane=True)
    put(whole, body)
    put(whole & (ys >= -np.rint(puff(3) - thick * 0.32)), mix(body, lit, 0.42))
    put(whole & (ys >= down - 1 - (value_noise(xs / 9, 1, seed + 9) > 0.45)), lit)


def glitter(layer, x, top, bottom, colors=("#fff0b0", "#f8a860"), narrow=5, wide=44, seed=0, within=None):
    """해, 달, 등불이 물에 내는 빛길. x는 빛의 가로 자리, top은 수평선이나 등불 밑의 줄이다. 멀리는 촘촘하고 좁게, 가까이는 성기고 길게 끊어진다.
    줄마다 다른 때에 모양을 바꾸므로 한꺼번에 껌뻑이지 않는다. colors는 (한가운데, 가장자리)."""
    clock, y, row = layer.clock, float(top), 0
    while y < bottom:
        t = (y - top) / max(bottom - top, 1)
        slot = int((clock.cycle(1) * 7 + hash2(row, 1, seed)) % 7)  # 한 모양을 여러 장 붙든다
        half = (narrow + (wide - narrow) * t ** 0.8) / 2
        for k in range(1 + (hash2(row, 2, seed) > 0.35) + (t > 0.4)):
            luck = [float(hash2(row * 7 + k, slot + 10 * j, seed + 3)) for j in range(3)]
            at = x + (luck[0] * 2 - 1) * half * (0.35 if k == 0 else 1.0)
            long = max((0.35 + 0.9 * luck[1]) * half * (1.0 if k == 0 else 0.5), 4)
            if luck[2] < 0.14 + 0.2 * (k > 0):
                continue
            dash = Shape(int(at - long / 2), int(y), np.ones((1 + (t > 0.75 and k == 0), int(long)), bool))
            layer.paint(dash if within is None else dash & within, paper(colors[0] if abs(at - x) < half * 0.45 else colors[-1]), plane=True)
        y += 1.6 + 4.5 * t
        row += 1


def swell(layer, water, dark, light, top=None, times=1, seed=0):
    """잔물결. 물의 도형 위에 옆으로 누운 어두운 면과 밝은 면을 얹는다. 멀리는 가늘고 가까이는 넓다. 빛길과 비친 것보다 먼저 칠한다.
    dark와 light는 물의 색에서 한 단계씩만 떨어지게 고른다."""
    xs, ys = water.grid()
    top = water.y if top is None else top
    down = np.clip(ys - top, 0, None)
    clock = layer.clock
    def lines(tall, wide, phase, luck):  # 멀리는 가늘고 촘촘하게, 가까이는 두껍고 길게. 한 줄의 물결은 같은 폭을 써야 비스듬히 눕지 않는다
        row = np.log1p(down * 0.022 / tall) / 0.022
        near = tall * np.expm1(np.floor(row) * 0.022) / 0.022
        return clock.noise(xs / (wide + near * 0.32) + np.floor(row) * 7.3, row, times, phase, seed + luck)
    a, b = lines(1.7, 13, 0, 41), lines(2.0, 17, 0.5, 42)
    layer.paint(Shape(water.x, water.y, water.mask & (a < 0.24)), paper(dark), plane=True)
    layer.paint(Shape(water.x, water.y, water.mask & (b > 0.8)), paper(light), plane=True)


def bob(clock, reach=1.0, times=2, phase=0.0):
    """물에 뜬 것, 숨 쉬는 몸이 오르내리는 도트 수(정수)."""
    return int(np.rint(reach * clock.wave(times, phase)))


def flicker(clock, times=9, depth=0.18, seed=0):
    """불꽃의 세기 (1 - depth ~ 1). 매 장 떨지 않고 한 세기를 몇 장씩 붙든다."""
    slot = int(clock.cycle(1) * times)
    return 1 - depth * float(hash2(slot, 5, seed))
