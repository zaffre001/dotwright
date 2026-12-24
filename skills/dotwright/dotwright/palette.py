"""팔레트 뽑기와 색 맞춤."""
import numpy as np

from .color import from_oklab, to_linear, to_oklab, to_srgb

_CHUNK = 1 << 15


def _nearest(lab, palette):
    out = np.empty(len(lab), int)
    norm = (palette ** 2).sum(axis=1)
    for i in range(0, len(lab), _CHUNK):
        out[i:i + _CHUNK] = np.argmin(norm - 2 * lab[i:i + _CHUNK] @ palette.T, axis=1)
    return out


def build(pixels, count, rounds=16):
    """선형 RGB (N, 3)에서 count색 이하의 팔레트를 뽑는다. 반환값은 8비트 sRGB로 떨어지는 선형 RGB다."""
    quantized = np.rint(to_srgb(pixels) * 63).astype(np.int64)
    keys, freq = np.unique(quantized @ np.array([1 << 12, 1 << 6, 1]), return_counts=True)
    lab = to_oklab(to_linear(np.stack([keys >> 12, keys >> 6 & 63, keys & 63], axis=1) / 63))
    weight = freq ** 0.5  # 넓은 면이 색을 독차지하지 않게 한다. 작은 등불의 색도 남아야 한다.
    if len(lab) > count:
        # 서로 가장 먼 색부터 골라 시작하므로 난수가 필요 없다.
        centers = [lab[np.argmax(weight)]]
        dist = ((lab - centers[0]) ** 2).sum(axis=1)
        for _ in range(count - 1):
            centers.append(lab[np.argmax(dist * weight)])
            dist = np.minimum(dist, ((lab - centers[-1]) ** 2).sum(axis=1))
        centers = np.array(centers)
        for _ in range(rounds):
            owner = _nearest(lab, centers)
            total = np.bincount(owner, weight, count)
            for k in range(3):
                centers[:, k] = np.where(total > 0, np.bincount(owner, weight * lab[:, k], count) / np.maximum(total, 1e-9), centers[:, k])
        lab = centers
    return to_linear(np.unique(np.rint(to_srgb(from_oklab(lab)) * 255), axis=0) / 255)


def snap(image, palette):
    """(H, W, 3) 선형 RGB를 팔레트 번호 (H, W)로. 디더를 넣지 않으므로 하늘도 띠 모양의 면이 된다."""
    return _nearest(to_oklab(image).reshape(-1, 3), to_oklab(palette)).reshape(image.shape[:2])


def _around(a, outside, wrap):
    """도트마다 상하좌우 이웃의 값 (4, H, W). 그림 밖은 outside다. wrap이면 양 끝을 이웃으로 본다."""
    out = np.stack([np.roll(a, step, axis) for axis in (0, 1) for step in (1, -1)])
    out[0, 0], out[1, -1] = outside, outside
    if not wrap:
        out[2, :, 0], out[3, :, -1] = outside, outside
    return out


def tidy(index, keep, table, small=4, wrap=False):
    """상하좌우로 이어진 도트가 small개보다 적은 조각을 옆의 색에 합친다. 외톨이, 모서리에 끼인 도트, 작은 구멍이 모두 여기에 든다.

    index의 -1은 빈 곳이다. 작은 구멍은 메우고 허공에 뜬 부스러기는 지운다. 많이 닿은 색과 비슷한 색을 먼저 고른다.
    닿은 수만 따지면 물체 옆의 하늘 도트가 물체의 색이 되어 윤곽에 혹이 난다. table은 번호마다의 색(선형 RGB)이다.
    keep인 도트가 든 조각은 그대로 둔다.
    """
    lab, total = to_oklab(table), index.size
    while True:
        around = _around(index, -2, wrap)
        same = around == index
        name = np.arange(total).reshape(index.shape)
        for _ in range(small):  # 이만큼 퍼뜨리면 작은 조각은 이름이 하나로 모인다
            name = np.minimum(name, np.where(same, _around(name, 0, wrap), total).min(axis=0))
        count, large = np.bincount(name.ravel(), minlength=total), np.zeros(total, bool)
        large[name[(same & (_around(name, 0, wrap) != name)).any(axis=0)]] = True  # 아직 모이지 않았으면 큰 조각이다
        large[name[keep]] = True
        large |= count >= small
        weight = np.where(large, total * small, count * total + np.arange(total))[name]
        side, ys, xs = np.nonzero(~large[name] & ~same & (around != -2))
        if not len(ys):
            return index
        (piece, old, new), pair, votes = np.unique(np.stack([name[ys, xs], index[ys, xs], around[side, ys, xs]]), axis=1, return_inverse=True, return_counts=True)
        beside = np.zeros(len(piece), weight.dtype)
        np.maximum.at(beside, pair.ravel(), _around(weight, 0, wrap)[side, ys, xs])
        far = np.where((old < 0) | (new < 0), 0.15, np.linalg.norm(lab[old] - lab[new], axis=-1))
        order = np.lexsort((votes - 40 * far, piece))
        best = order[np.append(piece[order][1:] != piece[order][:-1], True)]
        # 고른 것이 저보다 작은 조각이면 그쪽이 먼저 합쳐지기를 기다린다. 가는 가지가 배경에 먹히지 않고, 둘이 색을 맞바꾸지도 않는다.
        best = best[beside[best] > count[piece[best]] * total + piece[best]]
        become = np.full(total, -2)
        become[piece[best]] = new[best]
        index = np.where(become[name] != -2, become[name], index)
