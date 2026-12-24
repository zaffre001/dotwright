"""다 그린 배경 위에 찍은 그림(stamp)을 세운다. 인물의 색은 배경의 팔레트에 섞지 않으므로 찍은 도트가 그대로 나온다.

장면 파일에 `act(stage)`를 두면 프레임마다 부른다. 아래쪽에 선 것이 앞에 온다. 맨 앞 레이어(depth가 음수)는 인물을 늘 가리고, 발밑 줄(base)이 있는 레이어는 그보다 위에 선 인물만 가린다.
"""
import runpy

import numpy as np

from .color import from_oklab, luminance, rgb, to_linear, to_oklab, to_srgb
from .light import STEPS, blur
from .look import _parts, faces
from .mold import beside, gleam, shaded
from .palette import tidy
from .rays import ease, hue
from .render import animate, journey, offset, panes, pools, render, ripples
from .space import CLOUD
from .stamp import OUTLINE, pixels

WARM = ((0.45, "#ffb058"), (0.72, "#c46848"), (1.0, "#743e48"))  # 불을 마주 보는 테두리. (거리, 색)
DUSK = "#181a30"


def _rgb(color):
    return tuple(bytes.fromhex(color[1:]))


def lay(image, art, x, y, shade=1.0):
    """발밑의 한가운데가 (x, y)에 오게 놓는다. shade는 색에 곱하는 빛이다."""
    h, w = art.shape[:2]
    top, left = y - h, x - w // 2
    a, b = max(-top, 0), max(-left, 0)
    view = image[max(top, 0):max(y, 0), max(left, 0):max(left + w, 0)]
    part = art[a:a + view.shape[0], b:b + view.shape[1]]
    on = part[..., 3] > 0
    view[on] = np.rint(to_srgb(np.clip(to_linear(part[on][:, :3] / 255) * shade, 0, 1)) * 255)


