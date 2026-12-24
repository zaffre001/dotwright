"""장면을 그림으로 만든다: 레이어별 조명 → 안개 → 카메라에 보이는 만큼 뒤에서 앞으로 합성 → 번짐 → 팔레트 맞춤."""
import runpy
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field, replace
from functools import partial

import numpy as np

from . import palette as pal
from .clock import Clock, Loop
from .color import luminance, rgb, to_srgb
from .layer import Layer
from .light import Figures, Light, blur, irradiance
from .noise import cells, hash2, smoothstep
from .shape import Shape
from .sky import Sky

PAN_SPEED = 100  # 확인용 애니메이션에서 카메라가 1초에 가는 도트 수
POOL = 0.8  # 볕이 닿은 타일이 이웃 색으로 다가가는 정도. 1이면 볕 속에서 타일의 줄눈이 사라진다
_TABLE_SHOTS = 40  # 팔레트를 뽑을 때 살펴보는 화면 수


@dataclass
class Scene:
    """view는 한 번에 보이는 폭이고, width는 맵 전체의 폭이다. wrap이면 오른쪽 끝이 왼쪽 끝과 이어진다."""
    width: int
    height: int
    sky: Sky
    light: Light = field(default_factory=Light)
    lamps: list = field(default_factory=list)
    layers: list = field(default_factory=list)  # 뒤에서 앞 순서
    clock: Clock = Clock()
    seed: int = 0
    view: int = 0  # 0이면 width와 같다
    wrap: bool = False
    figures: Figures = None  # 없으면 캐릭터의 색을 바꾸지 않는다
    beams: list = field(default_factory=list)  # 공기에 뜬 빛줄기
    palette: tuple = ()  # 참고 그림의 색(style.colors). 주면 배경이 이 색만 쓴다
    rays: object = None  # 공간에서 계산하는 빛(Rays). 시점으로 그린 방과 지도에 쓴다

    def __post_init__(self):
        self.view = self.view or self.width
        if self.rays and self.light == Light():
            self.light = self.rays.light()
        if self.view > self.width:
            raise ValueError(f"맵의 폭({self.width})이 보이는 폭({self.view})보다 좁습니다.")

    def layer(self, name, scroll=1.0, **options):
        """scroll은 카메라가 한 도트 갈 때 레이어가 움직이는 도트 수다. 멀수록 작게, 0이면 화면에 붙는다."""
        if name == "sky":
            raise ValueError("'sky'는 엔진이 Scene(sky=)의 하늘에 쓰는 이름입니다. 하늘에 면을 더할 때는 'dusk'나 'clouds'처럼 다른 이름을 쓰세요.")
        if any(name == other.name for other in self.layers):
            raise ValueError(f"'{name}' 레이어가 이미 있습니다.")
        wrap = self.wrap and scroll > 0
        layer = Layer(self._extent(name, scroll, wrap), self.height, name, scroll=scroll, wrap=wrap, clock=self.clock, light=self.light, rays=self.rays if scroll == 1 and not wrap else None, **options)
        self.layers.append(layer)
        return layer

    def _extent(self, name, scroll, wrap):
        if not wrap:
            # 앞쪽 레이어(scroll > 1)는 화면이 view보다 좁은 기기에서 더 멀리까지 보인다.
            return int(np.ceil(self.width * scroll + self.view * max(1 - scroll, 0) - 1e-6))
        # 카메라가 맵을 한 바퀴 돌면 이 레이어도 정확히 한 바퀴 돌아야 한다.
        extent = self.width * scroll
        if abs(extent - round(extent)) > 1e-6:
            raise ValueError(f"'{name}'의 폭이 {self.width} x {scroll} = {extent:g}입니다. 정수가 되도록 width나 scroll을 바꾸세요.")
        if extent < self.view:
            raise ValueError(f"'{name}'의 폭이 {extent:g}이라 한 화면({self.view})에 같은 그림이 두 번 보입니다. "
                             f"width를 {int(np.ceil(self.view / scroll))} 이상으로 늘리거나 scroll을 {self.view / self.width:.3g} 이상으로 올리세요.")
        return round(extent)


