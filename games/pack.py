"""찍은 그림과 소리를 HTML 하나에 담는다. 설치도 서버도 없이 두 번 누르면 열린다.

    pack = Pack("제목", 180, 240)
    pack.art("run", 캔버스들, at=(20, 40))     # at은 발밑이 놓인 칸
    pack.sound("jump", sound.SOUNDS["jump"]())
    pack.save("게임.html", "규칙.js", "화면.js", words=words)

그림은 한 장의 PNG에 모으고, 글자는 쓰인 것만 담는다. 규칙과 화면은 자바스크립트 파일로 따로 둔다.
"""
import base64
import json
import tempfile
from pathlib import Path

import numpy as np

from dotwright import letters, png, sound
from dotwright.stamp import pixels

HERE = Path(__file__).parent
WIDE = 1024  # 모음 그림의 폭


def _bytes(write, suffix):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"x{suffix}"
        write(path)
        return base64.b64encode(path.read_bytes()).decode()


class Pack:
    def __init__(self, title, w, h, icon="#c84c48"):
        self.title, self.w, self.h, self.icon = title, w, h, icon
        self.images, self.sheets, self.sounds = [], {}, {}

    def art(self, name, canvases, at=(0, 0), fps=8):
        """canvases는 도트 캔버스나 (H, W, 4) 배열의 목록이다. 빈 가장자리는 잘라 내고 at에서 잰 자리만 기억한다."""
        frames = []
        for canvas in canvases:
            image = canvas if isinstance(canvas, np.ndarray) else pixels(canvas)
            if image.shape[2] == 3:
                image = np.dstack([image, np.full(image.shape[:2], 255, np.uint8)])
            ys, xs = np.nonzero(image[..., 3])
            x0, y0, x1, y1 = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else (0, 0, 1, 1)
            frames.append([len(self.images), int(x0 - at[0]), int(y0 - at[1])])
            self.images.append(image[y0:y1, x0:x1])
        self.sheets[name] = {"fps": fps, "frames": frames}

    def sound(self, name, samples, peak=0.6, loop=False):
        self.sounds[name] = {"wav": _bytes(lambda path: sound.save(path, sound.level(samples, peak)), ".wav"), "loop": loop}

    def _atlas(self):
        """높은 것부터 줄을 맞춰 놓는다."""
        spots, x, y, tall = [None] * len(self.images), 0, 0, 0
        for k in sorted(range(len(self.images)), key=lambda k: -self.images[k].shape[0]):
            h, w = self.images[k].shape[:2]
            if x + w > WIDE:
                x, y, tall = 0, y + tall, 0
            spots[k] = (x, y, w, h)
            x, tall = x + w, max(tall, h)
        sheet = np.zeros((y + tall, WIDE, 4), np.uint8)
        for (x, y, w, h), image in zip(spots, self.images):
            sheet[y:y + h, x:x + w] = image
        return sheet, spots

    def _font(self, words):
        """쓰인 글자만 한 줄로 늘어놓는다. 흰 도트로 담고 색은 그릴 때 입힌다."""
        used = sorted(set("".join(json.dumps(words, ensure_ascii=False)).upper()) | set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789%+-?!:.,/"))
        cells, at, x = [], {}, 0
        for char in used:
            cell = letters.glyph(char)
            if char != " " and not any(map(any, cell)):
                continue
            at[char] = [x, len(cell[0])]
            cells.append(np.array(cell, bool))
            x += len(cell[0])
        on = np.concatenate(cells, axis=1)
        return np.dstack([np.full(on.shape, 255, np.uint8)] * 3 + [on.astype(np.uint8) * 255]), at

    def save(self, path, *scripts, words=None, data=None):
        strip, at = self._font(words or {})
        font = {"at": at, "wide": strip.shape[1], "high": letters.HIGH, "png": _bytes(lambda p: png.write(p, strip), ".png")}
        sheet, spots = self._atlas()
        for one in self.sheets.values():
            one["frames"] = [[*spots[k], dx, dy] for k, dx, dy in one["frames"]]
        game = {"w": self.w, "h": self.h, "title": self.title, "sheets": self.sheets, "font": font, "sounds": self.sounds, "words": words or {}, "data": data or {},
                "atlas": _bytes(lambda p: png.write(p, sheet), ".png")}
        code = "\n".join((HERE / name).read_text(encoding="utf-8") for name in ("play.js", *scripts))
        page = (HERE / "page.html").read_text(encoding="utf-8")
        for mark, text in (("{{TITLE}}", self.title), ("{{GAME}}", json.dumps(game, ensure_ascii=False).replace("</", "<\\/")), ("{{CODE}}", code.replace("</script", "<\\/script"))):
            page = page.replace(mark, text)
        Path(path).write_text(page, encoding="utf-8")
        return len(page)
