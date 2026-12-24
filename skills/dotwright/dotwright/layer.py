"""레이어: 깊이가 같은 것들을 칠하는 판. 색, 높이, 발광만 저장하고 빛은 나중에 계산한다."""
from contextlib import contextmanager
from dataclasses import dataclass, replace

import numpy as np

from .clock import Clock
from .color import rgb, to_oklab
from .light import Light
from .material import matte, paper
from .mold import lined, shaded
from .noise import cells, value_noise
from .shape import Shape
from .space import CLOUD

EMPTY = -6.0  # 아무것도 없는 곳의 높이. 가장자리가 바깥으로 꺾인 면으로 읽히게 한다.
_AROUND = 32  # 한 바퀴를 두른 도형의 입체를 구할 때 양옆에 덧대는 폭


@dataclass(frozen=True)
class Pond:
    """풍경을 비추는 물. center와 width는 비친 풍경을 어느 카메라에서 본 것으로 할지 정한다."""
    line: int
    strength: float
    squash: float
    center: float
    width: int


class Layer:
    def __init__(self, width, height, name, depth=0, fog=0.0, mist=0.0, scroll=1.0, wrap=False, clock=Clock(), light=Light(), base=None, rays=None):
        """depth: 기준면에서 뒤로 떨어진 거리(도트), 앞이면 음수. fog: 안개에 묻힌 정도. mist: 아래쪽에 더해지는 안개.
        scroll: 카메라가 한 도트 갈 때 움직이는 도트 수. wrap: 오른쪽 끝이 왼쪽 끝과 이어지는지.
        base: 이 레이어에 선 것(집, 나무)의 발밑 줄. 주면 인물이 그보다 위에 섰을 때 뒤로 가려진다."""
        self.name, self.depth, self.fog, self.mist = name, depth, fog, mist
        self.width, self.height, self.scroll, self.wrap, self.clock = width, height, scroll, wrap, clock
        self.base, self.rays = base, rays
        self.light = light  # 잎처럼 면으로 묶어 칠하는 것이 햇빛의 방향을 본다
        self.mask = np.zeros((height, width), bool)
        self.albedo = np.zeros((height, width, 3))
        self.kin = np.zeros((height, width, 3))  # 볕이 닿으면 이만큼 이웃의 색으로 다가간다
        self.z = np.full((height, width), EMPTY)
        self.glow = np.zeros((height, width))
        self.keep = np.zeros((height, width), bool)  # 작아도 지우지 않을 도트
        self.plane = np.zeros((height, width), bool)  # 밝기를 이미 면으로 정한 곳. 윤곽을 꺾인 면으로 보지 않는다.
        self.face = np.zeros((height, width), int)  # 깎인 면의 번호. 0이 아니면 면 하나가 한 가지 밝기를 받는다.
        self.faces = 0
        self.gloss, self.through = np.zeros((height, width)), np.zeros((height, width))
        self.unlit = np.zeros((height, width), bool)
        self.wet, self.sway = np.zeros((height, width)), np.zeros((height, width))  # 공간의 물. 비친 것이 보이는 정도와 흔들리는 폭
        self.water = np.zeros((height, width), int)  # 0이면 물이 아니고, k면 ponds[k - 1]
        self.ponds = []
        self.things = []  # 나무 한 그루, 바위 하나처럼 한 덩어리로 그린 것. twins가 서로 닮았는지 본다.
        self._thing = None
        self.solids = []  # 공간에서 빛을 가리는 것. 상자를 그리면 저절로 쌓인다
        self.side = np.zeros((height, width), int)  # 공간의 어느 면인가. 0이면 자리를 모른다
        if rays:
            self.spot, self.turned = np.zeros((height, width, 3), np.float32), np.zeros((height, width, 3), np.float32)
            self.grain = np.zeros((height, width), np.float32)  # 도트 하나가 덮는 공간의 넓이
            self.hit = np.full((height, width, 3), np.nan, np.float32)  # 거울에 비친 도트면 유리의 자리. spot은 비친 것의 진짜 자리다

    @property
    def period(self):
        return self.width if self.wrap else 0

    def noise(self, x, cell, seed=0, y=0.0):
        """땅의 윗선처럼 x를 따라 변하는 0~1 값. 이어지는 레이어에서는 끝과 처음이 맞는다."""
        u, n = cells(np.asarray(x), cell, self.period)
        return value_noise(u, y, seed, n)

    def wind(self, x, strength=1.0, **options):
        return self.clock.wind(x, strength, period=self.period, **options)

    @contextmanager
    def thing(self, kind):
        """이 안에서 칠한 것을 kind 하나로 묶는다. 나무가 잎을 그릴 때처럼 안에서 또 묶으면 바깥 것만 남는다."""
        if self._thing is not None:
            yield
            return
        self._thing = []
        try:
            yield
        finally:
            if self._thing:
                self.things.append((kind, self._thing))
            self._thing = None

    def stamp(self, canvas, x, y, z=0.0, glow=0.0, at=None, shine=(), eyes=False):
        """찍은 그림을 배경에 놓는다. 발밑의 한가운데가 화면의 (x, y)다. 공간의 빛이 없으면 색은 그대로 나온다.
        공간의 빛이 있으면 밑에 있는 면의 빛을 받는다. 바닥에 세운 것이면 at에 공간의 (x, y)를 준다. shine의 색(켜진 창, 불)은 스스로 빛난다. eyes를 켜면 얼굴이 있는 그림으로 보고 눈을 물들이지 않는다(창 안의 사람)."""
        left, top = int(x) - len(canvas[0]) // 2, int(y) - len(canvas)
        if self.rays and at:  # 그림 하나가 통째로 같은 빛을 받고, 제 크기만 한 그늘을 드리운다
            view = self.rays.view
            size = 1 / view.scale(at[1])
            w, h = len(canvas[0]) * size, len(canvas) * size
            pin = replace(view.stand(Shape(0, 0, np.zeros((1, 1), bool)), *at[:2]).lies, pin=(float(at[0]), float(at[1]), float((*at, 0)[2] + h + 1)))
            self.solids.append((at[0] - w * 0.32, at[1] - w * 0.2, (*at, 0)[2], w * 0.64, w * 0.4, h * 0.9))
            canvas = self._molded(canvas, np.array([*at, 0.0][:3], float) + (0, 0, h / 2), shine, float(np.clip((size - 1) * 1.4, 0, 1)), eyes)
        elif self.rays:
            canvas = self._molded(canvas, None, shine)
        for color in sorted({c for row in canvas for c in row if c}):
            shape = Shape(left, top, np.array([[c == color for c in row] for row in canvas]))
            if self.rays and at:
                shape = replace(shape, lies=pin)
            self.paint(shape, matte(color) if self.rays and color not in shine else paper(color), z=z, glow=glow, plane=True, keep=True)

    def _molded(self, canvas, middle, shine, far=0.0, eyes=False):
        """놓인 물건도 빛 쪽과 그늘 쪽의 면이 갈린다. 자리(middle)를 모르면 테두리만 물들인다. 스스로 빛나는 색은 그대로 둔다."""
        art = np.array([[(*bytes.fromhex(c[1:]), 255) if c else (0, 0, 0, 0) for c in row] for row in canvas], np.uint8)
        body = lined(art, (-0.3, -1.0), self.rays.shade) if middle is None else shaded(art, self.rays.side_of(middle), 1.0, None, self.rays.shade, far=far, eyes=eyes)
        return [[None if not c else c if c in shine else "#" + bytes(body[j, i, :3].tolist()).hex() for i, c in enumerate(row)] for j, row in enumerate(canvas)]

    def _clips(self, shape):
        """도형이 놓이는 곳마다 (레이어의 영역, 도형의 영역). 이어지는 레이어에서는 끝을 넘은 부분이 반대쪽에 나온다."""
        if self.wrap and shape.w > self.width:
            raise ValueError(f"'{self.name}'은 폭 {self.width}에서 이어집니다. 그보다 넓은 도형({shape.w})은 칠할 수 없습니다.")
        first = -((shape.x + shape.w - 1) // self.width) if self.wrap else 0
        last = -(shape.x // self.width) if self.wrap else 0
        for turn in range(first, last + 1):
            left = shape.x + turn * self.width
            x0, y0, x1, y1 = max(left, 0), max(shape.y, 0), min(left + shape.w, self.width), min(shape.y + shape.h, self.height)
            if x0 < x1 and y0 < y1:
                yield np.s_[y0:y1, x0:x1], np.s_[y0 - shape.y:y1 - shape.y, x0 - left:x1 - left]

    def _raise(self, form, shape):
        if not (self.wrap and shape.w == self.width):
            return form(shape)
        around = Shape(shape.x - _AROUND, shape.y, np.pad(shape.mask, ((0, 0), (_AROUND, _AROUND)), mode="wrap"))
        return form(around)[:, _AROUND:-_AROUND]

    def paint(self, shape, material, z=0.0, form=None, seed=0, glow=0.0, uv=None, plane=False, keep=False, face=None, pool=None):
        """shape를 material로 칠한다. z는 바탕 높이, uv(x, y)는 무늬를 눕히거나 기울일 때 쓰는 좌표 변환이다.

        plane이면 밝기가 색에 이미 들어 있는 것으로 보고, 해와 하늘의 빛을 고르게 받게 한다. 그림자와 등불은 그대로 받는다.
        마지막에 네 도트가 안 되는 조각은 지워진다(palette.tidy). 문고리나 널의 틈처럼 일부러 작게 그린 것에는 keep을 준다.
        face는 도트마다의 면 번호(0부터)다. 주면 면마다 빛을 고르게 받는다.
        pool은 볕이 닿은 곳에서 다가갈 색이다. 번갈아 깐 타일에 같은 색을 주면 볕이 칸마다 갈라지지 않고 한 웅덩이로 보인다.
        """
        clips = list(self._clips(shape))
        if not clips:
            return
        xs, ys = shape.grid()
        u, v = (xs, ys) if uv is None else uv(xs, ys)
        tone, relief = material.pattern(np.asarray(u, float), np.asarray(v, float), seed, self.period)
        steps = len(material.ramp)
        index = np.clip(np.rint(material.base * (steps - 1) + tone), 0, steps - 1).astype(int)
        height = z + relief + (self._raise(form, shape) if form else 0)
        if face is not None:
            face = face + self.faces + 1
            self.faces = int(face.max())
        if self._thing is not None:
            self._thing.append((shape, to_oklab(material.ramp)[index, 0]))
        view = getattr(shape.lies, "view", None)
        glass = view if getattr(view, "tag", 0) else None  # 거울 속에 그린 면
        for dst, src in clips:
            m = shape.mask[src]
            if self.rays:
                if shape.lies is None:
                    self.side[dst][m & ~self.mask[dst]] = 0  # 이미 칠한 면 위의 그림은 그 면에 붙는다
                else:
                    where = shape.lies.where(xs[src][m] + 0.5, ys[src][m] + 0.5)
                    self.spot[dst][m], self.turned[dst][m], self.grain[dst][m], self.side[dst][m] = where
                    self.hit[dst][m] = glass.hit(xs[src][m] + 0.5, ys[src][m] + 0.5) if glass else np.nan
            self.mask[dst] |= m
            self.albedo[dst][m] = material.ramp[index[src][m]] * (1 - CLOUD if glass else 1) + (rgb(glass.haze) * CLOUD if glass else 0)
            self.kin[dst][m] = 0 if pool is None else (rgb(pool) - material.ramp[index[src][m]]) * (1 - CLOUD if glass else 1)
            self.z[dst][m] = height[src][m]
            self.glow[dst][m] = glow
            self.plane[dst][m] = plane
            self.keep[dst][m] = keep
            self.face[dst][m] = 0 if face is None else face[src][m]
            self.water[dst][m] = 0
            self.wet[dst][m] = 0
            self.gloss[dst][m], self.through[dst][m], self.unlit[dst][m] = material.gloss, material.through, material.unlit

    def set_water(self, shape, strength=0.55, ripple=1.0):
        """공간의 빛(Rays)이 있는 장면에서, 이미 칠한 수평면이 그 위의 것을 비추게 한다. 다리, 벽, 불 켜진 창, 세운 사람이 제자리에서 거꾸로 비친다.
        strength는 비친 것이 보이는 정도, ripple은 물결에 흔들리는 폭이다. 젖은 바닥이면 strength 0.3, ripple 0.3쯤이다."""
        if self.rays is None:
            raise ValueError("set_water는 Scene에 rays를 준 장면에서 씁니다. 다른 장면에서는 set_mirror(도형, 물가의 줄)를 씁니다.")
        for dst, src in self._clips(shape):
            self.wet[dst][shape.mask[src]] = strength
            self.sway[dst][shape.mask[src]] = ripple

    def set_mirror(self, shape, line, strength=0.7, squash=2.0):
        """이미 칠한 물 표면이 line 위쪽 풍경을 비추게 한다. squash가 클수록 풍경을 눌러 담아 하늘까지 비친다."""
        self.ponds.append(Pond(int(line), strength, squash, shape.x + shape.w / 2, shape.w))
        for dst, src in self._clips(shape):
            self.water[dst][shape.mask[src]] = len(self.ponds)