@dataclass(frozen=True)
class Beam:
    """먼지나 눈에 걸려 보이는 빛줄기. shape 안의 공기를 고르게 밝힌다. 두 개를 겹치면 가운데가 더 밝은 두 면이 된다.
    after: 이 레이어 바로 앞에 뜬다. 그보다 앞의 레이어는 빛줄기를 가린다."""
    shape: Shape
    color: str
    strength: float
    after: str  # 레이어의 이름. 레이어를 그대로 주어도 된다

    def __post_init__(self):
        object.__setattr__(self, "after", getattr(self.after, "name", self.after))


def offset(camera, scroll):
    """카메라의 왼쪽 끝이 camera일 때 레이어에서 보이기 시작하는 열. DotBackdrop.Place와 계산이 같아야 한다."""
    return int(np.floor(camera * scroll + 1e-6))


@dataclass
class Plate:
    """팔레트에 맞추기 전의 그림 한 장."""
    color: np.ndarray   # (H, W, 3) 선형 RGB
    mask: np.ndarray    # 그림이 있는 도트
    keep: np.ndarray    # 외톨이라도 지우지 않을 도트 (별, 불빛)
    glow: np.ndarray = None
    scroll: float = 1.0
    wrap: bool = False
    front: bool = False  # 캐릭터보다 앞에 그릴 레이어
    dusk: np.ndarray = None  # 으뜸가는 빛(해나 첫 등불)을 뺀 그림. 인물의 그림자가 된다
    spot: np.ndarray = None  # 도트마다 공간의 자리. 모르는 곳은 NaN
    wet: np.ndarray = None   # 공간의 물이 비추는 정도
    sway: np.ndarray = None  # 물결에 흔들리는 폭
    parts: dict = field(default_factory=dict)  # 이름 → 확인용 중간 결과

    @property
    def width(self):
        return self.color.shape[1]

    def compact(self):
        """여러 프레임을 들고 있어야 하므로 필요한 것만 반정밀도로 남긴다."""
        return replace(self, color=self.color.astype(np.float16), dusk=None if self.dusk is None else self.dusk.astype(np.float16), glow=None, parts={})

    def seen(self, camera, view):
        """카메라에 보이는 열 번호."""
        return (np.arange(view) + offset(camera, self.scroll)) % self.width


@dataclass
class Result:
    image: np.ndarray     # (H, W, 3) uint8
    views: dict           # 이름 → (H, W, 3) uint8, 중간 결과
    layers: dict          # 이름 → (1, H, W, 4) uint8, 레이어별 그림. 번짐은 들어가지 않는다.
    scene: Scene
    dusk: np.ndarray = None  # (H, W, 3) uint8, 으뜸가는 빛을 뺀 그림
    spot: np.ndarray = None  # (H, W, 3) 도트마다 공간의 자리
    cast: list = field(default_factory=list)  # 세운 인물들 (그림, 화면 x, 화면 y)


@dataclass
class Animation:
    loop: Loop
    index: np.ndarray     # (N, H, W) 팔레트 번호. 맵이 화면보다 넓으면 카메라가 훑고 지나간다.
    palette: np.ndarray   # (색 수, 3) uint8
    layers: dict          # 이름 → (N, H, W, 4) uint8. 움직이지 않는 레이어는 N이 1이다.
    scene: Scene
    dusk: np.ndarray = None  # (N, H, W) 으뜸가는 빛을 뺀 그림의 팔레트 번호
    spot: list = None        # 프레임마다 (H, W, 3) 공간의 자리


def _bytes(linear):
    return np.rint(to_srgb(linear) * 255).astype(np.uint8)


