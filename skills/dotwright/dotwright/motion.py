"""움직이는 그림을 눈 대신 재고, 영상에서 움직임을 읽는다.

에이전트는 멈춘 그림만 볼 수 있다. 그래서 반복 그림을 만들면 여러 순간을 한 장에 늘어놓고, 끝과 처음이 이어지는지, 도트가 끓는지, 한꺼번에 번쩍이는지를 센다.
"""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

from . import png, reference
from .color import to_linear, to_oklab
from .reference import label

LONG = 96  # 영상에서 읽는 장면 수


def _changed(frames):
    """장마다 다음 장과 다른 도트. 마지막은 처음과 견준다."""
    return (frames != np.roll(frames, -1, 0)).any(-1)


def watch(frames, fps):
    """반복 그림에서 의심스러운 곳을 문장으로. frames는 (N, H, W, 3)."""
    n, h, w = frames.shape[:3]
    if n < 3:
        return []
    moved, found = _changed(frames), []
    share = moved.mean((1, 2))
    usual, top = np.median(share[:-1]), share[:-1].max()
    leap = np.array([(np.abs(frames[k].astype(np.int16) - frames[(k + 1) % n]).sum(-1) > 60).mean() for k in range(n)])  # 조금씩 바뀌는 빛은 번쩍임이 아니다
    if share[-1] > max(top * 1.8, 0.01) or leap[-1] > max(leap[:-1].max() * 1.8, 0.02):
        found.append(f"끝과 처음이 이어지지 않습니다. 마지막에서 처음으로 넘어갈 때 {share[-1]:.1%}가 바뀝니다(다른 때는 많아야 {top:.1%}). 움직임의 횟수가 정수인지 보세요.")
    burst = int(leap[:-1].argmax())
    if leap[burst] > 0.3 and leap[burst] > np.median(leap) * 4:
        found.append(f"{burst / fps:.1f}초에 화면의 {leap[burst]:.0%}가 한꺼번에 바뀝니다. 빛이 바뀌는 것이면 더 여러 장에 나누세요.")
    often = moved.mean(0)
    names, count = label(often > 0.6)
    small = np.bincount(names.ravel(), minlength=count + 1)
    boil = int(small[1:][small[1:] < 4].sum())
    if boil > max(h * w * 0.002, 12):
        found.append(f"거의 매 장 바뀌는 낱도트가 {boil}개 흩어져 있습니다. 끓어 보입니다. 한 모양을 두세 장씩 붙들거나 조각을 키우세요.")
    ever = moved.any(0)
    if not ever.any():
        return ["움직이는 것이 하나도 없습니다."]
    cells = [(row, col) for row in range(2) for col in range(3)]
    alive = [ever[row * h // 2:(row + 1) * h // 2, col * w // 3:(col + 1) * w // 3].mean() > 0.002 for row, col in cells]
    if sum(alive) <= 1:
        found.append("움직임이 화면의 한 구석에만 있습니다. 주인공 말고 바람, 물, 불빛 가운데 하나를 뒤나 앞에 더하세요.")
    if leap.min() > 0.2:
        found.append(f"가장 조용한 순간에도 화면의 {leap.min():.0%}가 크게 바뀝니다. 붙드는 순간이 있어야 움직임이 보입니다.")
    return found


def moments(frames, most=8):
    """한 장에 늘어놓을 순간. 고르게 나누되 가장 크게 바뀐 곳을 꼭 넣는다."""
    n = len(frames)
    if n <= most:
        return list(range(n))
    share = _changed(frames).mean((1, 2))
    picks = {round(k * n / (most - 1)) % n for k in range(most - 1)}
    return sorted(picks | {(int(share[:-1].argmax()) + 1) % n})


def strip(frames, scale=2, across=4, picks=None, gap=4):
    """여러 순간을 한 장에. 마지막 칸은 바뀐 도트가 밝은 그림이다. 어디가 움직이고 어디가 멈췄는지 본다."""
    picks = moments(frames) if picks is None else picks
    heat = _changed(frames).mean(0) ** 0.5
    last = (frames[picks[0]] * 0.25 + heat[..., None] * np.array([255, 190, 80]) * 0.75).astype(np.uint8)
    cells = [np.repeat(np.repeat(a, scale, 0), scale, 1) for a in [*(frames[k] for k in picks), last]]
    h, w = cells[0].shape[:2]
    rows = -(-len(cells) // across)
    out = np.full((rows * (h + gap) + gap, across * (w + gap) + gap, 3), 32, np.uint8)
    for k, cell in enumerate(cells):
        y, x = divmod(k, across)
        out[gap + y * (h + gap):gap + y * (h + gap) + h, gap + x * (w + gap):gap + x * (w + gap) + w] = cell
    return out


def read(path, side=192):
    """영상이나 GIF를 (N, H, W, 3)과 초당 장수로. 길면 LONG장이 되게 솎는다."""
    tool, probe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not tool or not probe:
        raise RuntimeError("영상을 읽으려면 ffmpeg가 필요합니다.")
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"{path}: 파일이 없습니다.")
    done = subprocess.run([probe, "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=width,height,avg_frame_rate,nb_read_frames", "-of", "json", str(path)], capture_output=True)
    streams = json.loads(done.stdout or b"{}").get("streams")
    if not streams:
        raise ValueError(f"{path.name}: 움직이는 그림으로 읽지 못했습니다. {done.stderr.decode(errors='replace').strip()[:200]}")
    s = streams[0]
    top, low = map(int, s["avg_frame_rate"].split("/"))
    fps, count = top / max(low, 1) or 10.0, int(s.get("nb_read_frames") or 1)
    keep = max(-(-count // LONG), 1)
    w, h = reference.fit(s["width"], s["height"], min(side, max(s["width"], s["height"])))
    raw = subprocess.run([tool, "-v", "error", "-i", str(path), "-vf", f"select=not(mod(n\\,{keep})),scale={w}:{h}:flags=area", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    frames = np.frombuffer(raw.stdout, np.uint8)
    n = len(frames) // (w * h * 3)
    return frames[:n * w * h * 3].reshape(n, h, w, 3).copy(), fps / keep


def _spans(act):
    """멈춘 때와 움직이는 때 [[멈췄는가, 처음, 끝]]. 움직이다 한 장 쉬는 것은 멈춤으로 치지 않는다."""
    still = act < max(act.max() * 0.15, 1e-6)
    still[1:-1] &= still[:-2] | still[2:]
    runs = []
    for k, quiet in enumerate(still):
        if runs and runs[-1][0] == quiet:
            runs[-1][2] = k + 1
        else:
            runs.append([bool(quiet), k, k + 1])
    return runs


def _together(act, on):
    """이웃한 칸 가운데 같은 때에 움직이는 것끼리 묶는다. 낚싯대로 이어진 사람과 찌도 때가 다르면 갈라진다."""
    n = len(act)
    soft = (np.roll(act, 1, 0) + 2 * act + np.roll(act, -1, 0)).reshape(n, -1)
    soft = soft - soft.mean(0)
    soft = (soft / np.maximum(np.linalg.norm(soft, axis=0), 1e-9)).reshape(act.shape)
    names, count, left = np.zeros(on.shape, int), 0, {(int(y), int(x)) for y, x in zip(*np.nonzero(on))}
    while left:
        count += 1
        run = [max(left, key=lambda c: act[:, c[0], c[1]].sum())]  # 가장 많이 움직이는 칸에서 번진다
        left -= set(run)
        lead = soft[:, run[0][0], run[0][1]]
        for y, x in run:
            names[y, x] = count
            near = [c for c in ((y + j, x + i) for j in (-1, 0, 1) for i in (-1, 0, 1)) if c in left and max(soft[:, c[0], c[1]] @ lead, soft[:, c[0], c[1]] @ soft[:, y, x] - 0.25) > 0.35]
            left -= set(near)
            run += near
    return names, count


def _places(step, cell=8, most=3):
    """움직이는 자리를 늘 움직이는 둘레와 때때로 움직이는 것으로 나눈다. {always: [자리의 이름], some: [((x0, y0, x1, y1), 때마다의 양)]}"""
    n, h, w = step.shape
    rows, cols = -(-h // cell), -(-w // cell)
    pad = np.zeros((n, rows * cell, cols * cell), bool)
    pad[:, :h, :w] = step
    act = pad.reshape(n, rows, cell, cols, cell).mean((2, 4))
    ever = act.max(0) > 0.05
    busy = (act > np.maximum(act.max(0) * 0.2, 0.02)).mean(0)
    always, some = ever & (busy > 0.6), ever & (busy <= 0.6)
    names, count = _together(act, some)
    found = []
    for k in range(1, count + 1):
        m = names == k
        ys, xs = np.nonzero(m)
        found.append((float(act[:, m].sum()), (int(xs.min()) * cell, int(ys.min()) * cell, min((int(xs.max()) + 1) * cell, w), min((int(ys.max()) + 1) * cell, h)), act[:, m].sum(1)))
    found.sort(key=lambda f: -f[0])
    names, count = label(always)
    size = np.bincount(names.ravel(), minlength=count + 1)[1:]
    wide = []
    for k in np.argsort(-size)[:most]:
        if size[k] >= 4:
            ys, xs = np.nonzero(names == k + 1)
            wide.append(f"{reference.place((xs.mean() + 0.5) * cell / w, (ys.mean() + 0.5) * cell / h)} {size[k] * cell * cell / (h * w):.0%}")
    return {"always": wide, "some": [(box, a) for total, box, a in found[:most] if total > found[0][0] * 0.12 and not all(quiet for quiet, *_ in _spans(a))]}


def study(frames, fps):
    """영상의 움직임. (늘어놓을 순간들, 문장들). 빠르기와 폭은 대상의 키에 대한 비율로 준다."""
    n, h, w = frames.shape[:3]
    lab = to_oklab(to_linear(frames / 255)).astype(np.float32)
    step = np.linalg.norm(np.diff(lab, axis=0), axis=-1) > 0.05
    share = step.mean((1, 2))
    lines = [f"{n / fps:.1f}초, 읽은 장면 {n}장 (초당 {fps:.1f}장)"]
    if not step.any():
        return [0], [*lines, "움직이는 것이 없습니다."]
    if np.median(share) > 0.4:
        lines.append("  화면 전체가 움직입니다. 카메라가 움직이는 영상이면 아래 값은 대상의 움직임이 아닙니다.")
    places, keys = _places(step), {0}
    if places["always"]:
        lines.append(f"늘 움직이는 둘레: {', '.join(places['always'])}. 물결, 잎, 연기처럼 배경에 까는 것입니다.")
    for k, (box, act) in enumerate(places["some"]):
        x0, y0, x1, y1 = box
        lines.append(f"{'가나다'[k]}. {reference.place((x0 + x1) / 2 / w, (y0 + y1) / 2 / h)}, 화면의 {(x1 - x0) / w:.0%} x {(y1 - y0) / h:.0%}")
        part = lab[:, y0:y1, x0:x1]
        away = np.linalg.norm(part - np.median(part, axis=0), axis=-1) > 0.08  # 가운데값이 버티는 자세다
        ys, xs = np.mgrid[0:y1 - y0, 0:x1 - x0]
        size = away.sum((1, 2))
        far = int(size.argmax())
        for quiet, a, b in _spans(act):
            peak = a + int(act[a:b].argmax())
            lines.append(f"    {a / fps:5.2f}~{b / fps:5.2f}초  " + ("멈춤" if quiet else f"움직임. 가장 빠른 때 {peak / fps:.2f}초"))
            keys |= {a} | (set() if quiet else {peak})
        if size.max():
            on = size > size.max() * 0.3
            mid = np.array([(xs[m].mean(), ys[m].mean()) for m, ok in zip(away, on) if ok])
            side, up = np.ptp(mid, axis=0)
            lines.append(f"    버티는 자세에서 가장 먼 때 {far / fps:.2f}초" + (f". 덩어리의 한가운데가 옆으로 {side:.0f}, 위아래로 {up:.0f} 갑니다(이 자리의 키는 {y1 - y0})." if max(side, up) >= 1.5 else ". 옮겨 가지 않고 모양이 바뀝니다."))
            keys.add(far)
    if len(places["some"]) > 1:
        first = [_spans(act) for _, act in places["some"]]
        start = [min((a for quiet, a, _ in s if not quiet), default=0) for s in first]
        lines.append("움직이기 시작하는 차례: " + " → ".join(f"{'가나다'[k]}({start[k] / fps:.2f}초)" for k in np.argsort(start, kind="stable")))
    least = max(int(fps * 0.3), 2)
    if n > least + 2:
        small = lab[:, ::4, ::4].reshape(n, -1)
        gap = np.array([np.sqrt(((small[k:] - small[:n - k]) ** 2).mean(1)).mean() for k in range(1, n - 1)])
        usual = gap.max()
        dips = [k + 1 for k in range(least, min(len(gap) - 1, n // 2 + 2)) if gap[k] < gap[k - 1] and gap[k] <= gap[k + 1] and gap[k] < usual * 0.45]
        if dips:
            lines.append(f"{dips[0] / fps:.2f}초마다 되풀이됩니다.")
    keys = sorted(keys)
    if len(keys) > 11:
        keys = [keys[round(i * (len(keys) - 1) / 10)] for i in range(11)]
    if len(keys) < 6:
        keys = sorted({*keys, *(round(i * (n - 1) / 7) for i in range(8))})
    return keys, lines
