"""사진을 읽고 잰다. 사진을 줄여서 도트로 만들지 않는다. 무엇을 남기고 키울지 고를 거리를 내놓을 뿐이다.

사진은 아무것도 버리지 않은 그림이다. 큰 면, 튀는 곳, 비율을 재서 Brief의 keep, push, size를 정하게 돕는다.
"""
import shutil
import subprocess
from pathlib import Path

import numpy as np

from . import png
from .color import to_linear, to_oklab, to_srgb
from .palette import build, snap, tidy

SIDE = 512  # 재기 전에 긴 변을 이만큼으로 줄인다


def load(path, box=None):
    """그림 파일을 (H, W, 4) uint8로. PNG는 바로 읽고 나머지(JPEG, HEIC, WebP)는 ffmpeg로 읽는다.
    box는 (왼쪽, 위, 오른쪽, 아래)를 0~1로 적은 것이다. 대상만 잘라 볼 때 쓴다."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"{path}: 파일이 없습니다.")
    if path.read_bytes()[:8] == png.SIGNATURE:
        image = png.read(path)
    else:
        tool = shutil.which("ffmpeg")
        if not tool:
            raise RuntimeError(f"{path.name}: PNG가 아닌 그림을 읽으려면 ffmpeg가 필요합니다. PNG로 저장해서 주세요.")
        done = subprocess.run([tool, "-v", "error", "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-pix_fmt", "rgba", "-"], capture_output=True)
        if not done.stdout:
            raise ValueError(f"{path.name}: 읽지 못했습니다. {done.stderr.decode(errors='replace').strip()[:200]}")
        image = png.decode(done.stdout, path)
    if box:
        h, w = image.shape[:2]
        x0, y0, x1, y1 = (int(round(v * n)) for v, n in zip(box, (w, h, w, h)))
        if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
            raise ValueError(f"box {box}가 그림 밖입니다. 왼쪽,위,오른쪽,아래를 0~1로 적으세요.")
        image = image[y0:y1, x0:x1]
    return image


def resize(a, w, h):
    """칸마다 평균 낸 (h, w, ...) 배열. 키울 때는 가까운 도트를 되풀이한다."""
    for axis, size in ((0, h), (1, w)):
        n = a.shape[axis]
        if size > n:
            a = np.take(a, np.arange(size) * n // size, axis)
            continue
        edge = np.linspace(0, n, size + 1)  # 칸의 경계에 걸친 도트는 나눠 갖는다
        total = np.concatenate([np.zeros_like(np.take(a, [0], axis), float), np.cumsum(a, axis, dtype=float)], axis)
        low = np.minimum(edge.astype(int), n - 1)
        part = (edge - low).reshape([-1 if k == axis else 1 for k in range(a.ndim)])
        at = np.take(total, low, axis) * (1 - part) + np.take(total, low + 1, axis) * part
        a = np.diff(at, axis=axis) / (n / size)
    return a


def fit(w, h, side):
    """긴 변이 side가 되는 (폭, 높이)."""
    return max(round(w * side / max(w, h)), 1), max(round(h * side / max(w, h)), 1)


def flat(image, paper=255):
    """투명한 곳을 종이색으로 채운 (H, W, 3) 선형 RGB."""
    alpha = image[..., 3:] / 255
    return to_linear(image[..., :3] / 255) * alpha + to_linear(np.array(paper / 255)) * (1 - alpha)


def label(mask):
    """상하좌우로 이어진 덩어리의 번호 (0은 빈 곳)와 덩어리 수."""
    h, w = mask.shape
    parent, runs, before = [0], np.zeros((h, w), int), None

    def root(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    for y in range(h):
        edge = np.flatnonzero(np.diff(np.concatenate([[False], mask[y], [False]]).astype(np.int8)))
        for a, b in zip(edge[::2], edge[1::2]):
            parent.append(len(parent))
            runs[y, a:b] = me = len(parent) - 1
            if y:
                for other in np.unique(runs[y - 1, a:b]):
                    if other:
                        parent[root(other)] = root(me)
    names, out = np.unique([root(k) for k in range(len(parent))], return_inverse=True)
    return out[runs], len(names) - 1


def subject(lab, step=0.035, hue=0.07):
    """배경이 아닌 것으로 보이는 자리. 위쪽 두 모서리에서 밝기만 조금씩 바뀌는 곳을 따라가며 배경을 지운다. 틀릴 수 있으니 눈으로 본다."""
    h, w = lab.shape[:2]
    near = [np.linalg.norm(np.diff(lab, axis=axis), axis=-1) < step for axis in (0, 1)]
    away = np.zeros((h, w), bool)
    k = max(min(h, w) // 40, 1)
    away[:k, :k] = away[:k, -k:] = True
    like = np.min([np.linalg.norm(lab[..., 1:] - lab[:k, side, 1:].mean((0, 1)), axis=-1) for side in (slice(0, k), slice(-k, None))], axis=0) < hue
    while True:
        more = away.copy()
        more[1:] |= away[:-1] & near[0]
        more[:-1] |= away[1:] & near[0]
        more[:, 1:] |= away[:, :-1] & near[1]
        more[:, :-1] |= away[:, 1:] & near[1]
        more &= like | away
        if (more == away).all():
            break
        away = more
    names, count = label(~away)
    if not count:
        return ~away
    sizes = np.bincount(names.ravel())
    sizes[0] = 0
    solid = np.isin(names, np.flatnonzero(sizes > sizes.max() * 0.1))
    holes, count = label(~solid)  # 대상 안에 갇힌 구멍은 대상이다
    edge = np.unique(np.concatenate([holes[0], holes[-1], holes[:, 0], holes[:, -1]]))
    return solid | ((holes > 0) & ~np.isin(holes, edge))


def place(cx, cy):
    down = "위" if cy < 0.36 else "아래" if cy > 0.64 else "가운데"
    side = "왼쪽" if cx < 0.36 else "오른쪽" if cx > 0.64 else ""
    return f"{down} {side}".strip()


def study(image, dots=40, colors=8):
    """사진을 재서 (면 그림, 대상 마스크, 보고서 문장들)을 준다."""
    h, w = image.shape[:2]
    small = np.clip(resize(flat(image), *fit(w, h, min(SIDE, max(w, h)) // 4)), 0, 1)
    lab = to_oklab(small)
    who = subject(lab) if image[..., 3].min() > 200 else resize(image[..., 3] / 255, small.shape[1], small.shape[0]) > 0.5
    table = build(small.reshape(-1, 3), colors)
    index = tidy(snap(small, table), np.zeros(who.shape, bool), table, small=max(who.size // 400, 4))
    planes = np.rint(to_srgb(table[index]) * 255).astype(np.uint8)

    ys, xs = np.nonzero(who)
    x0, x1, y0, y1 = (xs.min(), xs.max() + 1, ys.min(), ys.max() + 1) if len(xs) else (0, who.shape[1], 0, who.shape[0])
    bw, bh, area = x1 - x0, y1 - y0, max(who.sum(), 1)
    dw, dh = fit(bw, bh, dots)
    lines = [f"사진 {w}x{h}. 대상으로 보이는 곳은 화면의 {who.mean():.0%}, 폭:높이 = {bw / bh:.2f}:1 → 긴 변 {dots}도트면 {dw}x{dh}"]
    cut = [side for side, on in (("왼쪽", x0 == 0), ("위", y0 == 0), ("오른쪽", x1 == who.shape[1]), ("아래", y1 == who.shape[0])) if on]
    if cut:
        lines.append(f"  사진에서 잘린 쪽: {', '.join(cut)}. 끝을 어떻게 맺을지 정하세요.")

    parts, table_lab = [], to_oklab(table)
    for tone in range(len(table)):
        names, count = label((index == tone) & who)
        for k in range(1, count + 1):
            part = names == k
            size = part.sum()
            if size < area * 0.004:
                continue
            py, px = np.nonzero(part)
            ring = np.zeros_like(part)
            ring[1:] |= part[:-1]; ring[:-1] |= part[1:]; ring[:, 1:] |= part[:, :-1]; ring[:, :-1] |= part[:, 1:]
            ring &= ~part
            contrast = np.linalg.norm(table_lab[index[ring]] - table_lab[tone], axis=1).mean() if ring.any() else 0
            color = "#%02x%02x%02x" % tuple(np.rint(to_srgb(table[tone]) * 255).astype(int))
            vivid = np.hypot(*table_lab[tone][1:])
            parts.append(dict(score=contrast * (1 + 4 * vivid) / (0.05 + size / area) ** 0.5, share=size / area, color=color, count=1,
                              x=(px.mean() - x0) / bw, y=(py.mean() - y0) / bh, w=(np.ptp(px) + 1) * dw / bw, h=(np.ptp(py) + 1) * dh / bh))
    pairs = []  # 눈, 귀, 날개처럼 색과 높이와 넓이가 비슷한 둘은 하나로 센다
    for part in sorted(parts, key=lambda p: -p["score"]):
        twin = next((p for p in pairs if p["count"] == 1 and p["color"] == part["color"] and abs(p["y"] - part["y"]) < 0.08 and 0.5 < p["share"] / part["share"] < 2), None)
        if twin and part["share"] < 0.1:
            twin.update(count=2, share=twin["share"] + part["share"], x=(twin["x"] + part["x"]) / 2)
        else:
            pairs.append(part)

    def row(p):
        both = " 한 쌍, 하나가" if p["count"] == 2 else ","
        return f"  {p['color']}  대상의 {p['share']:5.1%}  {place(p['x'], p['y'])}{both} {dots}도트에서 {max(round(p['w']), 1)}x{max(round(p['h']), 1)}"
    lines.append("큰 면 (넓은 순서)")
    lines += [row(p) for p in sorted(pairs, key=lambda p: -p["share"])[:6]]
    lines.append("작지만 튀는 곳 (keep의 후보. 셋까지만 고르고 나머지는 버린다)")
    lines += [row(p) for p in pairs if p["share"] < 0.2][:6]
    return planes, who, lines


def board(panels, high=360, gap=12, back=(143, 180, 168)):
    """그림들을 같은 높이로 나란히. 도트가 보이도록 뭉개지 않고 키운다."""
    out = [np.full((high + 2 * gap, gap, 3), back, np.uint8)]
    for a in panels:
        a = a if a.ndim == 3 else np.where(a[..., None], (42, 28, 48), (240, 236, 228))
        a = np.rint(np.clip(resize(a[..., :3].astype(float), max(round(a.shape[1] * high / a.shape[0]), 1), high), 0, 255)).astype(np.uint8)
        out += [np.pad(a, ((gap, gap), (0, 0), (0, 0))), np.full((high + 2 * gap, gap, 3), back, np.uint8)]
        out[-2][:gap] = out[-2][-gap:] = back
    return np.concatenate(out, 1)