def _reflect(scene, plates, layer, pond, ys, xs):
    """물의 도트 (ys, xs)에 비친 풍경과 햇빛 반짝임. 줄마다 다른 시점에 흔들려서 물 전체가 한꺼번에 껌뻑이지 않는다.

    비친 풍경은 물이 화면 가운데 있을 때의 것이다. 화면보다 긴 물에는 해와 구름이 없는 하늘이 비친다.
    레이어가 저마다 다른 속도로 움직여서, 긴 물의 한 자리에 해를 그려 넣으면 해를 따라가지 못한다.
    """
    clock, late, long = scene.clock, hash2(0, ys, scene.seed + 5), pond.width > scene.view
    down = np.clip(ys - pond.line, 0, None)
    up = np.clip(np.rint(pond.line - 1 - down * pond.squash).astype(int), 0, scene.height - 1)
    u, n = cells(xs, 10 + down * 0.5, layer.period)
    sway = np.rint((clock.noise(u, ys / 1.3, 5, late, scene.seed + 77, n) - 0.5) * (2 + down * 0.35)).astype(int)

    camera = round((pond.center - scene.view / 2) / layer.scroll) if layer.scroll else 0
    if layer.wrap:
        left = int(np.floor(pond.center - layer.width / 2))
        at = left + (xs - left) % layer.width
    else:
        camera = int(np.clip(camera, 0, scene.width - scene.view))
        at = xs
    at = at - offset(camera, layer.scroll)  # 화면에서의 가로 위치
    image = np.zeros((len(xs), 3))
    for name, plate in plates.items():
        if long and plate.scroll == 0:
            if name == "sky":
                image = replace(scene.sky, sun=None, clouds=(), stars=0).render(1, scene.height, clock)[0][up, 0]
            continue
        start = offset(camera, plate.scroll)
        if not long:
            column = (np.clip(at + sway, 0, scene.view - 1) + start) % plate.width
        elif layer.wrap:
            # 물이 한 바퀴 도는 동안 비친 레이어도 정수 바퀴를 돌게 한다.
            ratio = plate.width / layer.width
            column = (np.floor((at + sway) * ratio * max(round(1 / ratio), 1) + 1e-6).astype(int) + start) % plate.width
        else:
            column = (at + sway + start) % (2 * plate.width)
            column = np.minimum(column, 2 * plate.width - 1 - column)  # 끝에서 되돌아온다
        image = np.where(plate.mask[up, column][:, None], plate.color[up, column], image)
    if scene.sky.sun:
        near = 0 if long else np.exp(-((at - scene.sky.sun[0]) / (16 + down * 0.7)) ** 2)
        u, n = cells(xs, 7, layer.period)
        streak = clock.noise(u, ys, 6, late, scene.seed + 78, n) > 0.88 - 0.4 * near
        shine = np.broadcast_to(0.25 + 0.75 * np.asarray(near), xs.shape)
        image = np.where(streak[:, None], image * 0.4 + rgb(scene.light.key) * shine[:, None], image)
    return image


