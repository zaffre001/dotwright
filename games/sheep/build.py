"""아이소메트릭 예제 게임 "양이 말을 안 듣습니다"를 HTML 하나로 묶는다: python games/sheep/build.py

규칙은 rules.js, 화면은 screen.js, 풍경은 land.py, 인물은 figures.py에 있다. 여기서는 그것들을 구워 담기만 한다.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "skills" / "dotwright"), str(ROOT / "works"), str(HERE.parent), str(HERE)]
import figures as fig
import land
from dotwright import OUTLINE, render, sound
from dotwright.letters import HIGH, width, write
from dotwright.stamp import blank, outline, paint, pixels
from land import AIR, C, H, LEVELS, TIMES, W, calm, hash2, hexed
from moves import trot
from pack import Pack

WORDS = {
    "press": {"ko": "아무 데나 누르세요", "en": "PRESS ANYTHING"}, "lang": {"ko": "L ENGLISH", "en": "L 한국어"}, "goon": {"ko": "% 판부터 이어집니다", "en": "CONTINUES AT LEVEL %"},
    "rule": {"ko": "옆에 서면, 양은 반대쪽으로 한 칸 달아납니다.", "en": "STAND BESIDE A SHEEP. IT STEPS AWAY FROM YOU."},
    "back": {"ko": "되돌리기", "en": "UNDO"}, "again": {"ko": "다시", "en": "RETRY"},
    "n0": {"ko": "양을 우리에 넣어 주세요. 양은 생각이 다릅니다.", "en": "PUT THE SHEEP IN THE PEN. IT DISAGREES."},
    "n1": {"ko": "두 마리입니다. 의견은 하나입니다.", "en": "TWO SHEEP. ONE OPINION."},
    "n2": {"ko": "다리는 하나, 양보는 없습니다.", "en": "ONE BRIDGE. NOBODY YIELDS."},
    "n3": {"ko": "뛰어내리기는 합니다. 올라가지는 않습니다.", "en": "THEY JUMP DOWN. THEY DO NOT CLIMB UP."},
    "n4": {"ko": "식사 중입니다. 두 번 부르셔야 합니다.", "en": "THEY ARE DINING. PLEASE ASK TWICE."},
    "n5": {"ko": "얼음 위에서는 못 멈춥니다. 인정은 안 합니다.", "en": "THEY CANNOT STOP ON ICE. THEY DENY IT."},
    "no0": {"ko": "싫습니다.", "en": "NO."}, "no1": {"ko": "막혔습니다.", "en": "BLOCKED."}, "no2": {"ko": "못 들었습니다.", "en": "PARDON?"}, "no3": {"ko": "여기가 좋습니다.", "en": "I LIKE IT HERE."},
    "eat": {"ko": "식사 중입니다.", "en": "I AM EATING."}, "slip": {"ko": "일부러 그랬습니다.", "en": "I MEANT TO DO THAT."}, "dive": {"ko": "우연입니다.", "en": "A COINCIDENCE."},
    "in0": {"ko": "들른 것뿐입니다.", "en": "JUST VISITING."}, "in1": {"ko": "좁습니다.", "en": "IT IS SMALL."}, "in2": {"ko": "쉬러 왔습니다.", "en": "I NEEDED A REST."},
    "push": {"ko": "밀지 마세요.", "en": "DO NOT PUSH."},
    "done0": {"ko": "들어갔습니다. 양이 정한 일입니다.", "en": "IT IS IN. IT WAS THE SHEEP'S IDEA."},
    "done1": {"ko": "모두 들어갔습니다. 우연입니다.", "en": "ALL IN. PURE COINCIDENCE."},
    "done2": {"ko": "모두 들어갔습니다. 다리는 남았습니다.", "en": "ALL IN. THE BRIDGE SURVIVED."},
    "done3": {"ko": "모두 들어갔습니다. 해도 들어갑니다.", "en": "ALL IN. SO IS THE SUN."},
    "done4": {"ko": "모두 들어갔습니다. 배도 부릅니다.", "en": "ALL IN. ALSO FULL."},
    "done5": {"ko": "모두 들어갔습니다.", "en": "ALL IN."},
    "gate": {"ko": "문은 안 닫았습니다.", "en": "NOBODY CLOSED THE GATE."},
    "end": {"ko": "걸음 %. 양은 세지 않았습니다.", "en": "% STEPS. THE SHEEP DID NOT COUNT."},
    "fresh": {"ko": "처음부터", "en": "START OVER"}, "hey": {"ko": "저기요.", "en": "EXCUSE ME."}, "hey1": {"ko": "여러분.", "en": "EVERYONE."},
    "bye": {"ko": "다녀오겠습니다.", "en": "BACK LATER."},
}
TITLE = {"ko": "양이 말을 안 듣습니다", "en": "SHEEP DO NOT LISTEN"}
# 첫 화면의 섬. 양은 모두 등을 돌리고 있다
COVER = {"time": "noon", "shift": [0, 22], "gates": [[6, 4, "left"], [6, 3, "left"]], "map": ["  ..... ", " T....pp", "......pp", ".......R", " .......", "  ....  "]}
# 인물은 땅과 같은 빛을 받는다. 흰 빛에 견준 빛의 색
LIGHTS = {"spring": (1.0, 0.985, 0.975), "noon": (1.0, 1.0, 0.985), "stream": (1.0, 0.97, 0.88), "autumn": (1.0, 0.94, 0.86), "night": (0.68, 0.74, 0.96), "snow": (0.95, 0.95, 1.0)}
# 아래의 구름 위에 놓이는 글자의 빛깔
INKS = {"spring": "#6c5068", "noon": "#3c5c80", "stream": "#6c5840", "autumn": "#684868", "night": "#f4f0ff", "snow": "#5c5080"}


def lit(canvas, time):
    """그 때의 빛을 받은 인물. 바깥 테두리의 색은 그대로 둔다."""
    image = pixels(canvas).copy()
    line = (image[..., :3] == hexed(OUTLINE)).all(-1)
    image[..., :3] = np.where(line[..., None], image[..., :3], np.clip(np.rint(image[..., :3] * np.array(LIGHTS[time])), 0, 255)).astype(np.uint8)
    return image


def shade(time, body):
    """인물이 땅에 드리우는 그늘. 발밑에서 잰 (y, 처음 x, 끝 x)의 줄로 담는다. body는 (높이, 반지름) 목록이다."""
    tx, ty, tz = TIMES[time]["toward"]
    xs, ys = np.meshgrid(np.arange(-60, 60) + 0.5, np.arange(-40, 40) + 0.5)
    gx, gy = xs / 2 + ys, xs / 2 - ys  # 화면의 도트에서 땅의 자리로
    on = np.any([(gx - z * tx / -tz) ** 2 + (gy - z * ty / -tz) ** 2 < r * r for z, r in body], axis=0)
    return [[int(k - 40), int(np.nonzero(row)[0][0] - 60), int(np.nonzero(row)[0][-1] - 59)] for k, row in enumerate(on) if row.any()]


MAN = [(z, 3.5 + 0.12 * z) for z in range(0, 12, 2)] + [(14, 6), (18, 6.5), (22, 7.5)]
EWE = [(0, 5), (3, 6), (6, 6.5), (9, 5.5)]


def scenery(pack, k, level, seed):
    """판 하나의 풍경. 땅과 물건을 따로 굽고, 화면이 깊이 순서대로 겹칠 수 있게 깊이를 함께 적는다.
    배경은 모두 calm으로 채도를 낮춘다. 우리의 짚, 토끼풀, 등처럼 판을 읽는 데 필요한 것만 원래의 빛깔로 남긴다."""
    time = level["time"]
    soft = lambda image, spare=None: calm(image, spare, TIMES[time].get("keep"))
    scene, board = land.scene_of(level, seed=seed)
    layers = {name: a[0] for name, a in render(scene, 96).layers.items() if name != "sky"}
    bare, _ = land.scene_of(level, seed=seed, props=False)  # 해를 뺀 땅. 인물의 그늘은 이 그림을 그늘의 모양으로 오려 낸 것이다
    bare.palette = tuple("#%02x%02x%02x" % tuple(c) for c in np.unique(np.concatenate([a[a[..., 3] > 0][:, :3] for a in layers.values()]), axis=0))
    dusk = np.dstack([render(bare, 96).dusk, layers["land"][..., 3]])
    pack.art(f"sky{k}", [calm(land.sky_of(time, len(pack.sheets)), keep=AIR)])
    drift = land.clouds_of(time, seed * 5)[:2 if k == "T" else None]  # 첫 화면에서는 제목의 뒤를 비워 둔다
    pack.art(f"cloud{k}", [calm(image, keep=AIR) for image, *_ in drift])
    pack.art(f"land{k}", [soft(layers["land"], board.pen)])
    pack.art(f"dusk{k}", [soft(dusk, board.pen)])
    pack.art(f"mist{k}", [calm(land.mist_of(time, seed), keep=AIR)])
    if hasattr(board, "brim"):
        pack.art(f"fall{k}", [soft(image) for image in land.falls_of(board, TIMES[time])])
    props, clover = [], {}
    for name, image in layers.items():
        kind, _, at = name.partition(" ")
        if kind in ("tree", "rock"):
            x, y = map(int, at.split(","))
            props.append((x - y, calm(image, keep=0.68) if kind == "tree" and time == "autumn" else soft(image)))  # 단풍은 노을 판의 주인공이라 덜 낮춘다
        elif kind == "fence":
            x, y, way = at.split(",")
            props.append((int(x) - int(y) + (0.5 if way == "x" else -0.5), soft(image)))
        elif kind == "lamp":
            props.append((board.lamp[0] / C - board.lamp[1] / C + 0.4, image))
        elif kind in ("clover", "stubble"):
            clover.setdefault(at, [None, None])[kind == "stubble"] = image
    pack.art(f"prop{k}", [image for _, image in props])
    if clover:
        pack.art(f"clover{k}", [image for pair in clover.values() for image in pair])
    return {"at": [board.view.x0, board.view.y0], "depth": [d for d, _ in props], "clover": list(clover), "drift": [[x, y, v] for _, x, y, v in drift], "time": time, "ink": INKS[time],
            "man": shade(time, MAN), "ewe": shade(time, EWE)}


def cast(pack, time):
    """그 때의 빛을 입힌 목동과 양."""
    for view in ("front", "back"):
        pack.art(f"man_{view}_{time}", [lit(c, time) for c in fig.breathe(view) + fig.stroll(view) + fig.cheer(view)], at=(17, 37))
    ewe = lambda arts: [lit(c, time) for c in arts]
    pack.art(f"ewe_front_{time}", ewe([fig.sheep(), fig.sheep(fig.BLINK), fig.sheep(fig.BODY, 7), fig.sheep(fig.BODY, 8), fig.sheep(fig.LOAF), fig.sheep(fig.LOAF_SHUT)]), at=(12, 12))
    pack.art(f"ewe_back_{time}", ewe([fig.sheep(fig.BEHIND)]), at=(12, 12))
    pack.art(f"trot_front_{time}", ewe(trot("sheep")), at=(12, 13))
    pack.art(f"trot_back_{time}", ewe(trot("sheep behind")), at=(12, 13))


def heading(text, scale=2):
    """첫 화면의 제목. 크림색 글자에 짙은 테두리, 아래로 두 도트의 그늘."""
    cells = blank(width(text), HIGH)
    write(cells, text, 0, 0, "#fff8e4")
    on = np.pad(np.array([[c is not None for c in row] for row in cells]).repeat(scale, 0).repeat(scale, 1), 4)
    h, w = on.shape
    grown = np.any([np.roll(np.roll(on, dy, 0), dx, 1) for dy in range(-2, 3) for dx in range(-2, 3) if abs(dx) + abs(dy) <= 3], axis=0)
    out = np.zeros((h, w, 4), np.uint8)
    out[grown | np.roll(grown, 2, 0)] = [*hexed(OUTLINE), 255]
    out[on] = [*hexed("#fff8e4"), 255]
    out[on & (np.arange(h)[:, None] >= 4 + scale * HIGH * 0.62)] = [*hexed("#f8cc6c"), 255]
    return out


KEYCAP = """
.wwwwwwwwwww.
wwwwwwwwwwwww
wwwwwwwwwwwww
wwwwwwwwwwwww
wwwwwwwwwwwww
wwwwwwwwwwwww
wwwwwwwwwwwww
wwwwwwwwwwwww
wwwwwwwwwwwww
gwwwwwwwwwwwg
ggggggggggggg
.ggggggggggg.
"""
POINT = """
..ii..
.iiii.
iiiiii
..ii..
..ii..
..ii..
"""


def keycap(label=None, quarter=0):
    canvas = blank(15, 14)
    paint(canvas, KEYCAP, 1, 1, {"w": "#fff8e8", "g": "#c8b4a4"})
    if label:
        ink = blank(width(label), HIGH)
        write(ink, label, 0, 0, "#4c4464")
        ys = [y for y, row in enumerate(ink) if any(row)]
        for y in ys:
            for x, c in enumerate(ink[y]):
                if c:
                    canvas[y - ys[0] + 1 + (10 - len(ys)) // 2][x + (15 - len(ink[0])) // 2] = c
    else:
        art = [list(r) for r in POINT.strip("\n").split("\n")]
        for _ in range(quarter):
            art = [list(r) for r in zip(*art[::-1])]
        paint(canvas, "\n".join("".join(r) for r in art), 5, 3, {"i": "#4c4464"})
    outline(canvas)
    return canvas


def tile():
    """첫 판의 안내에 쓰는 풀밭 한 칸."""
    canvas = blank(38, 26)
    for y in range(26):
        for x in range(38):
            a, b = (abs(x + 0.5 - 19) / 18 + abs(y - deep + 0.5 - 10) / 9 for deep in (0, 4))
            canvas[y][x] = "#a4c08c" if a < 0.86 else "#c8d8a0" if a < 1 else ("#94705c" if x < 19 else "#70564c") if b < 1 else None
    outline(canvas)
    return canvas


def bubble():
    """양의 생각이 뜨는 말풍선. 가운데를 늘여 쓴다."""
    canvas = blank(18, 18)
    for y in range(1, 17):
        for x in range(1, 17):
            if min(x - 1, 16 - x) + min(y - 1, 16 - y) > 1:
                canvas[y][x] = "#fffcf4"
    outline(canvas)
    return canvas


def paper():
    """글이 놓이는 종이. 글쇠와 같은 크림색이고 아래에 두 도트의 두께가 있다."""
    canvas = blank(18, 20)
    for y in range(1, 19):
        for x in range(1, 17):
            if min(x - 1, 16 - x) + min(y - 1, 18 - y) > 0:
                canvas[y][x] = "#fff8e8" if y < 17 else "#c8b4a4"
    outline(canvas)
    return canvas


TAIL = """
wwwww
.www.
..w..
"""


def small(pack):
    pack.art("keys", [keycap(quarter=q) for q in range(4)] + [keycap("X"), keycap("R")])
    pack.art("tile", [tile()], at=(19, 10))
    pack.art("bubble", [bubble()])
    pack.art("paper", [paper()])
    tail = blank(7, 5)
    paint(tail, TAIL, 1, 0, {"w": "#fffcf4"})
    outline(tail)
    pack.art("tail", [tail], at=(3, 0))
    bits = {"petal": ("#fcc4d8", "#f898b8"), "leaf": ("#e88438", "#c04c34"), "snow": ("#ffffff", "#e8ecfc"), "fly": ("#fff4a0", "#b4d46c"), "dust": ("#fff8e8", "#dcd0b8"), "chip": ("#9cbc84", "#84a470")}
    shapes = ("aa.\naab\n.bb", ".aa\naab\nbb.", "aa\nbb")
    for name, (a, b) in bits.items():
        frames = []
        for art in ("aa\naa",) if name in ("snow", "fly", "dust") else shapes:
            canvas = blank(4, 4)
            paint(canvas, art, 0, 0, {"a": a, "b": b})
            frames.append(canvas)
        pack.art(name, frames, at=(1, 1))
    away = np.hypot(*(np.mgrid[0:10, 0:10] - 4.5))
    pack.art("glow", [np.dstack([np.full((10, 10, 3), hexed("#fff4a0"), np.uint8), np.where(away < 4.8, 56, 0).astype(np.uint8)])], at=(4, 4))
    pack.art("veil", [veil()], at=(0, 0))


def veil():
    """판과 판 사이를 덮고 지나가는 구름. 양쪽 가장자리가 부풀어 있다."""
    wide = W + 160
    ys, xs = np.mgrid[0:H, 0:wide] + 0.5
    out, puffs = np.zeros((H, wide, 4), np.uint8), []
    for k in range(8 * 11):
        i, j = k % 11, k // 11
        r = 26 + 14 * hash2(k, 7, 3)
        bulge = 34 * hash2(j, i, 4) * (i == 0) - 34 * hash2(j, i, 4) * (i == 10)
        puffs.append((r + bulge + (wide - 2 * r) * i / 10, H * (j - 0.3) / 6.6 + 14 * (hash2(k, 6, 3) - 0.5), r))
    for x, y, r in sorted(puffs, key=lambda p: p[1] + 14 * hash2(int(p[0]), 1, 2)):
        ball = (xs - x) ** 2 + (ys - y) ** 2 < r * r
        out[ball] = [*hexed("#ece4ec"), 255]
        out[ball & ((xs - x + r * 0.2) ** 2 + (ys - y + r * 0.26) ** 2 < r * r)] = [*hexed("#fcf8f4"), 255]
    return land.clean(out, 12)


def bleat(low=310, long=0.5):
    """매애. 떨리는 콧소리 하나면 양으로 들린다."""
    t = np.arange(int(long * sound.RATE)) / sound.RATE
    pitch = low * (1 + 0.10 * np.exp(-t * 9) - 0.10 * t / long + 0.022 * np.sin(2 * np.pi * 11 * t))
    phase = np.cumsum(pitch) / sound.RATE
    voice = sum(a * np.sin(2 * np.pi * n * phase) for n, a in ((1, 0.35), (2, 0.6), (3, 1.0), (4, 0.8), (5, 0.35), (7, 0.25)))
    return voice * (0.68 + 0.32 * np.sin(2 * np.pi * 11 * t + 1)) * np.minimum(t / 0.03, 1) * np.minimum((long - t) / 0.12, 1)


def noises(pack):
    tone, hiss, mix, note = sound.tone, sound.hiss, sound.mix, sound.note
    for name in ("step", "land", "munch", "blip"):
        pack.sound(name, sound.SOUNDS[name](), peak=0.4)
    pack.sound("bleat", bleat(), peak=0.34)
    pack.sound("huff", bleat(250, 0.24), peak=0.28)
    pack.sound("bump", mix((0, 0.8, tone((160, 110), 0.08, fall=35)), (0, 0.2, hiss(0.05, 300, 900, fall=50))), peak=0.35)
    pack.sound("slip", mix((0, 0.5, hiss(0.5, 2200, 5200, fall=5, rise=0.08)), (0, 0.4, tone((900, 1500), 0.4, "sine", fall=6, rise=0.05))), peak=0.25)
    pack.sound("undo", tone((420, 300), 0.1, "soft", fall=18), peak=0.3)
    pack.sound("home", mix((0, 0.6, tone(note("G5"), 0.4, "bell", fall=8)), (0.09, 0.6, tone(note("C6"), 0.5, "bell", fall=7))), peak=0.4)
    pack.sound("clear", mix(*[(0.13 * k, 0.6, tone(note(n), 0.7, "bell", fall=5)) for k, n in enumerate(("C5", "E5", "G5", "E5", "C6"))]), peak=0.5)
    pack.sound("veil", hiss(0.9, 300, 1400, fall=2.5, rise=0.35), peak=0.2)
    sound.TUNES["hill"] = dict(beat=0.29, melody="""
