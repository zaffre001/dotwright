"""파티클. 터지고, 튀고, 날리는 작은 조각들.

    HIT = Effect((Burst(("yy\\nyy", "o"), count=9, speed=(40, 90)),), {"y": "#ffe08a", "o": "#e8742c"})
    frames, origin = HIT.frames(fps=12)          # 게임에 넣을 그림들과, 터진 자리가 놓인 도트
    HIT.show(stage, 120, 80, clock.time - 1.5)   # 장면의 act()에서. 1.5초에 터진다

조각은 글자로 찍고, 나이를 먹으면 다음 그림으로 바뀐다. 그림을 줄이거나 흐리게 하지 않는다. 같은 시드면 늘 같은 자리로 날아간다.
"""
from dataclasses import dataclass, field, replace
from functools import lru_cache

import numpy as np

from .stamp import OUTLINE, blank, outline, paint, rows

STEP = 1 / 120  # 자리를 셈하는 촘촘함(초)


@dataclass(frozen=True)
class Burst:
    """한꺼번에 태어나 흩어지는 조각들. 길이는 도트, 시간은 초다."""
    looks: tuple                 # 태어날 때부터 사라질 때까지의 글자 그림. 뒤로 갈수록 작게 찍는다
    count: int = 10
    life: tuple = (0.35, 0.7)    # 가장 짧게 사는 것과 가장 오래 사는 것
    way: tuple = (0, 360)        # 날아가는 쪽(도). 0은 오른쪽, 90은 위
    speed: tuple = (20, 70)      # 처음 빠르기
    drag: float = 3.0            # 공기에 막히는 정도. 클수록 확 퍼졌다가 금세 선다
    pull: float = 0.0            # 아래로 당기는 힘. 음수면 떠오른다
    area: tuple = (0, 0)         # 태어나는 자리의 반폭과 반높이
    start: float = 0.0           # 터지고 나서 이만큼 뒤에 태어난다
    over: float = 0.0            # 이 시간에 걸쳐 차례로 태어난다. 0이면 한꺼번에
    turn: float = 0.0            # 가운데를 도는 빠르기(1초에 몇 바퀴). way를 한 쪽으로 모으면 소용돌이의 팔 하나가 된다
    flat: float = 1.0            # 도는 길의 납작한 정도. 0.3이면 눕힌 고리라 무언가를 감싸고 돈다
    lift: float = 0.0            # 도는 것과 상관없이 곧게 떠오르는 빠르기
    sway: float = 0.0            # 좌우로 흔들리는 폭
    floor: float = None          # 터진 자리에서 이만큼 아래가 바닥이다. 닿으면 튄다
    bounce: float = 0.45         # 튈 때 남는 힘
    edge: bool = False           # 조각마다 테두리를 두른다. 동전이나 돌처럼 단단한 것에만
    mixed: bool = False          # 나이 대신 조각마다 그림이 다르다. 여러 색의 종이 조각
    seed: int = 0


@dataclass(frozen=True)
class Flip:
    """제자리에서 차례로 바뀌는 그림. 번쩍임, 퍼지는 고리처럼 한 덩어리인 것."""
    looks: tuple
    hold: float = 0.07
    at: tuple = (0, 0)
    start: float = 0.0
    edge: bool = False


@lru_cache(maxsize=256)
def _paths(burst, steady):
    """조각마다 (태어나는 때, 사는 길이, 순간마다의 자리 (n, 2)). 각도와 태어나는 때는 고르게 나누고 조금씩만 흩는다. 뭉치거나 비는 쪽이 없다."""
    rng, n, out = np.random.default_rng(burst.seed), burst.count, []
    shuffled = rng.permutation(n)
    full = abs(burst.way[1] - burst.way[0]) >= 360
    for k in range(n):
        share = (k + 0.5 + 0.7 * (rng.random() - 0.5)) / n
        way = np.radians(burst.way[0] + (burst.way[1] - burst.way[0]) * share + (rng.random() * 360 / n if full else 0))
        speed = burst.speed[0] + (burst.speed[1] - burst.speed[0]) * ((shuffled[k] + rng.random()) / n)
        life = burst.life[0] + (burst.life[1] - burst.life[0]) * rng.random()
        born = burst.start + (steady or burst.over) * ((shuffled[k] + 0.5 * rng.random()) / n)
        spot = np.array([burst.area[0], burst.area[1]]) * (rng.random(2) * 2 - 1)
        speeds, phase, trace = np.array([np.cos(way), -np.sin(way)]) * speed, rng.random() * 6.28, []
        for i in range(int(life / STEP) + 2):
            around = 2 * np.pi * burst.turn * i * STEP
            x, y = (spot[0] * np.cos(around) - spot[1] * np.sin(around), spot[0] * np.sin(around) + spot[1] * np.cos(around)) if burst.turn else spot
            trace.append((x + burst.sway * np.sin(phase + 5 * i * STEP) - burst.sway * np.sin(phase), y * burst.flat - burst.lift * i * STEP))
            speeds = speeds * (1 - burst.drag * STEP) + np.array([0, burst.pull * STEP])
            spot = spot + speeds * STEP
            if burst.floor is not None and spot[1] > burst.floor and speeds[1] > 0:
                spot[1], speeds = burst.floor, speeds * np.array([0.6, -burst.bounce if speeds[1] > 24 else 0])
        out.append((born, life, np.array(trace)))
    return out


