"""그리기 전에 쓰는 줄이기 계획. 여기에 없는 것은 그리지 않는다."""
from dataclasses import dataclass, field

import numpy as np

from .color import to_linear, to_oklab


KINDS = ("도구", "천", "유리", "종이", "풀", "사연")  # 풀은 화분과 먹을 것, 사연은 이 사람에게만 있는 물건


def hues(flat):
    """그림에 색상이 몇 가지나 고르게 쓰였는가. 채도가 높은 도트일수록 크게 센다. 색상환을 스물넷으로 나누어 센 것이라 한 빛깔이면 1에 가깝다."""
    ab = to_oklab(to_linear(flat / 255))[:, 1:]
    rich = np.hypot(ab[:, 0], ab[:, 1])
    share = np.histogram(np.degrees(np.arctan2(ab[:, 1], ab[:, 0])) % 360, bins=24, range=(0, 360), weights=rich)[0]
    share = share[share > 0] / max(share.sum(), 1e-9)
    return float(np.exp(-(share * np.log(share)).sum()))


@dataclass(frozen=True)
class Brief:
    """sentence: 그림을 본 사람이 하게 될 말 한 문장. 동작이나 상태가 들어간다.
    keep: 이것을 지우면 못 알아보는 것. 셋까지. drop: 있지만 뺀 것과 그 이유. push: 실제보다 키우거나 휘거나 옮기는 것 하나.
    size: 도트 (폭, 높이). colors: 색의 수.
    light: 빛의 한 문장. 어디서 들어와 어디에 닿고, 어디가 어둡게 남는가. 배경이 있는 그림에 쓴다.
    things: 소품 {이름: (갈래, 말해 주는 것)}. 갈래는 KINDS에서 고른다. 사람이 일하거나 사는 자리에 쓴다."""
    sentence: str
    keep: tuple
    drop: dict
    push: str
    size: tuple
    colors: int
    light: str = ""
    things: dict = field(default_factory=dict)

    def __post_init__(self):
        if not 1 <= len(self.keep) <= 3:
            raise ValueError(f"남길 것이 {len(self.keep)}개입니다. 지웠을 때 못 알아보는 것 셋까지만 고르세요.")
        if len(self.drop) < 2:
            raise ValueError("뺀 것이 둘은 있어야 합니다. 뺀 것이 없으면 아직 줄이지 않은 것입니다.")
        if not self.sentence.strip() or not self.push.strip():
            raise ValueError("문장과 과장할 것을 비워 두지 마세요.")
        kinds = [kind for kind, _ in self.things.values()]
        if set(kinds) - set(KINDS):
            raise ValueError(f"소품의 갈래는 {', '.join(KINDS)} 가운데 고르세요: {set(kinds) - set(KINDS)}")
        if len(kinds) >= 4 and (len(set(kinds)) < 4 or "사연" not in kinds):
            raise ValueError(f"소품 {len(kinds)}개의 갈래가 {', '.join(sorted(set(kinds)))}뿐입니다. 넷 이상으로 섞고, 이 사람에게만 있는 물건(사연)을 하나 넣으세요.")

    def scene(self, image):
        """장면의 배경이 계획을 넘었는지. 인물은 제 색을 들고 오므로 세지 않는다."""
        h, w = image.shape[:2]
        colors = len(np.unique(image[..., :3].reshape(-1, 3), axis=0))
        return [*([f"크기가 {w}x{h}입니다. 계획은 {self.size[0]}x{self.size[1]}이었습니다."] if (w, h) != tuple(self.size) else []),
                *([f"배경의 색이 {colors}개입니다. 계획은 {self.colors}개였습니다. 거의 같은 색부터 하나로 합치세요."] if colors > self.colors else []),
                *(self._tones(image) if self.light else [])]

    def _tones(self, image):
        """빛의 문장을 적었으면 밝기가 정말 갈렸는지 본다."""
        flat = image[..., :3].reshape(-1, 3)
        names, count = np.unique(flat, axis=0, return_counts=True)
        light = to_oklab(to_linear(flat / 255))[:, 0]
        low, first, third, high = np.percentile(light, [10, 25, 75, 97])
        wide, bright = count.max() / len(flat), (light > 0.86).mean()
        plain = to_oklab(to_linear(names[count.argmax()] / 255))[0] > 0.45  # 어둠은 한 색으로 넓어도 된다
        color = "#" + bytes(names[count.argmax()].tolist()).hex()
        return [*([f"{color} 한 색이 배경의 {wide:.0%}입니다. 빛의 단계나 재질로 나누세요."] if wide > 0.28 and plain else []),
                *([f"어두운 곳과 밝은 곳의 차이가 작습니다({low:.2f}~{high:.2f}). 그늘을 더 낮추세요."] if high - low < 0.28 else []),
                *([f"가운데 밝기가 {first:.2f}~{third:.2f}에 몰려 납작합니다. 벽, 바닥, 가구의 재질 색을 밝고 어둡게 더 벌리세요."] if third - first < 0.12 and first > 0.4 else []),
                *([f"아주 밝은 곳이 {bright:.0%}입니다. 볕은 적을수록 눈에 띕니다."] if bright > 0.35 else []),
                *([f"색상이 한쪽에 몰렸습니다(고르게 쓴 색상 {hues(flat):.1f}가지). 벽, 판자, 가구를 밝기가 아니라 색상으로 가르세요."] if self.things and hues(flat) < 5.2 and first > 0.4 else [])]

    def check(self, canvas):
        """다 그린 그림이 계획을 지켰는지. 테두리 두 도트까지는 봐준다."""
        found, (w, h) = [], self.size
        if len(canvas[0]) > w + 2 or len(canvas) > h + 2:
            found.append(f"크기가 {len(canvas[0])}x{len(canvas)}입니다. 계획은 {w}x{h}입니다.")
        used = len({c for row in canvas for c in row if c})
        if used > self.colors:
            found.append(f"색이 {used}개입니다. 계획은 {self.colors}개입니다.")
        return found
