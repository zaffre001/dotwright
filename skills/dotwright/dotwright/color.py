"""색 공간 변환과 램프. 엔진 안의 색은 모두 선형 RGB(0~1)이고, 색을 비교하거나 섞을 때만 Oklab을 쓴다."""
import numpy as np

_TO_LMS = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                    [0.2119034982, 0.6806995451, 0.1073969566],
                    [0.0883024619, 0.2817188376, 0.6299787005]])
_TO_LAB = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                    [1.9779984951, -2.4285922050, 0.4505937099],
                    [0.0259040371, 0.7827717662, -0.8086757660]])
_FROM_LMS, _FROM_LAB = np.linalg.inv(_TO_LMS), np.linalg.inv(_TO_LAB)


def to_linear(srgb):
    c = np.asarray(srgb, dtype=float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(linear):
    c = np.clip(linear, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def to_oklab(linear):
    return np.cbrt(np.maximum(linear, 0) @ _TO_LMS.T) @ _TO_LAB.T


def from_oklab(lab):
    return np.clip((lab @ _FROM_LAB.T) ** 3 @ _FROM_LMS.T, 0, 1)


def rgb(color):
    """'#rrggbb'를 선형 RGB로."""
    return to_linear([int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def ramp(*colors, steps=6):
    """어두운 색에서 밝은 색 순서로 준 색들을 steps 단계로 잇는다."""
    stops = np.array([to_oklab(rgb(c)) for c in colors])
    at = np.linspace(0, len(stops) - 1, steps)
    return from_oklab(np.stack([np.interp(at, np.arange(len(stops)), stops[:, k]) for k in range(3)], axis=1))


def hexa(lab):
    """Oklab 하나를 '#rrggbb'로."""
    return "#" + bytes(np.rint(to_srgb(from_oklab(np.asarray(lab, float))) * 255).astype(int).tolist()).hex()


def lift(color, amount, toward=None, hue=0.02):
    """밝기를 amount만큼 옮긴 색. toward를 주면 색상도 그쪽으로 옮긴다."""
    lab = to_oklab(rgb(color))
    lab[0] = np.clip(lab[0] + amount, 0, 1)
    if toward:
        way = to_oklab(rgb(toward))[1:]
        lab[1:] += way / max(np.hypot(*way), 0.03) * hue
    return hexa(lab)


def hues(color, count=3, spread=0.022, seed=0):
    """밝기는 거의 같고 색상만 조금씩 다른 이웃 색들. 널, 타일, 벽지처럼 되풀이되는 것에 번갈아 쓴다.
    같은 색을 밝고 어둡게만 나누면 종이처럼 보이고, 색상이 갈리면 낡고 손때 묻은 것으로 보인다."""
    lab = to_oklab(rgb(color))
    turn = seed * 2.4 + np.arange(count) * 2 * np.pi / count + 0.6
    return [hexa(lab + (0.012 * np.cos(2 * t), spread * np.cos(t), spread * np.sin(t))) for t in turn]


def luminance(linear):
    return linear @ np.array([0.2126, 0.7152, 0.0722])