def _wide(art):
    lines = rows(art)
    return max(map(len, lines)), len(lines)


@dataclass(frozen=True)
class Effect:
    """여러 갈래를 겹친 효과 하나. 먼저 적은 것이 뒤에 온다. steady를 주면 그 시간마다 끝과 처음이 이어지며 끝없이 되풀이한다(모닥불, 마법진)."""
    parts: tuple
    colors: dict = field(hash=False)
    steady: float = 0.0
    line: str = OUTLINE

    @property
    def length(self):
        """마지막 조각이 사라지는 때(초)."""
        return self.steady or max(p.start + len(p.looks) * p.hold if isinstance(p, Flip) else p.start + p.over + p.life[1] for p in self.parts)

    def pieces(self, t):
        """t초의 조각들. (왼쪽 위 x, y, 글자 그림, 테두리). 터진 자리가 (0, 0)이다."""
        for part in self.parts:
            if isinstance(part, Flip):
                age = (t - part.start) % self.steady if self.steady else t - part.start
                if 0 <= age < len(part.looks) * part.hold:
                    art = part.looks[int(age / part.hold)]
                    w, h = _wide(art)
                    yield round(part.at[0] - w / 2), round(part.at[1] - h / 2), art, part.edge
                continue
            for k, (born, life, path) in enumerate(_paths(part, self.steady)):
                age = (t - born) % self.steady if self.steady else t - born
                if not 0 <= age < life:
                    continue
                look = k % len(part.looks) if part.mixed else min(int(age / life * len(part.looks)), len(part.looks) - 1)
                art, (x, y) = part.looks[look], path[int(age / STEP)]
                w, h = _wide(art)
                yield int(np.floor(x - w / 2 + 0.5)), int(np.floor(y - h / 2 + 0.5)), art, part.edge

    def canvas(self, t, box):
        """t초의 그림. box는 터진 자리에서 (왼쪽, 위, 오른쪽, 아래)로 몇 도트까지 담는지."""
        left, up, right, down = box
        out = blank(left + right, up + down)
        for x, y, art, edge in self.pieces(t):
            w, h = _wide(art)
            small = blank(w + 2, h + 2)
            paint(small, art, 1, 1, self.colors)
            if edge:
                outline(small, self.line)
            for j, row in enumerate(small):
                for i, c in enumerate(row):
                    if c and 0 <= y + j - 1 + up < len(out) and 0 <= x + i - 1 + left < len(out[0]):
                        out[y + j - 1 + up][x + i - 1 + left] = c
        return out

    def box(self, fps=12):
        """모든 조각이 담기는 크기. 터진 자리에서 (왼쪽, 위, 오른쪽, 아래)."""
        left = up = right = down = 1
        for k in range(max(round(self.length * fps), 1)):
            for x, y, art, edge in self.pieces(k / fps):
                w, h = _wide(art)
                left, up, right, down = max(left, 1 - x), max(up, 1 - y), max(right, x + w + 1), max(down, y + h + 1)
        return left, up, right, down

    def frames(self, fps=12):
        """(그림들, 터진 자리). 그림의 크기가 모두 같아 게임에서 같은 자리에 놓으면 된다."""
        box, n = self.box(fps), max(round(self.length * fps), 1)
        return [self.canvas(k / fps, box) for k in range(n)], (box[0], box[1])

    def show(self, stage, x, y, t, order=None):
        """장면의 act()에서 (x, y)에 t초의 모습을 놓는다. 아직 터지지 않았거나 다 사라졌으면 아무것도 놓지 않는다."""
        if not self.steady and not 0 <= t < self.length:
            return
        box = _box(self)
        half = max(box[0], box[2])
        stage.put(self.canvas(t, (half, box[1], half, box[3])), x, y + box[3], order=order, light=1)

    def tinted(self, **colors):
        """모양은 두고 색만 바꾼 효과. 잉크, 피, 물감처럼."""
        return replace(self, colors={**self.colors, **colors})


@lru_cache(maxsize=64)
def _box(effect):
    return effect.box()
