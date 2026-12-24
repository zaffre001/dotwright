"""장면의 배치 후보. 다 그리기 전에 상자만 놓고 여럿을 나란히 견준다.

    LAYOUTS = {"둘을 크게": Plan(시점, (240, 160), room=(왼쪽, 오른쪽, 깊이, 높이), who=((x, y, 폭, 키), ...), things=((x, y, z, w, d, h), ...), windows=(네 점, ...), toward=(...)), ...}

`python -m dotwright layouts 파일.py`가 후보마다 색 있는 초벌과 눈을 가늘게 뜬 세 단계 그림을 놓고, 사람의 크기와 빈 자리를 잰다.
"""
from dataclasses import dataclass

import numpy as np

from .clock import Clock
from .color import to_linear, to_oklab
from .look import hole
from .material import matte, paper
from .rays import Bulb, Rays
from .render import Scene, render
from .shape import ellipse, rect
from .sky import Sky

WHO = ("#f06848", "#5cc0b0", "#f0c050", "#b080d8")  # 주인공부터. 사람만 눈에 띄는 색으로 칠한다


@dataclass(frozen=True)
class Plan:
    """view: 시점. size: 화면의 도트. room: (왼쪽, 오른쪽, 깊이, 높이), 지도와 건물은 비운다.
    who: 사람의 (x, y, 폭, 키). 폭과 키는 화면의 도트다. 주인공을 맨 앞에 적는다. things: 큰 물건의 (x, y, z, w, d, h).
    flat: 벽이나 바닥에 붙는 면. (네 점, 색). windows: 볕이 드는 구멍. bulb: 등불의 (x, y, z). 밤에는 이것만 준다."""
    view: object
    size: tuple
    who: tuple
    room: tuple = None
    things: tuple = ()
    flat: tuple = ()
    windows: tuple = ()
    toward: tuple = (0.6, -0.8, -1)
    bulb: tuple = None

    def scene(self):
        light = dict(sun=None, bulbs=(Bulb(*self.bulb, reach=max(self.size) * 0.6),), dim=0.25) if self.bulb else dict(windows=self.windows, dim=0.42, power=1.8 if self.windows else 0.9)
        w, h = self.size
        scene = Scene(w, h, clock=Clock(0), sky=Sky(stops=((0, "#ff00ff"), (1, "#ff00ff"))), rays=Rays(self.view, toward=self.toward, step=0.14, **light))
        layer = scene.layer("plan")
        put = lambda shape, color: layer.paint(shape, matte(color), plane=True)
        if self.room:
            left, right, deep, high = self.room
            for shape, color in ((self.view.wall(left, deep, right - left, high), "#c4c0c8"), (self.view.side(left, 0, deep, high), "#c4c0c8"),
                                 (self.view.side(right, 0, deep, high), "#c4c0c8"), (self.view.floor(left, 0, right - left, deep), "#a89c98")):
                put(shape, color)
        else:
            put(self.view.lay(rect(0, 0, w, h)), "#a8a8a0")
        for quad, color in self.flat:
            put(self.view.face(*quad), color)
        for quad in self.windows:
            layer.paint(self.view.face(*quad), paper("#fff4d0"))
        for box in sorted(self.things, key=lambda b: -(np.array(b[:2]) @ -np.array(self.view.across[1]))):
            self.view.box(layer, *box, "#8c8494")
        return scene

    def people(self):
        """사람 자리의 어림. 머리는 둥글고 몸은 네모나다. 앞에 선 사람이 나중에 온다."""
        out = []
        for k, (x, y, w, h) in enumerate(self.who):
            sx, sy = (int(v) for v in self.view.at(x, y))
            head = min(h * 0.46, w * 0.9)
            out.append((k, y, ellipse(sx, sy - h + head / 2, head / 2, head / 2) | rect(int(sx - w / 2), int(sy - h + head * 0.9), int(w), int(h - head * 0.9))))
        return sorted(out, key=lambda p: -(p[1] * -self.view.across[1][1]))

    def draw(self):
        """(초벌 그림, 사람의 자리, 물건까지 놓인 자리)"""
        w, h = self.size
        image = render(self.scene()).image.copy()
        who, lead = np.zeros((h, w), bool), np.zeros((h, w), bool)
        for k, _, shape in self.people():
            m = _on(shape, w, h)
            image[m, :3] = tuple(bytes.fromhex(WHO[k % len(WHO)][1:]))
            who |= m
            lead = m if k == 0 else lead & ~m
        busy = who.copy()
        for box in self.things:
            for face in _faces(self.view, box):
                busy |= _on(face, w, h)
        for quad in (*self.windows, *(q for q, _ in self.flat)):
            busy |= _on(self.view.face(*quad), w, h)
        return image, who, lead, busy


