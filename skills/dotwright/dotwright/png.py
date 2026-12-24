"""PNG 쓰기와 읽기. 정지 그림은 RGB/RGBA로, 움직이는 그림은 팔레트를 쓰는 APNG로 저장한다."""
import struct
import zlib

import numpy as np

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def _header(w, h, color_type):
    return _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0))


def _pack(image):
    rows = image.reshape(image.shape[0], -1)
    return zlib.compress(np.pad(rows, ((0, 0), (1, 0))).tobytes(), 9)


def _enlarge(image, scale):
    return np.asarray(image, dtype=np.uint8).repeat(scale, axis=0).repeat(scale, axis=1)


def write(path, image, scale=1):
    """image는 (H, W, 3 또는 4) uint8. scale은 정수배 확대."""
    image = _enlarge(image, scale)
    h, w, channels = image.shape
    with open(path, "wb") as f:
        f.write(SIGNATURE + _header(w, h, {3: 2, 4: 6}[channels]) + _chunk(b"IDAT", _pack(image)) + _chunk(b"IEND", b""))


def write_animation(path, index, palette, fps, scale=1):
    """index는 (N, H, W) 팔레트 번호. 두 번째 프레임부터는 바뀐 영역만 저장한다."""
    frames, h, w = index.shape
    out = [SIGNATURE, _header(w * scale, h * scale, 3), _chunk(b"acTL", struct.pack(">II", frames, 0)), _chunk(b"PLTE", palette.tobytes())]
    order = 0
    for k in range(frames):
        x0, y0, x1, y1 = 0, 0, w, h
        if k:
            ys, xs = np.nonzero(index[k] != index[k - 1])
            x0, y0, x1, y1 = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else (0, 0, 1, 1)
        out.append(_chunk(b"fcTL", struct.pack(">IIIIIHHBB", order, *((v * scale) for v in (int(x1 - x0), int(y1 - y0), int(x0), int(y0))), 1, fps, 0, 0)))
        data = _pack(_enlarge(index[k, y0:y1, x0:x1], scale))
        order += 1
        if k:
            data = struct.pack(">I", order) + data
            order += 1
        out.append(_chunk(b"fdAT" if k else b"IDAT", data))
    with open(path, "wb") as f:
        f.write(b"".join(out) + _chunk(b"IEND", b""))


def read(path):
    """(H, W, 4) uint8. 한 줄씩 저장한 PNG면 비트 수와 색 형식을 가리지 않는다. 움직이는 PNG는 첫 장만 읽는다."""
    with open(path, "rb") as f:
        return decode(f.read(), path)


def decode(data, path="그림"):
    if not data.startswith(SIGNATURE):
        raise ValueError(f"{path}: PNG가 아닙니다.")
    at, body, palette, clear = 8, b"", None, None
    while at < len(data):
        size, tag = struct.unpack(">I", data[at:at + 4])[0], data[at + 4:at + 8]
        part = data[at + 8:at + 8 + size]
        at += size + 12
        if tag == b"IHDR":
            w, h, bits, kind, _, _, woven = struct.unpack(">IIBBBBB", part)
        elif tag == b"PLTE":
            palette = np.frombuffer(part, np.uint8).reshape(-1, 3)
        elif tag == b"tRNS":
            clear = np.frombuffer(part, np.uint8)
        elif tag == b"IDAT":
            body += part
    if woven:
        raise ValueError(f"{path}: 비월 저장한 PNG는 읽지 못합니다. 다시 저장해 주세요.")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[kind]
    step, line = max(channels * bits // 8, 1), (w * channels * bits + 7) // 8
    raw = np.frombuffer(zlib.decompress(body), np.uint8).reshape(h, line + 1)
    rows, before = np.zeros((h, line), np.uint8), np.zeros(line, np.uint8)
    for y in range(h):
        before = rows[y] = _unfilter(raw[y, 0], raw[y, 1:], before, step)
    if bits == 16:
        rows = rows[:, ::2]
    elif bits < 8:
        rows = np.unpackbits(rows, axis=1).reshape(h, -1, bits) @ (1 << np.arange(bits)[::-1])
        rows = rows[:, :w * channels] * (1 if kind == 3 else 255 // (2 ** bits - 1))
    a = rows[:, :w * channels].reshape(h, w, channels).astype(np.uint8)
    solid = np.full((h, w, 1), 255, np.uint8)
    if kind == 3:
        if clear is not None:
            solid = np.pad(clear, (0, 256 - len(clear)), constant_values=255)[a]
        return np.dstack([palette[a[..., 0]], solid])
    color = a[..., :3] if channels > 2 else a[..., :1].repeat(3, axis=2)
    return np.dstack([color, a[..., -1:] if channels in (2, 4) else solid])


def _unfilter(how, row, up, step):
    if how == 0:
        return row
    if how == 2:
        return row + up
    if how == 1:
        return np.add.accumulate(row.reshape(-1, step), axis=0, dtype=np.uint8).ravel()
    out, up = bytearray(row.tobytes()), up.tobytes()
    for i, value in enumerate(out):
        a, b = out[i - step] if i >= step else 0, up[i]
        if how == 3:
            out[i] = value + (a + b >> 1) & 255
        else:
            c = up[i - step] if i >= step else 0
            pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
            out[i] = value + (a if pa <= pb and pa <= pc else b if pb <= pc else c) & 255
    return np.frombuffer(bytes(out), np.uint8)
