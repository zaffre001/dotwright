"""빛. 레이어의 높이 지도 하나에서 면의 방향, 그림자, 틈새 어둠을 모두 계산한다."""
from dataclasses import dataclass, replace

import numpy as np

from .color import luminance, rgb, to_srgb
from .noise import smoothstep

REACH = 56  # 그림자를 찾아 나아가는 거리
STEPS = 3  # 등불에 다가갈 때 캐릭터가 밝아지는 횟수. DotBackdrop.Steps와 같아야 한다


@dataclass(frozen=True)
class Lamp:
    x: float
    y: float
    color: str
    radius: float = 80
    intensity: float = 1.0
    z: float = 14  # 기준면에서 앞으로 나온 거리
    softness: float = 0.12
    figures: bool = True  # 광원 비트. 캐릭터도 비춘다. 날아다니는 빛은 끈다


@dataclass(frozen=True)
class Figures:
    """캐릭터가 받는 빛. 그림에는 나오지 않고 배치 정보로만 나간다.

    광원 비트가 켜진 등불을 장면에서 스스로 모은다. Unity가 등불과의 거리로 단계를 골라 몸 전체의 색에 곱한다.
    """
    dark: str       # 빛이 닿지 않는 곳에서 곱하는 색
    lamp: str = ""  # 가장 밝은 단계에서 더하는 색. 비우면 등불마다 제 색으로 비춘다

    def light(self, lamps):
        """(등불, 빛깔 번호) 목록과 곱하는 색(선형) 목록. 색은 dark 다음에 빛깔마다 STEPS개씩, 어두운 쪽부터 놓는다."""
        lamps = [lamp for lamp in lamps if lamp.figures]
        colors = list(dict.fromkeys(self.lamp or lamp.color for lamp in lamps))
        dark, shades = rgb(self.dark), [rgb(self.dark)]
        for color in colors:
            # 등불 색을 그대로 더하면 푸른 빛 아래에서 살빛이 죽는다. 흰색을 절반 섞어 옅게 물들인다.
            tint = rgb(self.lamp) if self.lamp else 0.31 + 0.31 * to_srgb(rgb(color))
            shades += [dark + tint * k / STEPS for k in range(1, STEPS + 1)]
        return [(lamp, colors.index(self.lamp or lamp.color)) for lamp in lamps], shades


@dataclass(frozen=True)
class Light:
    """장면 전체의 빛. azimuth는 화면에서 해가 있는 방향(0 오른쪽, 90 위), elevation은 화면 앞쪽으로 들린 각도."""
    sky: str = "#5a6a90"
    ground: str = "#403038"
    key: str = "#ffd0a0"
    key_intensity: float = 1.0
    azimuth: float = 130
    elevation: float = 35
    ambient: float = 0.5
    occlusion: float = 0.6
    fog: str = "#8890a8"
    bands: int = 14        # 빛의 세기를 나누는 단계 수. 0이면 나누지 않는다.
    bloom: float = 0.5

    @property
    def toward(self):
        """해를 향하는 단위 벡터 (오른쪽, 아래, 화면 앞)."""
        az, el = np.radians(self.azimuth), np.radians(self.elevation)
        return np.array([np.cos(az) * np.cos(el), -np.sin(az) * np.cos(el), np.sin(el)])


def blur(a, radius):
    """가우시안 흐림. 번진 빛의 띠가 네모나 보이지 않게, 상자 흐림을 겹치지 않고 그대로 계산한다."""
    sigma = radius * 0.62
    reach = int(np.ceil(sigma * 3))
    weight = np.exp(-0.5 * (np.arange(-reach, reach + 1) / sigma) ** 2)
    for axis in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[axis] = (reach, reach)
        wide, n = np.pad(a, pad, mode="edge"), a.shape[axis]
        a = sum(w * np.take(wide, np.arange(k, k + n), axis) for k, w in enumerate(weight / weight.sum()))
    return a


