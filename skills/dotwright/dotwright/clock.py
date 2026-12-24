"""시각. 모든 움직임은 이전 프레임을 모른 채 '시작한 뒤 지난 시간'만으로 정해진다.

그래서 어느 순간이든 앞을 거치지 않고 바로 그릴 수 있고, 프레임을 따로 계산해도 결과가 같다.
한 반복 안에서 도는 횟수(times)를 정수로 제한하므로 끝과 처음은 항상 이어진다.
"""
from dataclasses import dataclass, fields, is_dataclass, replace

import numpy as np

from .color import hexa, rgb, to_oklab
from .noise import cells, value_noise

MAX_FRAMES = 64  # Dot Enhanced 뱅크에서 클립 하나가 가질 수 있는 프레임 수


def mix(a, b, t):
    """a에서 b로 t(0~1)만큼 간 값. 수, '#rrggbb', 묶음, 사전, Light나 Bulb 같은 것까지 짝지어 섞는다. 섞을 수 없는 것은 반을 넘으면 b다."""
    if a is b or a is None or b is None or type(a) is bool:
        return a if t < 0.5 else b
    if isinstance(a, str):
        if a == b or not (a.startswith("#") and str(b).startswith("#")):
            return a if t < 0.5 else b
        return hexa(to_oklab(rgb(a)) * (1 - t) + to_oklab(rgb(b)) * t)
    if isinstance(a, dict):
        if set(a) != set(b):
            raise ValueError(f"섞을 두 사전의 이름이 다릅니다: {sorted(set(a) ^ set(b))}")
        return {k: mix(a[k], b[k], t) for k in a}
    if is_dataclass(a):
        return replace(a, **{f.name: mix(getattr(a, f.name), getattr(b, f.name), t) for f in fields(a) if f.init})
    if isinstance(a, (tuple, list)):
        if len(a) != len(b):
            raise ValueError(f"섞을 두 묶음의 수가 다릅니다: {len(a)}개와 {len(b)}개. 하늘의 띠나 등불의 수를 맞추세요. 꺼진 등은 strength=0입니다.")
        return type(a)(mix(x, y, t) for x, y in zip(a, b))
    if isinstance(a, (int, float, np.number, np.ndarray)):
        return a + (b - a) * t
    return a if t < 0.5 else b


@dataclass(frozen=True)
class Loop:
    seconds: float = 4.0
    fps: int = 10

    def __post_init__(self):
        if self.seconds * self.fps != self.frames:
            raise ValueError(f"{self.seconds}초 x {self.fps}fps가 정수 프레임으로 떨어지지 않습니다.")
        if self.frames < 1:
            raise ValueError("프레임이 하나는 있어야 합니다.")

    @property
    def frames(self):
        return round(self.seconds * self.fps)

    def at(self, frame):
        return Clock(frame / self.fps, self.seconds)


@dataclass(frozen=True)
class Clock:
    time: float = 0.0
    length: float = 4.0

    def _turns(self, times, phase):
        if times != int(times):
            raise ValueError(f"한 반복에 {times}번은 처음과 끝이 이어지지 않습니다. 정수여야 합니다.")
        return (self.time / self.length % 1) * times + phase

    def cycle(self, times=1, phase=0.0):
        """0에서 1까지 차오르고 다시 0. phase(0~1)는 시작 시점의 어긋남이다."""
        return self._turns(times, phase) % 1

    def wave(self, times=1, phase=0.0):
        """-1~1을 오가는 파동."""
        return np.sin(2 * np.pi * self._turns(times, phase))

    def beat(self, *parts, times=1, phase=0.0):
        """차례로 붙드는 값. parts는 (길이, 값)들이고 길이는 서로에 대한 비율이다. beat((9, 뜬 눈), (1, 감은 눈))은 열에 한 번 깜빡인다.
        자세는 이것으로 고른다. 길이를 고르게 두면 시계처럼 보인다. 버티는 자세를 길게, 지나가는 자세를 짧게 준다."""
        at, total = self.cycle(times, phase) * sum(long for long, _ in parts), 0.0
        for long, value in parts:
            total += long
            if at < total - 1e-9:
                return value
        return parts[-1][1]

    def pick(self, *stops):
        """그 초부터 붙드는 값. pick((0, "잔다"), (2.0, "본다"), (3.2, "잔다")). beat와 같은 일을 하되 길이가 아니라 시작하는 때로 적는다."""
        now = self.time % self.length
        return max((s for s in stops if s[0] <= now + 0.005), key=lambda s: s[0], default=max(stops, key=lambda s: s[0]))[1]

    def within(self, start, end):
        """start초에서 end초까지 0에서 1로 가는 값. 그 밖의 때에는 None이다. 튀는 물, 터지는 방울처럼 한 번 일어나는 일에 쓴다.
        때를 이름으로 두고(BITE = 1.6, 2.4) 찌, 대, 물결이 같은 이름을 쓰면 박자가 저절로 맞는다. end가 한 바퀴를 넘으면 처음으로 이어진다."""
        gone = max((self.time - start + 0.005) % self.length - 0.005, 0)  # 2.92처럼 반올림해 적은 때도 그 장(2.9167초)에서 시작한다
        return gone / (end - start) if gone < end - start - 1e-9 else None

    def blend(self, *stops, times=1, phase=0.0, soft=True):
        """반복 안에서 바뀌는 값. stops는 (때 0~1, 값)들이고 마지막에서 처음으로 이어진다. 같은 값을 두 때에 적으면 그동안 머문다.
        값은 수, 색, 또는 Rays와 Sky에 줄 사전이다. 낮에서 밤으로 가는 빛을 이것으로 만든다."""
        at = self.cycle(times, phase)
        stops = sorted(stops, key=lambda s: s[0])
        before = max((s for s in stops if s[0] <= at + 1e-9), key=lambda s: s[0], default=(stops[-1][0] - 1, stops[-1][1]))
        after = min((s for s in stops if s[0] > at + 1e-9), key=lambda s: s[0], default=(stops[0][0] + 1, stops[0][1]))
        t = (at - before[0]) / max(after[0] - before[0], 1e-9)
        return mix(before[1], after[1], t * t * (3 - 2 * t) if soft else t)

    def noise(self, x, y, times=4, phase=0.0, seed=0, nx=None):
        """시간에 따라 바뀌는 0~1 노이즈. 한 반복에 times번 모양이 바뀌고 처음으로 돌아온다. nx는 value_noise와 같다."""
        z = np.asarray(self._turns(times, phase), float)
        slot = np.floor(z)
        f = z - slot
        f = f * f * (3 - 2 * f)
        slice_ = lambda k: value_noise(x, y, seed + 7919 * np.mod(k, times).astype(np.int64), nx)
        return slice_(slot) * (1 - f) + slice_(slot + 1) * f

    def wind(self, x, strength=1.0, times=2, span=130.0, phase=0.0, period=0):
        """왼쪽에서 오른쪽으로 지나가는 바람. x에 있는 것이 밀리는 도트 수(정수)를 준다. period는 배경이 이어지는 폭이다."""
        x = np.asarray(x)
        gust = self.wave(times, phase - cells(x, span, period)[0]) + 0.4 * self.wave(times * 2, phase - cells(x, span / 1.7, period)[0])
        return np.rint(gust * strength).astype(int)