def rim(art, x, y, fire, reach=120, tones=WARM):
    """불을 마주 보는 바깥 테두리만 남긴 그림. 몸 안쪽과 얼굴은 건드리지 않는다."""
    h, w = art.shape[:2]
    solid = np.pad(art[..., 3] > 0, 2)
    line = (art[..., :3] == _rgb(OUTLINE)).all(-1) & (art[..., 3] > 0)
    out = np.zeros_like(art)
    for j, i in zip(*np.nonzero(line)):
        dx, dy = fire[0] - (x - w // 2 + i), fire[1] - (y - h + j)
        far = np.hypot(dx, dy)
        sx, sy = (int(np.sign(dx)) if abs(dx) > far * 0.38 else 0), (int(np.sign(dy)) if abs(dy) > far * 0.38 else 0)
        if sx and not solid[2 + j, 2 + i + sx] or sy and not solid[2 + j + sy, 2 + i]:  # 아니면 불 쪽이 몸으로 막혀 있다
            for near, color in tones:
                if far < reach * near:
                    out[j, i] = (*_rgb(color), 255)
                    break
    return out


def steady(line, least=3):
    """세 도트가 안 되는 토막을 버린다. 가파른 윤곽에서 빛 테두리와 검은 테두리가 번갈아 나와 점선이 되는 것을 막는다."""
    out, left = line.copy(), {(int(j), int(i)) for j, i in zip(*np.nonzero(line[..., 3]))}
    while left:
        run = [left.pop()]
        for j, i in run:
            near = {(j + b, i + a) for a in (-1, 0, 1) for b in (-1, 0, 1)} & left
            left -= near
            run += near
        if len(run) < least:
            for j, i in run:
                out[j, i] = 0
    return out


class Stage:
    """한 프레임의 무대. clock으로 시각을 보고 put으로 세운다."""

    def __init__(self, image, scene, clock, camera=0, front=(), stands=(), dusk=None, spot=None):
        self.dusk, self.spot, self.people, self.echoes, self.dips = dusk, spot, [], [], []
        self.image, self.scene, self.clock, self.camera, self.front = image, scene, clock, camera, front
        self.lamps, self.shades = scene.figures.light(scene.lamps) if scene.figures else ([], [1.0])
        self.things, self.stands = [], stands
        self.faces, self.veiled, self.glaring = {}, set(), set()  # 사람마다의 얼굴 자리, 그 앞을 눈송이가 가린 사람, 밤인데 낮처럼 밝은 것
        self.behind = image.copy() if stands else None

    def light(self, x, y):
        """그 자리에서 몸 전체에 곱하는 빛. 가까운 등불 하나를 따라 네 단계로 밝아진다."""
        near, tint = max(((1 - np.hypot(x - lamp.x, y - lamp.y) / lamp.radius, tint) for lamp, tint in self.lamps), default=(0, 0))
        return self.shades[tint * STEPS + int(np.ceil(near * STEPS)) if near > 0 else 0]

    def put(self, art, x, y, flip=False, order=None, light=None, shadow=0, fire=None, reach=120, tones=WARM, dusk=DUSK, water=None, sink=None, night=None):
        """art는 찍은 그림이거나 (H, W, 4) 배열이다. order가 클수록 앞에 온다. 비우면 y다.
        light: 몸에 곱하는 빛. 비우면 등불과의 거리로 정하고, 스스로 빛나는 것에는 1을 준다.
        shadow: 발밑 그늘의 반폭. dusk: 그늘의 색. 낮에는 땅보다 조금 어두운 색을 준다. fire: 테두리를 물들일 불의 (x, y).
        water: 물가의 줄. 주면 그 줄 아래의 물(set_mirror를 준 곳)에 거꾸로 비친다. 물보다 높은 데 선 사람은 그만큼 떨어져 비친다.
        sink: 수면의 줄. 그 아래에 잠긴 부분은 물빛에 섞여 흐려진다. 찌, 배, 물에 선 다리에 쓴다.
        night: 밤의 빛깔(#6078c0). Rays가 없는 밤에 준다. 낮처럼 밝게 찍은 몸이 밤빛에 잠기고, 불이나 달을 등진 면이 짙어지고, 검은 테두리가 재질의 짙은 색이 된다.
        불(fire)에 가까울수록 제 색이 돌아온다. 불이 없으면 Light의 azimuth에 뜬 달이 비춘다. 불꽃, 등불, 글자처럼 스스로 빛나는 것에는 주지 않는다."""
        art = art if isinstance(art, np.ndarray) else pixels(art)
        art = plain = art[:, ::-1] if flip else art
        x, y = int(x), int(y)
        if night:
            art = self._night(art, x, y, night, fire, reach)
        elif not self.scene.rays and self._back(art, x, y).mean() < 0.45:
            self.glaring.add(len(self.things))
        if sink is not None and y > sink:
            art = art.copy()
            top, left = y - art.shape[0], x - art.shape[1] // 2
            for j in range(max(int(sink) - top, 0), art.shape[0]):
                for i in np.flatnonzero(art[j, :, 3]):
                    if 0 <= top + j < self.image.shape[0] and 0 <= left + i < self.image.shape[1]:
                        art[j, i, :3] = np.rint(art[j, i, :3] * 0.35 + self.image[top + j, left + i] * 0.65)
        light = self.light(x, y - art.shape[0] / 2) if light is None else light
        if water is not None:
            self.dips.append((art, x, y, light, int(water)))
        self.things.append((y if order is None else order, art, x, y, light, shadow, fire, reach, tones, dusk, plain))

    def _night(self, art, x, y, night, fire, reach):
        """Rays 없는 밤에 선 몸. 불에서 reach의 절반보다 멀어지면 네 단계로 밤빛에 잠긴다."""
        h = art.shape[0]
        toward = self.scene.light.toward[:2] if fire is None else np.array([fire[0] - x, fire[1] - (y - h / 2)], float)
        near = 0.0 if fire is None else np.ceil(np.clip(1.5 - np.hypot(*toward) / reach, 0, 1) * STEPS) / STEPS
        # 밤빛을 그대로 곱하면 살빛이 잿빛으로 죽는다. 흰빛을 넉넉히 섞는다
        cold = 0.8 + 0.2 * hue(night)
        tone = cold / luminance(cold) * 0.64 * (1 - near) + near * np.array([1.0, 0.97, 0.92])
        calm = np.zeros(art.shape[:2], bool)  # 얼굴에 면을 나누면 얼룩으로 보인다. 얼굴의 빛은 테두리가 맡는다
        for x0, y0, x1, y1 in faces(art):
            calm[max(y0, 0):y1, max(x0, 0):x1] = True
        return shaded(art, toward, tone, None, night, strength=1 + 0.6 * near, back=self._back(art, x, y), calm=calm)

    def shade(self, x, y, half, fire=None, color=DUSK):
        """발밑의 그늘. 불이 있으면 불에서 멀어지는 쪽으로 길게 눕는다."""
        ys, xs = np.mgrid[0:self.image.shape[0], 0:self.image.shape[1]]
        away = np.zeros(2)
        if fire is not None:
            away = np.array([x - fire[0], (y - fire[1]) * 1.6])
            away = away / (np.hypot(*away) + 1e-6)
        for far, thick in ((0, 2.2), (0.45, 1.9), (0.8, 1.4)) if fire is not None else ((0, 2.0),):
            cx, cy = x + away[0] * half * far, y - 1 + away[1] * 2.5 * far
            self.image[((xs - cx) / (half * (1 - 0.25 * far))) ** 2 + ((ys - cy) / thick) ** 2 < 1] = _rgb(color)

    def stand(self, art, x, y, z=0, flip=False, gain=1.0, contact=0.22, shine=()):
        """공간의 (x, y, z)에 세운다. Rays가 있는 장면에 쓴다. 받는 빛, 빛을 마주 보는 테두리, 바닥과 벽에 지는 그림자, 앞의 물건에 가려지는 것을 모두 스스로 정한다.
        gain으로 몸을 더 밝히거나 어둡게 한다. contact는 발밑 그늘의 반폭(몸 폭에 대한 비율)이고 0이면 없다.
        shine: 스스로 빛나는 색들. 든 등의 유리, 불은 밤에도 어두워지지 않는다."""
        if not self.scene.rays:
            raise ValueError("stand는 Scene에 rays를 준 장면에서만 씁니다. 다른 장면에서는 put을 씁니다.")
        art = art if isinstance(art, np.ndarray) else pixels(art)
        art = art[:np.nonzero(art[..., 3].any(1))[0].max() + 1]  # 밑에 빈 줄이 있으면 발이 바닥에서 뜬다
        art = art.copy() if len(shine) else art
        for color in shine:  # 투명도 254는 스스로 빛난다는 표시다
            art[(art[..., 3] > 0) & (art[..., :3] == _rgb(color)).all(-1), 3] = 254
        self.people.append((art[:, ::-1] if flip else art, float(x), float(y), float(z), gain, contact, None))

    def together(self, parts, x, y, gain=1.0, contact=0.22):
        """맞닿은 인물들을 한자리에 세운다. parts는 [(그림, 왼쪽, 위)]로, sheet에서 한 캔버스에 놓고 맞춘 자리 그대로다. 모두를 합친 네모의 아랫변 한가운데가 공간의 (x, y)에 온다.
        따로 stand로 세우면 몇 도트씩 어긋나 가위가 눈을 가린다. 뒤에 적은 것이 앞에 온다. 도구를 든 사람을 뒤에 적는다."""
        parts = [(art if isinstance(art, np.ndarray) else pixels(art), int(left), int(top)) for art, left, top in parts]
        parts = [(art[:np.nonzero(art[..., 3].any(1))[0].max() + 1], left, top) for art, left, top in parts]
        x0, x1 = min(p[1] for p in parts), max(p[1] + p[0].shape[1] for p in parts)
        low = max(p[2] + p[0].shape[0] for p in parts)
        view = self.scene.rays.view
        sx, sy = (int(v) for v in view.at(x, y))
        for art, left, top in parts:
            h, w = art.shape[:2]
            at = sx - (x1 - x0) // 2 + left - x0 + w // 2, sy - (low - top - h)
            self.people.append((art, x + (at[0] - sx) / view.scale(y), float(y), 0.0, gain, contact, at))

    def reflect(self, glass, art, x, y, z=0, flip=False, gain=1.0, tall=None):
        """거울 glass(view.mirror)에 비친 인물. art는 비친 모습(대개 뒤통수와 등)을 비친 크기로 새로 찍은 것이고, 자리는 stand에 준 것을 그대로 적는다.
        유리 밖과 거울 앞에 놓인 물건에는 저절로 잘린다. 크기는 진짜 키에 glass.scale(y) / view.scale(y)를 곱해 정한다.
        tall은 앞모습의 발에서 머리 꼭대기까지의 도트다. 주면 뒷모습의 꼭대기를 그 높이에 맞춘다. 머리와 어깨만 찍었을 때 쓴다."""
        art = art if isinstance(art, np.ndarray) else pixels([[glass.tint(c, CLOUD / 2) if c else None for c in row] for row in art])
        art = art[:np.nonzero(art[..., 3].any(1))[0].max() + 1]
        if tall:
            z = tall / self.scene.rays.view.scale(y) - art.shape[0] / glass.scale(y)
        self.echoes.append((glass, art[:, ::-1] if flip else art, np.array([x, y, z], float), gain))

    def _back(self, art, x, y):
        """그림이 놓일 자리의 배경 밝기 (H, W). 화면 밖은 가장자리의 것이다."""
        h, w = art.shape[:2]
        rows, cols = np.clip(np.arange(y - h, y), 0, self.image.shape[0] - 1), np.clip(np.arange(x - w // 2, x - w // 2 + w), 0, self.image.shape[1] - 1)
        return blur(to_oklab(to_linear(self.image[rows][:, cols] / 255))[..., 0], 3)

    def _tone(self, foot, w, h, gain):
        """세운 몸의 색에 곱하는 빛과 볕을 받는 정도."""
        rays = self.scene.rays
        soft, sun = self._glow(foot, w, h)
        total = ease((soft + hue(rays.sun or "#ffffff") * sun * 0.62 * rays.power)[None])[0]
        # 빛깔을 그대로 곱하면 살빛이 죽는다. 흰빛을 넉넉히 섞고, 그늘에서도 눈이 읽히게 밝기를 몇 단계로 묶는다
        level = np.clip(np.rint(luminance(total) ** (1 / 2.2) * 8) / 8, 0.62, 1.06) ** 2.2
        tint = 0.72 + 0.28 * total / luminance(total)
        return tint / luminance(tint) * level * gain, sun

    def _mirrored(self, open_glass):
        """거울 속의 인물. 유리가 드러난 도트에만 그린다."""
        front = np.append(self.scene.rays.view.across[1], 0.0)
        for glass, art, foot, gain in sorted(self.echoes, key=lambda e: -(e[2] @ front)):  # 거울 속에서는 앞뒤가 뒤집힌다
            h, w = art.shape[:2]
            size = 1 / glass.scale(foot[1])
            clean = self.image.copy()
            x, y = (int(v) for v in glass.at(*foot))
            side = self.scene.rays.side_of(foot + (0, 0, h * size * 0.5))
            lay(self.image, shaded(art, side, self._tone(foot, w * size, h * size, gain)[0], None, self.scene.rays.shade), x, y)
            self.image[~open_glass] = clean[~open_glass]

    def _glow(self, foot, w, h):
        """세운 몸이 받는 빛. (고른 빛, 볕을 받는 정도). 몸 전체가 한 단계로 밝아지므로 얼굴에 창살 그림자가 지지 않는다."""
        rays = self.scene.rays
        side, front = (np.append(v, 0.0) for v in rays.view.across)
        body = np.array([foot + side * w * a + front * 1.5 + (0, 0, h * b) for b in (0.35, 0.55, 0.75, 0.92) for a in (-0.25, 0, 0.25)])
        face = np.zeros(body.shape)  # 방향이 없는 둥근 몸
        soft = hue(rays.shade) * rays.dim * (0.55 + 0.45 * rays._open(body[4:5], face[4:5])[0])
        if not rays.outdoors:
            soft = soft + hue(rays.tint or rays.shade) * rays._panes(body[4:5], face[4:5])[0] * 2.2 * rays.sky
        elif rays.sun:
            soft = soft + hue(rays.sun) * 0.13 * rays.bounce
        for bulb in rays.bulbs:
            soft = soft + hue(bulb.color) * rays._bulb(body, face, bulb).mean()
        share = float((rays.sunny(body) > 0).mean())
        return soft, 0.0 if share < 0.25 else 0.5 if share < 0.7 else 1.0

    def _cast(self, art, foot, size, source):
        """몸의 윤곽대로 지는 그림자. 빛이 닿던 도트를 빛이 없을 때의 색으로 바꾼다.
        그림은 납작하므로, 가장자리에서 먼 도트일수록 앞뒤로 도톰하게 부풀린 덩어리로 본다. 옆에서 든 볕에도 실처럼 가늘어지지 않는다."""
        toward, far, _ = source
        side, front = (np.array(v) for v in self.scene.rays.view.across)
        h, w = art.shape[:2]
        solid, thick = np.pad(art[..., 3] > 0, 1), np.zeros((h + 2, w + 2))
        while solid.any():
            thick += solid
            solid = solid & np.roll(solid, 1, 0) & np.roll(solid, -1, 0) & np.roll(solid, 1, 1) & np.roll(solid, -1, 1)
        thick = thick[1:-1, 1:-1]
        known = np.isfinite(self.spot[..., 0])
        p = self.spot[known].astype(float)
        d = np.broadcast_to(toward, p.shape) if np.isinf(far) else (foot + toward * far - p) / np.maximum(np.linalg.norm(foot + toward * far - p, axis=1), 1e-6)[:, None]
        limit = np.inf if np.isinf(far) else np.linalg.norm(foot + toward * far - p, axis=1)
        on = np.zeros(len(p), bool)
        pace = 0.7 * size
        reach = min(h * size / max(abs(toward[2]), 0.12), 400) + w * size
        for t in np.arange(1.2, reach, pace):
            q = p + t * d - foot
            col, row = np.floor(w / 2 + q[:, :2] @ side / size).astype(int), np.floor(h - q[:, 2] / size).astype(int)
            hit = ~on & (t < limit) & (col >= 0) & (col < w) & (row >= 0) & (row < h)
            hit[hit] = np.abs(q[hit, :2] @ front) / size < thick[row[hit], col[hit]] * 0.9
            on |= hit
        dark = np.zeros(known.shape, int)
        dark[known] = on
        dark = tidy(dark, np.zeros(known.shape, bool), np.array([[0.0] * 3, [1.0] * 3]), small=8) > 0
        self.image[dark] = self.dusk[dark]

    def _contact(self, foot, half):
        """발이 바닥에 닿은 자리의 짙은 그늘. 바닥의 색에서 한 단계 내려간다."""
        with np.errstate(invalid="ignore"):
            d = self.spot - foot
            on = (np.abs(d[..., 2]) < 1.5) & ((d[..., 0] / half) ** 2 + (d[..., 1] / (half * 0.6)) ** 2 < 1)
        lab = to_oklab(to_linear(self.dusk[on] / 255))
        self.image[on] = np.rint(to_srgb(from_oklab(lab * (0.86, 1, 1))) * 255)

    def _wash(self, body, x, top, share, sway):
        """거꾸로 선 몸을 물에 섞는다. share는 도트마다 비치는 정도이고 물이 아니면 0이다."""
        h, w = body.shape[:2]
        H, W = share.shape
        ys, xs = np.mgrid[max(top, 0):min(top + h, H), max(x - w // 2 - 4, 0):min(x - w // 2 + w + 4, W)]
        if not ys.size:
            return
        col = xs - (x - w // 2) - ripples(self.scene, ys, xs, sway)
        on = (col >= 0) & (col < w)
        row = h - 1 - (ys - top)
        seen = body[row, np.clip(col, 0, w - 1)]
        on &= (seen[..., 3] > 0) & (share[ys, xs] > 0)
        part = share[ys, xs][on][:, None]
        self.image[ys[on], xs[on]] = np.rint(self.image[ys[on], xs[on]] * (1 - part) + seen[on][:, :3] * part)

    def _dip(self):
        """물가의 줄로 비추는 물(set_mirror)에 비친 인물."""
        flat = pools(self.scene, self.camera)[2]
        for art, x, y, light, line in self.dips:
            body = art.copy()
            body[..., :3] = np.rint(np.clip(art[..., :3] * light, 0, 255))
            self._wash(body, x, 2 * line - y, flat, 1.0)

    def _sunk(self, ready):
        """공간의 물(set_water)에 비친 인물. 수면에서 꺾인 눈길이 다리나 벽에 먼저 닿는 도트에는 비치지 않는다."""
        rays, view = self.scene.rays, self.scene.rays.view
        wet, sway, _ = pools(self.scene, self.camera)
        if not wet.any():
            return
        front = np.append(view.across[1], 0.0)
        for art, foot, size, _, gain, _, _ in sorted(ready, key=lambda r: -(r[1] @ front)):
            h, w = art.shape[:2]
            x, y = (int(v) for v in view.at(foot[0], foot[1], -foot[2]))
            tone, _ = self._tone(foot, w * size, h * size, gain)
            body = shaded(art, rays.side_of(foot + (0, 0, h * size * 0.5)), tone, None, rays.shade)
            share = np.zeros(wet.shape)
            box = np.s_[max(y, 0):max(y + h, 0), max(x - w // 2 - 4, 0):max(x + w // 2 + 5, 0)]
            ys, xs = np.nonzero((wet[box] > 0) & np.isfinite(self.spot[box][..., 0]))
            if not len(ys):
                continue
            ys, xs = ys + box[0].start, xs + box[1].start
            p = self.spot[ys, xs].astype(float)
            away = view.ray(xs + 0.5, ys + 0.5)[1]
            e = away / np.linalg.norm(away, axis=1)[:, None] * (1, 1, -1)
            with np.errstate(divide="ignore", invalid="ignore"):
                far = ((foot - p) @ front) / (e @ front)
            clear = (far > 0) & ~rays.blocked(p + (0, 0, 0.5), e, np.maximum(far - 2, 0))
            share[ys, xs] = wet[ys, xs] * clear
            self._wash(body, x, y, share, float(sway[ys, xs].mean()))

    def _people(self):
        """세운 인물을 모두 그린다. 그림자를 먼저, 그다음 먼 쪽부터."""
        rays, view, ready = self.scene.rays, self.scene.rays.view, []
        rays.gather(self.scene.layers)  # 움직이는 그림은 배경을 다른 프로세스에서 그리므로 여기서 다시 모은다
        for art, x, y, z, gain, contact, at in self.people:
            foot, size = np.array([x, y, z]), 1 / view.scale(y)
            source = self.scene.rays.lead(foot)
            if source:
                self._cast(art, foot, size, source)
            ready.append((art, foot, size, source, gain, contact, at))
        for art, foot, size, _, _, contact, _ in ready:
            if contact:
                self._contact(foot, np.clip(art.shape[1] * contact, 3, 9) * size)
        self._sunk(ready)
        glass = panes(self.scene, self.camera)
        reflected = np.isfinite(glass[..., 0])
        self._mirrored(reflected)
        clean = self.image.copy()
        sx, sy = np.meshgrid(np.arange(clean.shape[1]) + 0.5, np.arange(clean.shape[0]) + 0.5)
        start, away = view.ray(sx.ravel(), sy.ravel())
        length = np.linalg.norm(away, axis=1)
        behind = (((np.nan_to_num(np.where(reflected[..., None], glass, self.spot), nan=1e6).reshape(-1, 3) - start) * away).sum(1) / length).reshape(sx.shape)
        front = np.append(view.across[1], 0.0)
        ready.sort(key=lambda r: (r[1] @ front))
        for art, foot, size, source, gain, _, at in ready:
            h, w = art.shape[:2]
            x, y = at or (int(v) for v in view.at(*foot))
            tone, sun = self._tone(foot, w * size, h * size, gain)
            toward = rays.side_of(foot + (0, 0, h * size * 0.5))
            body = shaded(art, toward, tone, source[2] if source and (sun or not rays.sun) else None, rays.shade, back=self._back(art, x, y))
            glows = art[..., 3] == 254
            body[glows, :3] = art[glows, :3]
            lay(self.image, body, x, y)
            if source and (sun or not rays.sun):
                toward, far, color = source
                fire = view.at(*(foot + (0, 0, h * size * 0.5) + toward * min(far, 60)))
                tones = ((1.0, color),) if np.isinf(far) else ((0.45, color), (0.9, "#" + bytes(np.rint(to_srgb(rgb(color) * 0.35) * 255).astype(int).tolist()).hex()))
                line = steady(rim(art, x, y, fire, 1e6 if np.isinf(far) else rays.bulbs[0].reach, tones))
                flesh = (body[..., 3] > 0) & ~(art[..., :3] == _rgb(OUTLINE)).all(-1)
                near = beside(to_oklab(to_linear(body[..., :3] / 255)), flesh)
                for tint in {tuple(c) for c in line[line[..., 3] > 0][:, :3].tolist()}:  # 테두리는 곁의 재질이 볕을 받은 색이다
                    on = (line[..., 3] > 0) & (line[..., :3] == tint).all(-1) & np.isfinite(near[..., 0])
                    line[on, :3] = np.rint(to_srgb(from_oklab(gleam(near[on], "#" + bytes(tint).hex()))) * 255)
                lay(self.image, line, x, y)
            with np.errstate(invalid="ignore"):
                plane = (((foot @ front) - start @ front) / (away @ front) * length).reshape(sx.shape)
                cover = behind < plane - 3
            for base, mask in self.stands:
                if base > y:
                    cover = cover | mask
            box = np.zeros(cover.shape, bool)
            box[max(y - h, 0):max(y, 0), max(x - w // 2, 0):max(x - w // 2 + w, 0)] = True
            self.image[cover & box] = clean[cover & box]

    def _stand(self, masks):
        for mask in masks:
            self.image[mask] = self.behind[mask]

    def _heads(self):
        """얼굴이 놓인 자리를 적고, 맨 앞의 눈송이나 꽃잎이 그 앞을 지나는지 본다. 가지처럼 큰 것은 일부러 가린 것으로 친다."""
        there = [(plain, x, y) for _, _, x, y, *_, plain in self.things]
        there += [(art, *(at or (int(v) for v in self.scene.rays.view.at(x, y, z)))) for art, x, y, z, _, _, at in self.people]
        for k, (art, x, y) in enumerate(there):
            left, top = x - art.shape[1] // 2, y - art.shape[0]
            self.faces[k] = [(left + a, top + b, left + c, top + d) for a, b, c, d in faces(art)]
            for x0, y0, x1, y1 in self.faces[k]:
                a, b = max(x0 - 8, 0), max(y0 - 8, 0)
                for layer in self.front:
                    for p in _parts(layer[b:max(y1 + 8, 0), a:max(x1 + 8, 0), 3] > 0):
                        ys, xs = p[:, 0] + b, p[:, 1] + a
                        if len(p) <= 12 and ((xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)).any():
                            self.veiled.add(k)
        self.glaring = {k for k in self.glaring if self.faces[k] and np.min(self.things[k][4]) >= 1}

    def finish(self):
        if self.people or self.echoes:
            self._people()
            self.behind = self.image.copy() if self.stands else None
        if self.dips:
            self._dip()
        waiting = {}
        for base, mask in sorted(self.stands, key=lambda s: s[0]):
            waiting.setdefault(base, []).append(mask)
        for _, art, x, y, _, shadow, fire, _, _, dusk, _ in self.things:
            if shadow:
                self.shade(x, y, shadow, fire, dusk)
        for order, art, x, y, light, _, fire, reach, tones, _, plain in sorted(self.things, key=lambda t: t[0]):
            for base in [b for b in waiting if b <= order]:  # 이 인물보다 뒤에 선 집과 나무를 먼저 되돌린다
                self._stand(waiting.pop(base))
            lay(self.image, art, x, y, light)
            if fire is not None:
                lay(self.image, rim(plain, x, y, fire, reach, tones), x, y)
        for masks in waiting.values():
            self._stand(masks)
        self._heads()
        for layer in self.front:
            on = layer[..., 3] > 0
            self.image[on] = layer[on][:, :3]
        return self.image


def _notes(seen, scene):
    """여러 순간에 걸쳐 본 것을 문장으로. seen은 순간마다의 (얼굴 자리들, 가려진 사람, 낮처럼 밝은 사람)이다."""
    out, boxes, veiled = [], {}, {k for _, one, _ in seen for k in one}
    for k in sorted({k for heads, _, _ in seen for k in heads if heads[k]}):  # 한 얼굴만 비우면 비킨 송이가 옆 얼굴을 가린다. 모두 적어 준다
        every = np.array([box for heads, _, _ in seen for box in heads.get(k, ())])
        boxes[k] = (*(int(v) for v in every[:, :2].min(0)), *(int(v) for v in every[:, 2:].max(0)))
    still = [b for b in boxes.values() if b[2] - b[0] <= scene.view / 3]
    if any(boxes[k] not in still for k in veiled):
        out.append("걸림: 앞에 내리는 눈이나 꽃잎이 걸어 다니는 얼굴을 가립니다. 앞 레이어에는 적게 두고, 나머지는 인물 뒤의 레이어(depth 0 이상)에 내리세요.")
    if any(boxes[k] in still for k in veiled):
        out.append(f"걸림: 앞에 내리는 눈이나 꽃잎이 얼굴을 가립니다. 그 레이어의 snow, petals, rain에 clear={still}을 주면 그 앞으로는 떨어지지 않습니다.")
    if any(glaring for *_, glaring in seen):
        out.append('볼 곳: 어두운 곳에 세운 인물이 낮처럼 밝습니다. 밤이면 stage.put에 night="#6078c0"처럼 밤의 빛깔을 주고, 가까운 불이 있으면 fire도 함께 주세요.')
    return out


def _covers(scene, layers, k, camera):
    """이 순간 인물을 가릴 수 있는 것. (늘 맨 앞에 오는 레이어의 모습들, 발밑 줄이 있는 레이어의 (줄, 자리)들)"""
    front, stands = [], []
    for layer in scene.layers:
        if layer.name in layers and (layer.depth < 0 or layer.base is not None):
            stack = layers[layer.name]
            seen = stack[k % len(stack)][:, (np.arange(scene.view) + offset(camera, layer.scroll)) % stack.shape[2]]
            if layer.depth < 0:
                front.append(seen)
            else:
                stands.append((layer.base, seen[..., 3] > 0))
    return front, stands


def moment(path, clock, colors=63, camera=0):
    """한 순간. (그림, 배경의 Result)"""
    module = runpy.run_path(str(path))
    result = render(module["build"](clock), module.get("SHADES", colors), camera)
    image = result.image
    if "act" in module:
        stage = Stage(image.copy(), result.scene, clock, camera, *_covers(result.scene, result.layers, 0, camera), result.dusk, result.spot)
        module["act"](stage)
        image = stage.finish()
        result.notes = _notes([(stage.faces, stage.veiled, stage.glaring)], result.scene)
        result.cast = [(art, x, y) for _, _, x, y, *_, art in stage.things] + [(art, *(at or (int(v) for v in result.scene.rays.view.at(*p)))) for art, *p, _, _, at in stage.people]
    return image, result


def play(path, colors=63):
    """한 바퀴. ((N, H, W, 3) 그림, 배경의 Animation)"""
    module = runpy.run_path(str(path))
    loop = module["LOOP"]
    result = animate(path, loop, module.get("SHADES", colors))  # 낮에서 밤으로 가는 그림은 SHADES = 120처럼 색을 늘린다
    frames = np.array(result.palette, np.uint8)[result.index][..., :3].copy()
    if "act" in module:
        seen = []
        for n, camera in enumerate(journey(result.scene, loop)):
            stage = Stage(frames[n], module["build"](loop.at(n % loop.frames)) if module.get("LAMPS_MOVE") or result.scene.rays else result.scene, loop.at(n % loop.frames), int(camera),
                          *_covers(result.scene, result.layers, n % loop.frames, int(camera)),
                          *((np.array(result.palette, np.uint8)[result.dusk[n]][..., :3], result.spot[n]) if result.dusk is not None else (None, None)))
            module["act"](stage)
            stage.finish()
            seen.append((stage.faces, stage.veiled, stage.glaring))
        result.notes = _notes(seen, result.scene)
    return frames, result