def normals(z, rise=0.35, fall=1.6):
    """높이의 기울기. 옆이 더 높을 때는 거의 무시해서, 물체의 윤곽선이 뒤쪽 벽에 번지지 않게 한다."""
    p = np.pad(z, 1, mode="edge")
    side = lambda a: np.clip(a - z, -fall, rise)
    gx = (side(p[1:-1, 2:]) - side(p[1:-1, :-2])) / 2
    gy = (side(p[2:, 1:-1]) - side(p[:-2, 1:-1])) / 2
    n = np.stack([-gx, -gy, np.ones_like(z)], axis=-1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def key_shadow(z, direction, slope, reach=REACH):
    """해 쪽으로 한 도트씩 나아가며, 빛줄기보다 높은 것이 있으면 그늘로 본다."""
    h, w = z.shape
    ys, xs = np.mgrid[0:h, 0:w]
    horizon = np.full(z.shape, -np.inf)
    for t in range(1, reach + 1):
        sx = np.clip(np.rint(xs + direction[0] * t).astype(int), 0, w - 1)
        sy = np.clip(np.rint(ys + direction[1] * t).astype(int), 0, h - 1)
        np.maximum(horizon, z[sy, sx] - slope * t, out=horizon)
    return 1 - smoothstep(0.4, 2.2, horizon - z)


def lamp_light(z, normal, lamp, depth):
    """등불 하나가 만드는 빛. 등에서 각도별로 뻗어 나가며 가장 높은 장애물의 기울기를 누적해 그림자를 구한다."""
    h, w = z.shape
    lz, r = lamp.z + depth, int(np.ceil(lamp.radius))
    y0, y1, x0, x1 = max(int(lamp.y) - r, 0), min(int(lamp.y) + r + 1, h), max(int(lamp.x) - r, 0), min(int(lamp.x) + r + 1, w)
    out = np.zeros(z.shape)
    if y0 >= y1 or x0 >= x1 or abs(lz) >= lamp.radius:
        return out
    count = int(2 * np.pi * r) + 8
    angle = np.arange(count) / count * 2 * np.pi
    radii = np.arange(1, r + 1)
    sx = np.clip(np.rint(lamp.x + np.cos(angle)[:, None] * radii).astype(int), 0, w - 1)
    sy = np.clip(np.rint(lamp.y + np.sin(angle)[:, None] * radii).astype(int), 0, h - 1)
    horizon = np.maximum.accumulate((z[sy, sx] - lz) / radii, axis=1)

    ys, xs = np.mgrid[y0:y1, x0:x1]
    dx, dy = lamp.x - xs, lamp.y - ys
    flat = np.hypot(dx, dy)
    local, n = z[y0:y1, x0:x1], normal[y0:y1, x0:x1]
    dz = lz - local
    dist = np.sqrt(flat ** 2 + dz ** 2) + 1e-6
    a = np.rint(np.arctan2(-dy, -dx) / (2 * np.pi) * count).astype(int) % count
    before = np.clip(flat.astype(int) - 3, 0, r - 1)
    shade = smoothstep(0, lamp.softness, horizon[a, before] - (local - lz) / np.maximum(flat, 1))
    facing = np.clip((n[..., 0] * dx + n[..., 1] * dy + n[..., 2] * dz) / dist, 0, 1)
    falloff = np.clip(1 - (dist / lamp.radius) ** 2, 0, 1) ** 2
    out[y0:y1, x0:x1] = falloff * (0.25 + 0.75 * facing) * (dz > 0) * np.where(flat < 4, 1, 1 - shade)
    return out * lamp.intensity


def seep(z, lamp, depth):
    """뒤에 있는 등불이 비치는 천으로 새어 나오는 빛. 면의 방향을 따지지 않고 등불과의 거리만 본다."""
    h, w = z.shape
    ys, xs = np.mgrid[0:h, 0:w]
    far = np.hypot(xs - lamp.x, ys - lamp.y) / lamp.radius
    return np.clip(1 - far ** 2, 0, 1) ** 2 * (z >= lamp.z + depth) * lamp.intensity


def shine(z, n, light, lamps, depth):
    """광택. 빛이 눈으로 곧장 튀는 자리만 두 단계로 뜬다. 부드럽게 번지면 플라스틱처럼 보인다."""
    step = lambda s: 0.45 * (s > 0.86) + 0.55 * (s > 0.95)
    half = lambda d: d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6)
    out = step((n * half(light.toward + (0, 0, 1))).sum(-1))[..., None] * rgb(light.key) * light.key_intensity
    ys, xs = np.mgrid[0:z.shape[0], 0:z.shape[1]]
    for lamp in lamps:
        away = np.stack([lamp.x - xs, lamp.y - ys, lamp.z + depth - z], axis=-1).astype(float)
        far = np.linalg.norm(away, axis=-1, keepdims=True)
        near = np.clip(1 - far[..., 0] / lamp.radius, 0, 1) * lamp.intensity * (away[..., 2] > 0)
        out = out + (step((n * half(away / far + (0, 0, 1))).sum(-1)) * near)[..., None] * rgb(lamp.color)
    return out