def develop(scene):
    """레이어마다 빛과 안개까지 계산한 그림. 이름 → Plate, 뒤에서 앞 순서."""
    light, h = scene.light, scene.height
    image, glow, stars = scene.sky.render(scene.view, h, scene.clock)
    everywhere = np.ones((h, scene.view), bool)
    plates = {"sky": Plate(image, everywhere, stars, glow, scroll=0.0)}
    low = smoothstep(0.35, 0.85, np.arange(h)[:, None] / h)
    if scene.rays:
        scene.rays.gather(scene.layers)
    for layer in scene.layers:
        m = layer.mask
        if not m.any():
            continue
        received, parts = irradiance(layer, light, scene.lamps)
        dusk = spot = None
        if layer.rays:
            full, less, known = scene.rays.on(layer)
            received = np.where(known[..., None], full, received)
            dusk = np.where(known[..., None], scene.rays.color(layer.albedo, less), 0)
            spot = np.where((layer.side > 0)[..., None], layer.spot, np.nan)
        color = layer.albedo * (received + layer.glow[..., None])
        if layer.rays:
            sunlit = POOL * smoothstep(0.1, 0.5, luminance(full - less))[..., None]
            color = np.where(known[..., None], scene.rays.color(layer.albedo + layer.kin * sunlit, received + layer.glow[..., None]), color)
        if "shine" in parts:
            color = color + parts["shine"]
        color = np.where(layer.unlit[..., None], layer.albedo, color)
        for k, pond in enumerate(layer.ponds):
            ys, xs = np.nonzero(layer.water == k + 1)
            color[ys, xs] = color[ys, xs] * (1 - pond.strength * 0.6) + _reflect(scene, plates, layer, pond, ys, xs) * pond.strength
        fog = np.clip(layer.fog + layer.mist * low, 0, 1) * (1 - 0.8 * np.clip(layer.glow, 0, 1))
        color = color * (1 - fog[..., None]) + rgb(light.fog) * fog[..., None]
        if dusk is not None:
            dusk = np.where(known[..., None], dusk, color)
        plates[layer.name] = Plate(np.where(m[..., None], color, 0), m, m & (layer.keep | (layer.glow >= 1)), layer.glow,
                                   layer.scroll, layer.wrap, layer.depth < 0, dusk, spot, layer.wet if layer.wet.any() else None, layer.sway, parts={"albedo": layer.albedo, "light": received, **parts})
    return plates


def ripples(scene, ys, xs, width):
    """물결에 비친 것이 옆으로 밀리는 도트 수. 줄마다 다른 때에 흔들려 물 전체가 한꺼번에 껌뻑이지 않는다."""
    return np.rint((scene.clock.noise(xs / 14, ys / 1.4, 4, hash2(0, ys, scene.seed + 5), scene.seed + 77) - 0.5) * 5 * width).astype(int)


