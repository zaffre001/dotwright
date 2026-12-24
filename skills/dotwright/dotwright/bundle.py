"""레이어를 뱅크로 만들 조각 PNG와 배치 정보(JSON)로 저장한다. Unity의 DotBankImporter가 읽는다."""
import json

import numpy as np

from . import png
from .clock import MAX_FRAMES

TILE = 256  # 조각의 폭. 8의 배수라야 8x8 조각의 경계가 어긋나지 않는다.


def split(frames):
    """레이어 (N, H, W, 4)를 가로로 자른다. (왼쪽 끝, 조각) 목록. 빈 조각은 버리고, 움직이지 않는 조각은 한 장만 남긴다."""
    tiles = []
    for x in range(0, frames.shape[2], TILE):
        tile = frames[:, :, x:x + TILE]
        if tile[..., 3].any():
            tiles.append((x, tile[:1] if (tile == tile[0]).all() else tile))
    return tiles


def write(folder, name, scene, layers, fps):
    """folder에 name.json과 조각 PNG를 쓴다. 쓴 PNG의 수를 준다."""
    longest = max((len(f) for f in layers.values()), default=0)
    if longest > MAX_FRAMES:
        raise ValueError(f"프레임이 {longest}개입니다. Unity 뱅크의 클립 하나에는 {MAX_FRAMES}프레임까지 담습니다.")
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{name}-*.png"):
        old.unlink()
    painted = {layer.name: layer for layer in scene.layers}
    entries, count = [], 0
    for k, (layer, frames) in enumerate(layers.items()):
        tiles = []
        for t, (x, tile) in enumerate(split(frames)):
            clip = f"{name}-{k}-{layer}-{t}"
            for f, image in enumerate(tile):
                png.write(folder / f"{clip}_{f}.png", image)  # 임포터는 끝의 숫자를 프레임 번호로 읽는다
            tiles.append({"x": x, "width": tile.shape[2], "frames": len(tile), "clip": clip})
            count += len(tile)
        source = painted.get(layer)  # 하늘은 화면에 붙어 있고 scene.layers에 없다
        entries.append({"name": layer, "scroll": source.scroll if source else 0.0, "width": frames.shape[2],
                        "front": bool(source and source.depth < 0), "tiles": tiles})
    # 캐릭터를 비추는 빛. 그림은 위에서부터, 월드는 아래에서부터 세고, 등불은 도트의 한가운데에 있다.
    lamps, shades = scene.figures.light(scene.lamps) if scene.figures else ([], [])
    lamps = [{"x": float(lamp.x) + 0.5, "y": float(scene.height - lamp.y) - 0.5, "radius": float(lamp.radius), "tint": tint} for lamp, tint in lamps]
    shades = [dict(zip("rgb", shade.tolist())) for shade in shades]
    info = {"view": scene.view, "width": scene.width, "height": scene.height, "wrap": scene.wrap, "fps": fps,
            "lamps": lamps, "shades": shades, "layers": entries}
    (folder / f"{name}.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return count