def irradiance(layer, light, lamps):
    """레이어가 받는 빛의 양 (H, W, 3)과 확인용 중간 결과.

    등불은 카메라와 같은 속도로 움직이는 레이어만 비춘다. 속도가 다르면 빛이 등불에서 떨어져 나간다.
    """
    lamps = lamps if layer.scroll == 1 else []
    if not layer.wrap:
        return _irradiance(layer.z, layer.plane, layer.face, layer.depth, light, lamps, layer.gloss, layer.through)
    # 이어지는 레이어는 반대쪽 끝을 덧대어 계산하고 잘라 낸다. 그림자와 빛이 끝을 넘어간다.
    w = layer.width
    pad = int(max([REACH, *(np.ceil(lamp.radius) for lamp in lamps)])) + 2
    around = [replace(lamp, x=lamp.x % w + turn * w + pad) for lamp in lamps for turn in (-1, 0, 1)]
    around = [lamp for lamp in around if pad - lamp.radius - 1 <= lamp.x <= pad + w + lamp.radius + 1]
    z, plane, face, gloss, through = (np.pad(a, ((0, 0), (pad, pad)), mode="wrap") for a in (layer.z, layer.plane, layer.face, layer.gloss, layer.through))
    total, parts = _irradiance(z, plane, face, layer.depth, light, around, gloss, through)
    return total[:, pad:-pad], {name: part[:, pad:-pad] for name, part in parts.items()}


def _level(a, face):
    """면마다 고르게 편 값. 면이 아닌 곳은 그대로 둔다."""
    on = face > 0
    if not on.any():
        return a
    count = np.maximum(np.bincount(face[on]), 1)
    flat = a.reshape(*face.shape, -1).copy()
    for k in range(flat.shape[-1]):
        flat[on, k] = (np.bincount(face[on], flat[on, k]) / count)[face[on]]
    return flat.reshape(a.shape)


def _irradiance(z, plane, face, depth, light, lamps, gloss, through):
    n = _level(np.where(face[..., None] > 0, normals(z, 3, 3), normals(z)), face)
    n[plane] = 0, 0, 1  # 화면을 마주 본다
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    up = 0.5 - 0.5 * n[..., 1]
    ao = 1 - light.occlusion * smoothstep(0.3, 7, blur(z, 5) - z)
    ambient = (rgb(light.sky) * up[..., None] + rgb(light.ground) * (1 - up[..., None])) * (light.ambient * ao[..., None])

    az, el = np.radians(light.azimuth), np.radians(light.elevation)
    direction = np.array([np.cos(az), -np.sin(az)])
    toward = np.array([direction[0] * np.cos(el), direction[1] * np.cos(el), np.sin(el)])
    shadow = key_shadow(z, direction, np.tan(el))
    key = np.clip(n @ toward, 0, 1) * shadow * light.key_intensity
    total = ambient + key[..., None] * rgb(light.key)
    for lamp in lamps:
        total = total + lamp_light(z, n, lamp, depth)[..., None] * rgb(lamp.color)
    if through.any():
        for lamp in lamps:
            total = total + (seep(z, lamp, depth) * through)[..., None] * rgb(lamp.color)
    total = _level(total, face)
    if light.bands:
        level = np.maximum(luminance(total), 1e-6) ** (1 / 2.2)
        total = total * ((np.maximum(np.rint(level * light.bands), 0.5) / light.bands / level) ** 2.2)[..., None]
    parts = {"normal": n * 0.5 + 0.5, "shadow": shadow, "occlusion": ao}
    if gloss.any():
        parts["shine"] = shine(z, n, light, lamps, depth) * (gloss * shadow)[..., None]
    return total, parts
