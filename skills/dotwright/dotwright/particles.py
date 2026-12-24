"""파티클. 터지고 튀고 날리는 조각(Burst), 번쩍이는 한 덩어리(Flip), 무언가가 지나간 자리(Trail).

    HIT = Effect((Burst(("yy\\nyy", "o"), count=9, speed=(40, 90)),), {"y": "#ffe08a", "o": "#e8742c"})
    frames, origin = HIT.frames(fps=12)          # 게임에 넣을 그림들과, 터진 자리가 놓인 도트
    HIT.show(stage, 120, 80, clock.time - 1.5)   # 장면의 act()에서. 1.5초에 터진다
    CUT = Effect((Trail(arc(26, 110, -40), arc(9, 110, -40), "wbB", time=0.1, keep=0.25),), {"w": "#ffffff", "b": "#a8e4f8", "B": "#58b0e0"})

조각은 글자로 찍고, 나이를 먹으면 다음 그림으로 바뀐다. 그림을 줄이거나 흐리게 하지 않는다. 같은 시드면 늘 같은 자리로 날아간다.
"""
from dataclasses import dataclass, field, replace
from functools import lru_cache

import numpy as np

from .stamp import OUTLINE, black, blank, outline, paint, rows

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
    along: object = None         # 길. over초 동안 이 길을 지나가며 떨어뜨린다. 날아가는 것이 흘리는 불티
    ride: object = None          # 길. 태어나서 사라질 때까지 이 길을 타고 간다. 바람에 실린 잎
    seed: int = 0


@dataclass(frozen=True)
class Flip:
    """제자리에서 차례로 바뀌는 그림. 번쩍임, 퍼지는 고리처럼 한 덩어리인 것."""
    looks: tuple
    hold: float = 0.07
    at: tuple = (0, 0)
    start: float = 0.0
    edge: bool = False


@dataclass(frozen=True)
class Trail:
    """무언가가 지나간 자리. 머리가 길을 따라 달리고 꼬리가 뒤늦게 사라진다.

    길은 0에서 1을 받아 (x, y)를 주는 함수이거나 점들의 묶음이다. 점을 주면 그 사이를 부드럽게 잇는다.
    base를 주면 path에서 base까지를 칼날로 보고, 칼날이 쓸고 간 면을 그린다. 없으면 폭 width의 줄이다.
    """
    path: object
    base: object = None
    colors: str = "wyo"          # 갓 지나간 곳에서 사라지는 곳으로 가는 색 글자들
    width: float = 5
    time: float = 0.12           # 머리가 길 끝까지 가는 시간
    keep: float = 0.25           # 지나간 자리가 남는 시간
    start: float = 0.0
    rush: float = 1.6            # 1이면 고르게, 클수록 확 나갔다가 끝에서 선다
    fade: float = 0.55           # 칼날의 안쪽, 줄의 가장자리가 먼저 사라지는 정도. 0이면 폭이 그대로다
    taper: tuple = (0.0, 0.0)    # 길의 처음과 끝에서 폭이 자라고 줄어드는 구간. (0.5, 0.2)면 초승달이 된다
    rough: float = 0.0           # 꼬리가 결을 따라 갈라지는 정도
    nose: float = 0.0            # 머리 쪽도 이 시간만큼 뾰족해진다. 바람 줄처럼 앞에 아무것도 없을 때
    half: str = ""               # "back"이면 고리의 가운데보다 뒤(위)를 지나는 곳만, "front"면 앞만. 인물을 감싸는 고리를 앞뒤로 나눈다
    seed: int = 0
    edge: bool = False


def curve(path):
    """길을 함수로. 점들이면 모두 지나는 부드러운 곡선으로 잇는다."""
    if callable(path):
        return path
    points = np.array(path, dtype=float)
    padded = np.concatenate([[2 * points[0] - points[1]], points, [2 * points[-1] - points[-2]]])

    def at(s):
        s = min(max(s, 0.0), 1.0) * (len(points) - 1)
        k = min(int(s), len(points) - 2)
        a, b, c, d = padded[k:k + 4]
        u = s - k
        return tuple(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    return at


@lru_cache(maxsize=256)
def arc(radius, start, stop, flat=1.0, tilt=0.0, at=(0, 0)):
    """둥근 길. 각도는 도이고 0이 오른쪽, 90이 위다. flat이 0.3이면 눕힌 고리, tilt는 고리를 기울인다."""
    c, s = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))

    def way(share):
        angle = np.radians(start + (stop - start) * share)
        x, y = radius * np.cos(angle), -radius * np.sin(angle) * flat
        return at[0] + x * c + y * s, at[1] - x * s + y * c
    return way


