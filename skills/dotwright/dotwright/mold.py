"""찍은 그림에 덩어리를 준다. 재질마다 한두 색으로 찍은 인물과 물건이 장면에 서면, 빛을 보는 쪽과 등진 쪽이 다른 면이 된다.

그림은 재질의 색만 말한다. 어느 쪽이 밝은지는 장면의 빛이 정하므로, 같은 인물이 창의 왼쪽에 서면 오른쪽이, 오른쪽에 서면 왼쪽이 그늘진다.
면은 셋이나 넷이고 번지지 않는다. 눈, 볼, 입처럼 작은 것의 둘레는 건드리지 않는다.
"""
import numpy as np

from .color import from_oklab, rgb, to_linear, to_oklab, to_srgb
from .light import blur
from .palette import tidy
from .stamp import OUTLINE

KIN = 0.13  # 이보다 가까운 색은 한 재질의 밝고 어두운 색으로 본다
LEAST = 26  # 이보다 작은 조각은 나누지 않는다
DEEP, SHADE, PLAIN, LIT = -2, -1, 0, 1


def _near(mask):
    """여덟 방향으로 한 도트 넓힌다."""
    m = np.pad(mask, 1)
    return np.any([np.roll(m, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)[1:-1, 1:-1]


def _pieces(mask):
    """이어진 조각들. 큰 것부터."""
    left, out = {(int(j), int(i)) for j, i in zip(*np.nonzero(mask))}, []
    while left:
        run = [left.pop()]
        for j, i in run:
            near = {(j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)} & left
            left -= near
            run += near
        out.append(run)
    return sorted(out, key=len, reverse=True)


def _slope(mask, toward):
    """덩어리를 도톰하게 부풀렸을 때 빛 쪽으로 기운 정도. 빛을 보는 가장자리가 1, 등진 가장자리가 -1에 가깝다."""
    solid, thick = np.pad(mask, 1), 0
    while solid.any():
        thick += 1
        solid = solid & np.roll(solid, 1, 0) & np.roll(solid, -1, 0) & np.roll(solid, 1, 1) & np.roll(solid, -1, 1)
    wide = int(np.clip(thick, 2, 14))
    puff = blur(np.pad(mask.astype(float), wide * 2), wide)
    down, right = np.gradient(puff)
    slope = -(right * toward[0] + down * toward[1])[wide * 2:-wide * 2, wide * 2:-wide * 2]
    return slope / max(np.abs(slope[mask]).max(), 1e-6)


def _eyes(ink, solid):
    """점눈. 테두리와 같은 색이지만 바깥에 닿지 않는다."""
    eyes, out = np.zeros(ink.shape, bool), _near(~np.pad(solid, 1))[1:-1, 1:-1]
    for run in _pieces(ink):
        at = tuple(np.array(run).T)
        if len(run) < 12 and not out[at].any():
            eyes[at] = True
    return eyes


def planes(art, toward, calm=None):
    """도트마다의 면 (H, W). LIT, PLAIN, SHADE, DEEP. toward는 그림에서 빛이 있는 쪽 (오른쪽, 아래)이다. calm(H, W)을 주면 눈이 있는 조각과 그 안에 든 수염, 눈썹은 나누지 않는다."""
    solid = art[..., 3] > 0
    toward = np.asarray(toward, float) / max(np.hypot(*toward), 1e-6)
    ink = solid & (art[..., :3] == tuple(bytes.fromhex(OUTLINE[1:]))).all(-1)
    out, body = np.zeros(solid.shape, int), _slope(solid, toward)
    names, index = np.unique(art[..., :3][solid], axis=0, return_inverse=True)
    lab = to_oklab(to_linear(names / 255))
    which = np.full(solid.shape, -1)
    which[solid] = index.ravel()
    order, kin, close = np.argsort(-np.bincount(index.ravel())), {}, KIN if calm is None else 0.11  # 얼굴을 통째로 비울 때는 흰머리가 살색과 한 덩어리로 묶이지 않게 좁힌다
    for k in order:  # 많이 쓴 색부터 우두머리가 된다
        kin[k] = next((head for head in dict.fromkeys(kin.values()) if np.linalg.norm(lab[head] - lab[k]) < close), k)
    head = np.vectorize(lambda k: kin.get(k, -1), otypes=[int])(which)
    small = np.zeros(solid.shape, bool)
    for k in set(kin.values()):
        for run in _pieces((head == k) & ~ink):
            if len(run) < LEAST:
                small[tuple(np.array(run).T)] = True
    eyes = _eyes(ink, solid) & (True if calm is None else calm)  # 얼굴 밖의 검은 점은 단추나 손 사이의 틈이다
    small = (small & ~_near(~np.pad(solid, 1))[1:-1, 1:-1]) | eyes
    for k in set(kin.values()):
        for run in _pieces((head == k) & ~ink):
            if len(run) < LEAST:
                continue
            part = np.zeros(solid.shape, bool)
            part[tuple(np.array(run).T)] = True
            if calm is not None and ((_near(part) & eyes).any() or calm[part].mean() > 0.6):
                continue
            face = _near(_near(part)) & eyes  # 눈이 있어야 얼굴이다. 옷에 붙은 단추나 부스러기는 명암을 끊지 않는다
            tilt = 0.7 * _slope(part, toward) + 0.5 * body
            level = np.where(tilt < -0.42, SHADE, np.where(tilt > 0.5, LIT, PLAIN))
            if len(run) > 260:
                level = np.where(tilt < -0.86, DEEP, level)
            if face.any():  # 얼굴에는 눈과 볼에 닿지 않는 바깥 면만 남긴다
                level = np.where(_near(_near(small)), PLAIN, np.maximum(level, SHADE))
            level = tidy(np.where(part, level + 2, -1), np.zeros(part.shape, bool), np.repeat(np.linspace(0, 1, 4)[:, None], 3, 1), small=max(7, len(run) // 22)) - 2
            out[part] = level[part]
    return out


def _way(color):
    """색의 빛깔이 가리키는 방향. 회색이면 0에 가깝다."""
    ab = to_oklab(rgb(color))[1:]
    return ab / max(np.hypot(*ab), 0.03)


def shaded(art, toward, tone=1.0, sun=None, shade="#8088d0", strength=1.0, back=None, far=0.0, eyes=True, calm=None):
    """장면의 빛 아래에서 본 그림 (H, W, 4). tone은 몸에 곱하는 빛, sun은 볕의 색(없으면 볕을 받지 않는다), shade는 그늘의 색, back은 뒤에 놓인 배경의 밝기, far는 멀리 놓인 정도, eyes는 얼굴이 있는 그림인가. calm은 planes와 같다."""
    out, solid = art.copy(), art[..., 3] > 0
    if not solid.any():
        return out
    lab = to_oklab(np.clip(to_linear(art[..., :3] / 255) * tone, 0, 4))
    light = lab[..., 0]
    if calm is None:
        lab[..., 0] = np.where(light > 0.82, 0.82 + (light - 0.82) * 0.56, light)  # 흰 천에도 볕 든 면이 따로 보일 자리를 남긴다
    white = np.clip((light - 0.8) / 0.1, 0, 1) * np.clip(1.6 - np.hypot(lab[..., 1], lab[..., 2]) / 0.05, 0, 1)
    lab[..., 1] *= 1 - 0.65 * white  # 흰 천은 주황 불 앞에서도 살색이 아니라 크림색이 된다
    deep = np.clip(lab[..., 0] / 0.62, 0.3, 1)[..., None]  # 어두운 색에서 빛깔을 같은 만큼 옮기면 빨강이 자주로 튄다
    level = planes(art, toward, calm)
    cool, warm = _way(shade), _way(sun or "#fff0d8")
    for name, dark, hue in ((SHADE, 0.115, 0.022), (DEEP, 0.2, 0.034)):
        on = level == name
        lab[on, 0] *= 1 - dark * strength
        lab[on, 1:] += (cool * hue * strength * deep)[on]
    on = level == LIT
    lab[on, 0] += (0.99 - lab[on, 0]) * (0.24 if sun else 0.13) * strength
    lab[on, 1:] += warm * (0.024 if sun else 0.008) * strength
    lab = inked(lab, art, toward, shade, back, far, eyes)
    out[solid, :3] = np.rint(to_srgb(from_oklab(lab[solid])) * 255)
    return out


def beside(lab, flesh):
    """도트마다 곁에 있는 재질의 색. 곁에 없으면 NaN."""
    total, count = np.zeros(lab.shape), np.zeros(flesh.shape)
    fill, on = np.pad(np.where(flesh[..., None], lab, 0), ((1, 1), (1, 1), (0, 0))), np.pad(flesh, 1)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            total += np.roll(fill, (a, b), (0, 1))[1:-1, 1:-1]
            count += np.roll(on, (a, b), (0, 1))[1:-1, 1:-1]
    with np.errstate(invalid="ignore", divide="ignore"):
        return total / count[..., None]


def _dark(L, a, b, value, cool):
    """재질의 짙은 색. 색마다 어두워지는 길이 다르다. 노랑과 살색은 갈색으로, 흰색과 회색은 그늘의 빛깔로 간다."""
    rich, turn = np.hypot(a, b), np.arctan2(b, a)
    warm = np.clip(1 - abs(turn - 1.25) / 0.75, 0, 1)  # 노랑과 살색(70도쯤). 그대로 어둡게 하면 올리브색이 된다
    turn -= 0.5 * warm
    rich *= (value / max(L, 0.05)) ** (0.75 if turn < 0.9 else 0.45)  # 빨강과 갈색은 채도를 함께 내린다. 두면 핏빛이 된다
    plain = np.clip(1 - rich / 0.035, 0, 1)
    return value, rich * np.cos(turn) + cool[0] * 0.03 * plain, rich * np.sin(turn) + cool[1] * 0.03 * plain


def _kin(tone, size):
    """색마다 테두리를 정할 우두머리 색. 주름과 볼처럼 적게 쓴 가까운 색은 큰 재질의 테두리를 따른다."""
    order, head = np.argsort(-size), np.arange(len(size))
    for at, k in enumerate(order):
        far = np.linalg.norm(tone[order[:at], 1:] - tone[k, 1:], axis=1)
        near = order[:at][(far < 0.035) & (np.abs(tone[order[:at], 0] - tone[k, 0]) < 0.25) | (size[k] < 8)]
        if len(near):
            head[k] = head[min(near, key=lambda h: np.linalg.norm(tone[h] - tone[k]))]
    return head


def _rim(ink, solid, eyes=True):
    """바깥 테두리의 도트. 테두리에 붙어 찍힌 눈(두 도트 이상)은 빼고, 턱 밑처럼 꺾인 구석에 낀 한 도트는 넣는다.
    eyes가 거짓이면 얼굴이 없는 물건이다. 테두리에 이어졌거나 세 도트가 안 되게 갇힌 틈도 모두 테두리로 본다."""
    ring = ink & _near(~np.pad(solid, 1))[1:-1, 1:-1]
    wide = np.pad(ring, 1).astype(int)
    held = wide[:-2, 1:-1] + wide[2:, 1:-1] + wide[1:-1, :-2] + wide[1:-1, 2:]
    for run in _pieces(ink & ~ring):
        touch = any(held[q] for q in run)
        if len(run) == 1 and touch or not eyes and (touch or len(run) < 4):
            ring[tuple(np.array(run).T)] = True
    return ring


def inked(lab, art, toward, shade, back=None, far=0.0, eyes=True):
    """바깥 테두리를 곁에 있는 재질의 짙은 색으로 바꾼 Oklab (H, W, 3). 빛 쪽은 옅고 등진 쪽은 짙다.
    back은 그림 뒤의 배경 밝기다. 테두리와 밝기가 겹치는 곳은 한 단계 더 짙게 해서 윤곽이 묻히지 않는다. 눈은 그대로다.
    far는 멀리 놓인 정도(0~1)다. 뒤쪽 물건의 테두리는 옅어져 주인공보다 세지 않다.
    eyes가 거짓이면 얼굴이 없는 물건으로 보고 잎 사이의 틈까지 물들인다."""
    solid = art[..., 3] > 0
    ink = solid & (art[..., :3] == tuple(bytes.fromhex(OUTLINE[1:]))).all(-1)
    flesh, out = solid & ~ink, lab.copy()
    edge = _rim(ink, solid, eyes)
    if not flesh.any() or not edge.any():
        return out
    names, index = np.unique(art[..., :3][flesh], axis=0, return_inverse=True)
    index = index.ravel()
    size = np.bincount(index)
    tone = np.stack([np.bincount(index, lab[flesh][:, k]) / size for k in range(3)], 1)
    which = np.full(np.array(solid.shape) + 4, -1)
    which[2:-2, 2:-2][flesh] = _kin(tone, size)[index]
    slope, cool = _slope(solid, np.asarray(toward, float) / max(np.hypot(*toward), 1e-6)), _way(shade)
    weight = np.where(np.maximum(*np.abs(np.mgrid[-2:3, -2:3])) == 1, 3, 1)
    for y, x in zip(*np.nonzero(edge)):
        around = which[y:y + 5, x:x + 5]
        near = around >= 0
        if near.any():
            L, a, b = tone[np.bincount(around[near], weight[near]).argmax()]
            dark = 0.74 if slope[y, x] > 0.3 else 0.52 if slope[y, x] < -0.3 else 0.63
            if back is not None and abs(L * dark - back[y, x]) < 0.1:
                dark -= 0.13
            dark += 0.16 * far
            out[y, x] = _dark(L, a, b, np.clip(L * dark, 0.24 + 0.1 * far, 0.7), cool)
    return out


def lined(art, toward, shade="#8088d0", eyes=False):
    """테두리만 물들인 그림. 빛을 스스로 정한 물건(불 앞의 빵)에 쓴다."""
    out, solid = art.copy(), art[..., 3] > 0
    out[solid, :3] = np.rint(to_srgb(from_oklab(inked(to_oklab(to_linear(art[..., :3] / 255)), art, toward, shade, eyes=eyes)[solid])) * 255)
    return out


def gleam(color, sun):
    """빛을 마주 보는 테두리의 색. 볕의 색 하나로 두르지 않고, 곁에 있는 재질이 볕을 받은 색이다. color는 Oklab (N, 3)."""
    out, glow = color.copy(), to_oklab(rgb(sun))
    out[:, 0] = np.minimum(color[:, 0] * 0.55 + glow[0] * 0.45 + 0.05, 0.97)
    out[:, 1:] = color[:, 1:] * 0.45 + glow[1:] * 0.55
    return out
