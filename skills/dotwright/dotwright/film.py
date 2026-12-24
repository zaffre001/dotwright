"""프레임을 영상으로. 소리를 주면 함께 담는다. MP4와 GIF에는 ffmpeg가 필요하고, APNG는 없어도 된다."""
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from . import png, sound as sounds
from .color import to_linear, to_oklab


def _ffmpeg():
    found = shutil.which("ffmpeg")
    if not found:
        raise RuntimeError("ffmpeg가 없습니다. .png(APNG)로 저장하거나 ffmpeg를 설치하세요.")
    return found


def save(path, frames, fps, scale=4, sound=None):
    """frames는 (N, H, W, 3) uint8. 확장자로 형식을 고른다: .mp4 .gif .png"""
    path, frames = Path(path), np.asarray(frames, np.uint8)
    n, h, w = frames.shape[:3]
    if path.suffix == ".png":
        colors, index, count = np.unique(frames.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
        if len(colors) > 256:  # 빛이 바뀌는 동안 인물의 색이 조금씩 갈린다. 많이 쓴 256색만 남기고 나머지는 가장 가까운 색에 합친다
            keep = np.sort(np.argsort(-count, kind="stable")[:256])
            lab = to_oklab(to_linear(colors / 255))
            swap = np.array([np.linalg.norm(lab[keep] - one, axis=1).argmin() for one in lab])
            colors, index = colors[keep], swap[index.ravel()]
        return png.write_animation(path, index.reshape(n, h, w).astype(np.uint8), colors, fps, scale)
    pipe = [_ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
    grow = f"scale={w * scale}:{h * scale}:flags=neighbor"
    with tempfile.TemporaryDirectory() as folder:
        if path.suffix == ".gif":
            pipe += ["-filter_complex", f"{grow},split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=none", "-loop", "0"]
        else:
            if sound is not None:
                sounds.save(Path(folder) / "sound.wav", sound)
                pipe += ["-i", str(Path(folder) / "sound.wav"), "-c:a", "aac", "-b:a", "160k", "-shortest"]
            pipe += ["-vf", f"{grow},pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14"]
        subprocess.run([*pipe, str(path)], input=frames.tobytes(), check=True)
