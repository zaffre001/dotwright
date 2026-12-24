"""하늘. 빛을 받지 않고 칠한 색 그대로 나간다."""
from dataclasses import dataclass

import numpy as np

from .color import from_oklab, rgb, to_oklab
from .noise import fbm, hash2, smoothstep


@dataclass(frozen=True)
class Sky:
    """stops: (화면 높이 비율, 색) 목록. sun: (x, y, 반지름, 색). halo: (색, 세기). rings: 빛무리를 나눌 겹 수, 0이면 나누지 않는다. reach: 빛무리의 반지름이 해의 몇 배인지. clouds: (y, 두께, 어두운 색, 밝은 색, 양) 목록."""
    stops: tuple
    sun: tuple = None
    halo: tuple = ("#ff9a50", 0.35)
    rings: int = 0
    reach: float = 7
    clouds: tuple = ()
    stars: float = 0.0
    seed: int = 0

    def render(self, width, height, clock):
        """(색, 발광, 별 마스크)"""
        ys, xs = np.mgrid[0:height, 0:width].astype(float)
        at = [s[0] * height for s in self.stops]
        colors = np.array([to_oklab(rgb(s[1])) for s in self.stops])
        image = from_oklab(np.stack([np.interp(ys, at, colors[:, k]) for k in range(3)], axis=-1))
        glow = np.zeros((height, width))
        stars = np.zeros((height, width), bool)
        if self.stars:
            fade = 1 - smoothstep(0.05, 0.5, ys / height)
            stars = hash2(xs, ys, self.seed) < self.stars * fade
            bright = 0.35 + 0.65 * hash2(xs, ys, self.seed + 1)
            # 세 개 중 하나만, 저마다 다른 시점에 깜빡인다.
            blink = (hash2(xs, ys, self.seed + 2) < 0.33) & (clock.wave(1, hash2(xs, ys, self.seed + 3)) > 0.5)
            image[stars] = image[stars] * 0.4 + 0.6 * np.where(blink, bright * 0.35, bright)[stars][:, None]
        if self.sun:
            sx, sy, r, color = self.sun
            d = np.hypot(xs + 0.5 - sx, ys + 0.5 - sy)
            near = np.clip(1 - d / (r * self.reach), 0, 1)
            if self.rings:
                near = np.ceil(near * self.rings) / self.rings
            image = image + rgb(self.halo[0]) * (self.halo[1] * near ** 2)[..., None]
            image[d <= r] = rgb(color)
            glow[d <= r] = 0.8
            stars &= d > r * 3
        for k, (cy, thick, dark, light, amount) in enumerate(self.clouds):
            seed = self.seed + 20 * k + 7
            # 가로로 긴 덩어리를 만들고, 아래를 평평하게 자른다.
            t = (cy + thick * 0.3 - ys) / thick
            body = fbm(xs / (thick * 3.2), ys / (thick * 0.9), seed, 4) - (1 - amount) - 0.45 * np.abs(t - 0.3) - 1.2 * np.clip(-t, 0, 1)
            cloud = body > 0
            lit = fbm(xs / (thick * 3.2), (ys + 3) / (thick * 0.9), seed, 4) - (1 - amount) - 0.45 * np.abs(t - 0.3) < body - 0.02
            edge = smoothstep(0, 0.16, body)
            shade = np.clip(0.75 - edge * 0.75 + 0.35 * lit, 0, 1)[..., None]
            image = np.where(cloud[..., None], from_oklab(to_oklab(rgb(dark)) * (1 - shade) + to_oklab(rgb(light)) * shade), image)
            glow[cloud] = 0
            stars &= ~cloud
        return image, glow, stars