def _still_water(scene, image, spot, wet, sway):
    """공간의 물에 비친 것 (물의 줄, 칸, 색). 눈길을 수면에서 꺾어 보내 처음 만나는 도트의 색을 가져온다."""
    view, (h, w) = scene.rays.view, wet.shape
    ys, xs = np.nonzero((wet > 0) & np.isfinite(spot[..., 0]))
    if not len(ys):
        return ys, xs, None
    p = spot[ys, xs].astype(float)
    start, away = view.ray(xs + 0.5, ys + 0.5)
    e = away / np.linalg.norm(away, axis=1)[:, None] * (1, 1, -1)
    every = view.ray(*(a.ravel() + 0.5 for a in np.meshgrid(np.arange(w), np.arange(h))))
    look = every[1] / np.linalg.norm(every[1], axis=1)[:, None]
    depth = ((spot.reshape(-1, 3) - every[0]) * look).sum(1)
    hit, open_, veiled = np.full(len(ys), -1), np.full(len(ys), -1), np.zeros(len(ys), bool)
    t = 1.5
    while t < 900:
        left = np.flatnonzero(hit < 0)
        if not len(left):
            break
        q = p[left] + e[left] * t
        front = q[:, 1] > -getattr(view, "far", np.inf) * 0.6
        sx, sy = (np.floor(v).astype(int) for v in view.at(q[:, 0], np.where(front, q[:, 1], 0), q[:, 2]))
        ok = front & (sx >= 0) & (sx < w) & (sy >= 0) & (sy < h)
        left, q, k = left[ok], q[ok], (sy * w + sx)[ok]
        gap = ((q - every[0][k]) * look[k]).sum(1) - depth[k]
        with np.errstate(invalid="ignore"):
            on = (gap > 0) & (gap < 5 + t * 0.12) & (wet.ravel()[k] == 0)
        hit[left[on]] = k[on]
        far = np.isnan(depth[k])
        open_[left] = np.where(far | (gap > 0), k, open_[left])  # 자리를 모르는 하늘과 먼 산은 마지막에 지나간 것이 비친다
        veiled[left] = ~far & (gap > 0)
        t *= 1.035
        t += 0.4
    if veiled.any():  # 앞에 매단 등이 하늘을 가린 칸에는 같은 줄에서 가장 가까운 하늘이 비친다. 그러지 않으면 등 밑의 물에 세로 줄이 생긴다
        unknown, col = np.isnan(depth).reshape(h, w), np.arange(w)
        for row in np.unique(open_[veiled] // w):
            cols = np.flatnonzero(unknown[row])
            if len(cols):
                on = veiled & (open_ // w == row)
                open_[on] = row * w + cols[np.abs(cols[None] - open_[on][:, None] % w).argmin(1)]
    k = np.where(hit >= 0, hit, open_)
    row, col = k // w, k % w
    lost = k < 0
    if lost.any():  # 화면 밖으로 나간 눈길에는 수평선 가까운 하늘이 비친다
        sky = scene.sky.render(1, h, scene.clock)[0][:, 0]
    seen = image[row, col]
    if lost.any():
        seen[lost] = sky[h // 5]
    sheet = np.zeros((h, w, 3))
    sheet[ys, xs] = seen
    moved = np.clip(xs + ripples(scene, ys, xs, sway[ys, xs]), 0, w - 1)  # 물결은 수면에서 옆 도트에 비친 것을 끌어온다
    calm = (wet[ys, moved] <= 0) | ~np.isfinite(spot[ys, moved, 0])
    seen = sheet[ys, np.where(calm, xs, moved)]
    return ys, xs, seen


def pools(scene, camera=0):
    """화면에 드러난 물. (공간의 물이 비추는 정도, 흔들리는 폭, 물가의 줄로 비추는 물이 비추는 정도) 모두 (H, W)."""
    wet, sway, flat = (np.zeros((scene.height, scene.view)) for _ in range(3))
    for layer in scene.layers:
        at = (np.arange(scene.view) + offset(camera, layer.scroll)) % layer.width
        m = layer.mask[:, at]
        wet, sway = np.where(m, layer.wet[:, at], wet), np.where(m, layer.sway[:, at], sway)
        power = np.array([0.0, *(pond.strength for pond in layer.ponds)])
        flat = np.where(m, power[layer.water[:, at]], flat)
    return wet, sway, flat


def panes(scene, camera=0):
    """거울에 비친 도트마다 유리의 자리 (H, W, 3). 거울이 아니면 NaN. 앞뒤를 따질 때는 비친 것이 아니라 유리의 자리를 쓴다."""
    out = np.full((scene.height, scene.view, 3), np.nan)
    for layer in scene.layers if scene.rays else ():
        at = (np.arange(scene.view) + offset(camera, layer.scroll)) % layer.width
        out = np.where(layer.mask[:, at][..., None], layer.hit[:, at], out)
    return out


def shoot(scene, plates, camera=0):
    """왼쪽 끝이 camera인 화면. 색 수를 줄이기 전이다."""
    h, w = scene.height, scene.view
    image, glow = np.zeros((h, w, 3)), np.zeros((h, w))
    keep, front = np.zeros((h, w), bool), np.zeros((h, w), bool)
    dusk, spot = (np.zeros((h, w, 3)), np.full((h, w, 3), np.nan)) if scene.rays else (None, None)
    wet, sway = np.zeros((h, w)), np.zeros((h, w))
    names = [*plates, *(layer.name for layer in scene.layers if layer.name not in plates)]
    for beam in scene.beams:
        if beam.after not in names:
            raise ValueError(f"빛줄기를 띄울 레이어 '{beam.after}'이 없습니다. 있는 이름: {', '.join(names)}")
    for name, plate in plates.items():
        at = plate.seen(camera, w)
        m = plate.mask[:, at]
        image, glow = np.where(m[..., None], plate.color[:, at], image), np.where(m, plate.glow[:, at], glow)
        keep = np.where(m, plate.keep[:, at], keep)
        front |= m & plate.front
        wet = np.where(m, 0 if plate.wet is None else plate.wet[:, at], wet)
        sway = np.where(m, 0 if plate.sway is None else plate.sway[:, at], sway)
        if scene.rays and not plate.front:
            dusk = np.where(m[..., None], (plate.color if plate.dusk is None else plate.dusk)[:, at], dusk)
            spot = np.where(m[..., None], np.nan if plate.spot is None else plate.spot[:, at], spot)
        for beam in scene.beams:
            if beam.after == name:
                x0, y0 = beam.shape.x - camera, beam.shape.y
                a, b, c, d = max(y0, 0), min(y0 + beam.shape.h, h), max(x0, 0), min(x0 + beam.shape.w, w)
                if a < b and c < d:
                    image[a:b, c:d] += beam.shape.mask[a - y0:b - y0, c - x0:d - x0, None] * rgb(beam.color) * beam.strength
    if wet.any():
        for picture in (image, dusk):
            ys, xs, seen = _still_water(scene, picture.copy(), spot, wet, sway)
            if len(ys):
                part = wet[ys, xs][:, None]
                picture[ys, xs] = picture[ys, xs] * (1 - part) + seen * part
    hot = image * np.clip(glow, 0, 1)[..., None]
    # 번진 빛은 둘레에만 더한다. 빛나는 것 자신에게도 더하면 창이나 등에 얼룩이 생기고, 맨 앞의 어두운 틀에 더하면 뒤의 해가 비쳐 보인다.
    spill = scene.light.bloom * np.where(front, 0, 1 - np.clip(glow, 0, 1))[..., None]
    halo = spill * (0.6 * blur(hot, 3) + 0.8 * blur(hot, 11))
    if scene.rays:
        known = np.isfinite(spot[..., 0])
        glass = panes(scene, camera)
        air = scene.rays.shafts(np.nan_to_num(np.where(np.isfinite(glass), glass, spot)), known, (h, w))
        halo = halo if air is None else halo + air * ~front[..., None]
        dusk = dusk + halo
    return Plate(image + halo, np.ones((h, w), bool), keep, dusk=dusk, spot=spot, wet=wet if wet.any() else None, sway=sway)


def _views(scene, plates, final, camera):
    """카메라에 보이는 중간 결과."""
    views = {}
    for name in ("albedo", "normal", "light", "shadow", "occlusion"):
        view = np.zeros((scene.height, scene.view, 3))
        for plate in plates.values():
            if name in plate.parts:
                at = plate.seen(camera, scene.view)
                part, m = plate.parts[name][:, at], plate.mask[:, at]
                view[m] = (part if part.ndim == 3 else np.repeat(part[..., None], 3, axis=-1))[m]
        views[name] = (np.clip(view, 0, 1) * 255).astype(np.uint8) if name in ("normal", "shadow", "occlusion") else _bytes(view)
    return {**views, "before-palette": _bytes(final.color)}


def _table(plates, colors, fixed=()):
    if fixed:
        return np.array([rgb(c) for c in dict.fromkeys(fixed)])
    return pal.build(np.concatenate([c[p.mask] for p in plates for c in (p.color, p.dusk) if c is not None]).astype(float), colors)


def _snap(plate, table):
    """잡픽셀을 치우기 전의 팔레트 번호 (H, W). 빈 곳은 -1이다."""
    color = np.where(plate.mask[..., None], plate.color, table[0]).astype(float)
    return np.where(plate.mask, pal.snap(color, table), -1)


def _fit(plate, table):
    return pal.tidy(_snap(plate, table), plate.keep, table, wrap=plate.wrap)


def _cutouts(plates, table):
    """투명 배경 그림 (N, H, W, 4). 모든 프레임이 같으면 한 장만 남긴다.

    table은 모든 레이어가 함께 쓰는 팔레트다. 따로 뽑으면 앞뒤 레이어에 조금씩 다른 색이 생겨, 겹쳤을 때 경계에 부스러기가 남는다.
    """
    index = np.array([_fit(p, table) for p in plates])
    mask = index >= 0
    frames = np.concatenate([_bytes(table)[index] * mask[..., None], np.where(mask, 255, 0)[..., None]], axis=-1).astype(np.uint8)
    return frames[:1] if (frames == frames[0]).all() else frames


def render(scene, colors=63, camera=0):
    """한 순간의 그림. colors는 결과의 최대 색 수다."""
    if not scene.wrap and not 0 <= camera <= scene.width - scene.view:
        raise ValueError(f"카메라 위치는 0~{scene.width - scene.view}입니다.")
    plates = develop(scene)
    final = shoot(scene, plates, camera)
    table = _table([final], colors, scene.palette)
    common = _table(plates.values(), colors, scene.palette)  # 레이어에는 화면 밖의 것도 있으므로 화면의 팔레트를 쓰지 않는다
    layers = {name: _cutouts([p], common) for name, p in plates.items()}
    index = _fit(final, table)
    image = _bytes(table)[index]
    # 마지막에 치운 잡픽셀. 한곳에 몰려 있으면 치울 것이 아니라 그곳을 고쳐 그린다.
    specks = np.where((_snap(final, table) != index)[..., None], np.uint8([255, 0, 80]), image // 3)
    dusk = None if final.dusk is None else _bytes(table)[_fit(replace(final, color=final.dusk), table)]
    return Result(image, {**_views(scene, plates, final, camera), "specks": specks}, layers, scene, dusk, final.spot)


def journey(scene, loop):
    """확인용 애니메이션의 프레임마다 카메라 위치. 이어지는 맵은 한 바퀴를 돌고, 넓은 맵은 끝까지 갔다가 돌아온다."""
    distance = scene.width if scene.wrap else 2 * (scene.width - scene.view)
    turns = max(int(np.ceil(distance / (PAN_SPEED * loop.seconds))), 1)
    t = np.arange(turns * loop.frames) / (turns * loop.frames)
    return np.floor((t if scene.wrap else np.minimum(t, 1 - t)) * distance).astype(int)


def _frame(path, loop, k):
    """k번 프레임의 레이어들과, 그 프레임이 나오는 모든 화면."""
    scene = runpy.run_path(path)["build"](loop.at(k))
    plates = develop(scene)
    shots = [shoot(scene, plates, camera).compact() for camera in journey(scene, loop)[k::loop.frames]]
    return shots, {name: plate.compact() for name, plate in plates.items()}


def animate(path, loop, colors=63):
    """장면 파일을 한 바퀴 그린다. 프레임끼리 기다릴 일이 없으므로 나눠서 동시에 계산한다."""
    with ProcessPoolExecutor() as pool:
        frames = list(pool.map(partial(_frame, str(path), loop), range(loop.frames)))
        shots = [shot for turn in zip(*(shots for shots, _ in frames)) for shot in turn]
        scene = runpy.run_path(str(path))["build"](loop.at(0))
        table = _table(shots[::-(-len(shots) // _TABLE_SHOTS)], colors, scene.palette)
        index = np.array(list(pool.map(partial(_fit, table=table), shots, chunksize=4))).astype(np.uint8)
        dusk = spot = None
        if shots[0].dusk is not None:
            dusk = np.array(list(pool.map(partial(_fit, table=table), [replace(s, color=s.dusk) for s in shots], chunksize=4))).astype(np.uint8)
            spot = [s.spot for s in shots]
        names = [name for name in ("sky", *(layer.name for layer in scene.layers)) if any(name in plates for _, plates in frames)]
        stacks = []
        for name in names:
            some = next(plates[name] for _, plates in frames if name in plates)
            nothing = np.zeros_like(some.mask)
            blank = replace(some, color=np.zeros_like(some.color), mask=nothing, keep=nothing)
            stacks.append([plates.get(name, blank) for _, plates in frames])
        layers = dict(zip(names, pool.map(partial(_cutouts, table=table), stacks)))
    return Animation(loop, index, _bytes(table), layers, scene, dusk, spot)