def _on(shape, w, h):
    """화면 크기의 마스크. 밖으로 나간 부분은 버린다."""
    out = np.zeros((h, w), bool)
    x0, y0, x1, y1 = max(shape.x, 0), max(shape.y, 0), min(shape.x + shape.w, w), min(shape.y + shape.h, h)
    if x0 < x1 and y0 < y1:
        out[y0:y1, x0:x1] = shape.mask[y0 - shape.y:y1 - shape.y, x0 - shape.x:x1 - shape.x]
    return out


def _faces(view, box):
    x, y, z, w, d, h = box
    yield view.wall(x, y, w, h, z)
    yield view.side(x, y, d, h, z)
    yield view.side(x + w, y, d, h, z)
    yield view.floor(x, y, w, d, z + h)


def squint(image):
    """눈을 가늘게 뜨고 본 그림. 뭉갠 뒤 어둠, 중간, 밝음 셋으로만 나눈다."""
    light = to_oklab(to_linear(image[..., :3] / 255))[..., 0]
    h, w = light.shape
    small = light[:h // 4 * 4, :w // 4 * 4].reshape(h // 4, 4, w // 4, 4).mean((1, 3))
    low, high = np.percentile(small, 5), np.percentile(small, 97)
    three = np.array([[44, 36, 56], [140, 128, 140], [248, 236, 208]], np.uint8)[np.clip(((small - low) / max(high - low, 0.08) * 3).astype(int), 0, 2)]
    return np.repeat(np.repeat(three, 4, 0), 4, 1)


def measure(plan, drawn):
    """후보 하나를 잰 말들. '걸림:'으로 시작하면 고칠 자리다."""
    image, who, lead, busy = drawn
    h, w = who.shape
    ys, xs = np.nonzero(lead)
    if not len(ys):
        return ["걸림: 주인공이 화면 밖에 있습니다."]
    tall, (cx, cy) = (ys.max() - ys.min() + 1) / h, (xs.mean() / w, ys.mean() / h)
    empty, (ex, ey, ew, eh) = hole(busy)
    out = [f"주인공의 키 {tall:.0%}, 사람의 넓이 {who.mean():.0%}, 주인공의 자리 ({cx:.0%}, {cy:.0%}), 가장 넓은 빈 네모 {empty:.0%} ({ex}, {ey}) {ew}x{eh}"]
    if plan.room and tall < 0.33:
        out.append("걸림: 방에서 주인공이 작습니다. 화면 키의 셋에 하나는 넘깁니다. 시점을 당기거나 사람을 크게 찍으세요.")
    if cy > 0.72:
        out.append("걸림: 주인공이 바닥에 몰려 있습니다. 눈높이를 낮추거나 안쪽으로 들이세요.")
    if empty > (0.3 if plan.room else 0.5):  # 바깥에서는 하늘과 물이 비어도 된다
        out.append("걸림: 빈 자리가 넓습니다. 문장이 비어 있음을 말하는 것이 아니면 자르거나 채우세요.")
    if (image == (255, 0, 255)).all(-1).any():
        out.append("걸림: 방 밖이 보입니다(자홍색). 벽을 높이거나 넓히세요.")
    return out


def alike(a, b):
    """두 후보가 얼마나 같은 자리에 놓였는가 (0~1)."""
    share = lambda m, n: (m & n).sum() / max((m | n).sum(), 1)
    return 0.5 * share(a[1], b[1]) + 0.5 * share(a[3], b[3])


def board(drawn, scale=2, gap=8):
    """후보를 가로로. 위는 초벌, 아래는 눈을 가늘게 뜬 그림."""
    grow = lambda m: np.repeat(np.repeat(m, scale, 0), scale, 1)
    columns = []
    for image, *_ in drawn:
        top, low = grow(image[..., :3]), grow(squint(image))
        bar = np.full((gap, top.shape[1], 3), 245, np.uint8)
        columns += [np.concatenate([top, bar, low]), None]
    high = max(c.shape[0] for c in columns if c is not None)
    fill = lambda c: np.full((high, gap, 3), 245, np.uint8) if c is None else np.concatenate([c, np.full((high - c.shape[0], c.shape[1], 3), 245, np.uint8)])
    return np.concatenate([fill(c) for c in columns[:-1]], 1)