@lru_cache(maxsize=256)
def gust(long, curl=6, sway=3, turns=1.4, at=(0, 0), down=False):
    """바람 한 줄기의 길. 왼쪽에서 오른쪽으로 흔들리며 가다가 끝에서 위로 말린다. curl은 말리는 반지름, down이면 아래로 말린다. long이 음수면 왼쪽으로 분다."""
    side, long = (1 if long > 0 else -1), abs(long)
    ahead, around = long, 2 * np.pi * turns * curl * 0.72
    whole = ahead + (around if curl else 0)

    def way(share):
        gone = share * whole
        x = min(gone, ahead)
        y = sway * np.sin(2 * np.pi * x / ahead) * (1 - 0.6 * x / ahead)
        if gone > ahead:  # 끝에서 말린다. 돌수록 작아진다
            part = (gone - ahead) / around
            angle, small = 2 * np.pi * turns * part, curl * (1 - 0.72 * part)
            x, y = ahead + small * np.sin(angle), y - (curl - small * np.cos(angle))
        return at[0] + side * x, at[1] + (-y if down else y)
    return way


@lru_cache(maxsize=256)
def _grains(trail):
    """쓸고 간 자리의 낱알들. (도트 x, y, 지나간 때 0~1, 폭의 어디인가 0~1, 결의 번호)."""
    tip, base = curve(trail.path), None if trail.base is None else curve(trail.base)
    rough = np.array([tip(s) for s in np.linspace(0, 1, 65)])
    steps = max(int(np.abs(np.diff(rough, axis=0)).sum() * 3), 16)
    share = np.linspace(0, 1, steps + 1)
    head = np.array([tip(s) for s in share], dtype=float)
    if base is None and trail.width < 1.5:  # 한 도트 줄. 계단의 모서리에 도트가 겹치지 않게 솎는다
        dots, kept = np.floor(head + 0.5).astype(int), []
        for k, dot in enumerate(dots):
            if kept and (dots[kept[-1]] == dot).all():
                continue
            if len(kept) > 1 and np.abs(dots[kept[-2]] - dot).max() == 1:
                kept.pop()
            kept.append(k)
        n = len(kept)
        return dots[kept, 0], dots[kept, 1], share[kept], np.zeros(n), np.zeros(n, int), head[kept, 1]
    if base is None:
        way = np.gradient(head, axis=0)
        way /= np.maximum(np.hypot(*way.T), 1e-6)[:, None]
        side = np.stack([-way[:, 1], way[:, 0]], 1) * (trail.width - 1) / 2
        head, foot = head + side, head - side
    else:
        foot = np.array([base(s) for s in share], dtype=float)
    across = np.linspace(0, 1, int(np.hypot(*(head - foot).T).max() * 2) + 2)
    spots = head[:, None] * (1 - across[None, :, None]) + foot[:, None] * across[None, :, None]
    dots = np.floor(spots + 0.5).astype(int)
    lanes = (across * np.hypot(*(head - foot).T).max() / 1.6).astype(int)
    share, across, lanes = (np.broadcast_to(a, dots.shape[:2]).ravel() for a in (share[:, None], across[None], lanes[None]))
    return dots[..., 0].ravel(), dots[..., 1].ravel(), share, np.abs(2 * across - 1) if base is None else across, lanes, np.repeat(head[:, 1], len(across) // len(head))


def _swept(trail, age):
    """머리가 떠난 지 age초인 획. {(x, y): 색 글자}. 네 도트가 안 되는 부스러기는 버린다."""
    if not 0 <= age < trail.time + trail.keep:
        return {}
    x, y, share, across, lanes, heads = _grains(trail)
    passed = trail.time * (1 - (1 - share) ** (1 / trail.rush))  # 그 자리를 지나간 때
    old = age - passed
    ragged = np.random.default_rng(trail.seed).random(int(lanes.max()) + 1)[lanes] * trail.rough
    worn = old / trail.keep * (1 + ragged) + trail.fade * across
    alive = (old >= -1e-9) & (worn < 1)
    for part, gone in zip(trail.taper, (share, 1 - share)):
        if part:
            alive &= across <= np.sin(np.pi / 2 * np.minimum(gone / part, 1)) + 0.02
    if trail.nose:
        alive &= (across <= np.maximum(old, 0) / trail.nose) | (across < 0.35)
    if trail.half:
        alive &= (heads < (heads.min() + heads.max()) / 2) == (trail.half == "back")
    order = np.argsort(-worn[alive], kind="stable")  # 갓 지나간 것이 위에 온다
    letters = np.minimum((worn[alive][order] * len(trail.colors)).astype(int), len(trail.colors) - 1)
    dots = {(int(a), int(b)): trail.colors[k] for a, b, k in zip(x[alive][order], y[alive][order], letters)}
    seen, out = set(), {}
    for dot in dots:
        if dot in seen:
            continue
        group, stack = [], [dot]
        seen.add(dot)
        while stack:
            a, b = stack.pop()
            group.append((a, b))
            for near in ((a + i, b + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if near in dots and near not in seen:
                    seen.add(near)
                    stack.append(near)
        if len(group) >= 4:
            out.update((g, dots[g]) for g in group)
    return out


@lru_cache(maxsize=256)
def _paths(burst, steady):
    """조각마다 (태어나는 때, 사는 길이, 순간마다의 자리 (n, 2)). 각도와 태어나는 때는 고르게 나누고 조금씩만 흩는다. 뭉치거나 비는 쪽이 없다."""
    rng, n, out = np.random.default_rng(burst.seed), burst.count, []
    shuffled = rng.permutation(n)
    full = abs(burst.way[1] - burst.way[0]) >= 360
    along, ride = (path and curve(path) for path in (burst.along, burst.ride))
    for k in range(n):
        share = (k + 0.5 + 0.7 * (rng.random() - 0.5)) / n
        way = np.radians(burst.way[0] + (burst.way[1] - burst.way[0]) * share + (rng.random() * 360 / n if full else 0))
        speed = burst.speed[0] + (burst.speed[1] - burst.speed[0]) * ((shuffled[k] + rng.random()) / n)
        life = burst.life[0] + (burst.life[1] - burst.life[0]) * rng.random()
        born = burst.start + (steady or burst.over) * ((shuffled[k] + 0.5 * rng.random()) / n)
        spot = np.array([burst.area[0], burst.area[1]]) * (rng.random(2) * 2 - 1)
        away = along((born - burst.start) / burst.over) if along and burst.over else (0, 0)
        speeds, phase, trace = np.array([np.cos(way), -np.sin(way)]) * speed, rng.random() * 6.28, []
        for i in range(int(life / STEP) + 2):
            around = 2 * np.pi * burst.turn * i * STEP
            x, y = (spot[0] * np.cos(around) - spot[1] * np.sin(around), spot[0] * np.sin(around) + spot[1] * np.cos(around)) if burst.turn else spot
            if ride:
                x, y = np.array([x, y]) + ride(min(i * STEP / life, 1))
            trace.append((away[0] + x + burst.sway * np.sin(phase + 5 * i * STEP) - burst.sway * np.sin(phase), away[1] + y * burst.flat - burst.lift * i * STEP))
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
        return self.steady or max(p.start + (len(p.looks) * p.hold if isinstance(p, Flip) else p.time + p.keep if isinstance(p, Trail) else p.over + p.life[1]) for p in self.parts)

    @property
    def _lag(self):
        """획은 0초에 아직 아무것도 없다. 낱장을 반 장씩 늦게 떠서 첫 장이 비지 않게 한다."""
        return 0.5 if any(isinstance(p, Trail) for p in self.parts) else 0

    def pieces(self, t):
        """t초의 조각들. (왼쪽 위 x, y, 글자 그림, 테두리). 터진 자리가 (0, 0)이다."""
        for part in self.parts:
            if isinstance(part, Trail):
                age, dots = (t - part.start) % self.steady if self.steady else t - part.start, {}
                for turn in range(int((part.time + part.keep) / self.steady) if self.steady else 0, -1, -1):  # 되풀이보다 오래 남는 꼬리는 앞 바퀴의 것이 밑에 깔린다
                    dots.update(_swept(part, age + turn * self.steady))
                if dots:
                    left, up = (min(d[k] for d in dots) for k in (0, 1))
                    right, down = (max(d[k] for d in dots) for k in (0, 1))
                    yield left, up, "\n".join("".join(dots.get((x, y), ".") for x in range(left, right + 1)) for y in range(up, down + 1)), part.edge
                continue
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
            for x, y, art, edge in self.pieces((k + self._lag) / fps):
                w, h = _wide(art)
                left, up, right, down = max(left, 1 - x), max(up, 1 - y), max(right, x + w + 1), max(down, y + h + 1)
        return left, up, right, down

    def frames(self, fps=12):
        """(그림들, 터진 자리). 그림의 크기가 모두 같아 게임에서 같은 자리에 놓으면 된다."""
        box, n = self.box(fps), max(round(self.length * fps), 1)
        out = [self.canvas((k + self._lag) / fps, box) for k in range(n)]
        while self._lag and not self.steady and len(out) > 1 and not any(map(any, out[-1])):  # 획이 다 사라진 뒤의 빈 장
            out.pop()
        return out, (box[0], box[1])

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


def echo(stage, art, trace, t, tones, gap=0.06, order=None, flip=False):
    """잔상. trace(때)가 그때의 (x, y)를 준다(없었으면 None). 가까운 것부터 먼 것까지 tones의 색으로 채운 실루엣이 gap초씩 뒤처져 따라온다. 멈춰 선 뒤에는 몸에 가려 사라진다."""
    here = trace(t)
    for k in range(len(tones), 0, -1):
        spot = trace(t - k * gap)
        if spot and spot != here:
            stage.put(black(art(t - k * gap) if callable(art) else art, tones[k - 1]), *spot, flip=flip, order=order, light=1)