E5 2 G4 1 A4 2 G4 1 C5 3 - 3  D5 2 E5 1 D5 2 B4 1 A4 3 G4 3
E5 2 G4 1 A4 2 C5 1 D5 3 E5 3  G5 2 E5 1 D5 2 B4 1 C5 3 - 3
""", bass="C3 F3 C3 E3 G2 G2 D3 G2 C3 F2 G2 C3 G2 G2 C3 G2")
    pack.sound("hill", sound.tune("hill"), peak=0.42, loop=True)
    pack.sound("night", sound.tune("night"), peak=0.42, loop=True)


def main(out=HERE.parent / "sheep.html"):
    pack = Pack("양이 말을 안 듣습니다 · Sheep Do Not Listen", W, H)
    levels = [scenery(pack, k, level, seed=k + 1) for k, level in enumerate(LEVELS)]
    cover = scenery(pack, "T", COVER, seed=11)
    for time in LIGHTS:
        cast(pack, time)
    names = [heading(TITLE["ko"]), heading(TITLE["en"])]
    pack.art("title", names)
    for frame, image in zip(pack.sheets["title"]["frames"], names):
        frame[1] -= image.shape[1] // 2
    small(pack)
    noises(pack)
    size = pack.save(out, "sheep/rules.js", "sheep/screen.js", words=WORDS, data={"levels": levels, "cover": cover, "C": C, "high": land.HIGH})
    print(f"{out}: {size / 1e6:.1f}MB")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
