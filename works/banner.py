"""저장소를 공유할 때 뜨는 배너. 이름을 도트로 쌓아 놓고, 장인이 곰을 딛고 서서 마지막 도트를 끼운다.

    python -m dotwright draw banner.py --time 0 --scale 5
"""
import numpy as np

from beasts import beast
from dotwright import *
from dotwright.brief import Brief
from dotwright.letters import width, write
from dotwright.planes import lit_edge, treetops
from dotwright.stamp import OUTLINE, blank, outline, paint

W, H = 256, 128  # 다섯 배로 키우면 1280x640
LOOP = Loop(seconds=1, fps=1)
BRIEF = Brief(
    sentence="장인이 곰을 딛고 올라서서 이름의 마지막 도트를 끼운다. 곰은 할 말이 많지만 참는다.",
    keep=("큰 도트로 쌓은 이름과 비어 있는 한 칸", "높이 든 도트 하나", "발판이 된 곰"),
    drop={"사다리": "곰이 더 우습다", "식구들 줄 세우기": "마지막 도트가 묻힌다", "해와 새": "글이 놓일 하늘이다"},
    push="도트 하나가 사람 손보다 크다", size=(W, H), colors=63,
    light="맑은 아침. 왼쪽 위에서 고르게 밝고, 빛나는 것은 손에 든 도트뿐이다.",
)
flat_color = lambda color: Material(ramp(color, steps=1), base=0, unlit=True)
TILE, FLOOR = 4, 82
APART = 9  # 이름의 글자 아홉은 일부러 떨어져 있다
LETTERS = {
    "D": "####. #...# #...# #...# #...# #...# ####.", "O": ".###. #...# #...# #...# #...# #...# .###.", "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# #.#.# .#.#.", "R": "####. #...# #...# ####. #.#.. #..#. #...#", "I": "### .#. .#. .#. .#. .#. ###",
    "G": ".###. #...# #.... #.### #...# #...# .###.", "H": "#...# #...# #...# ##### #...# #...# #...#",
}
DOT = {"DOT": ("#f0ac70", "#fcc890", "#d08858"), "WRIGHT": ("#f4e8d4", "#fffaf0", "#d4c4b4")}  # 속, 빛 받은 모서리, 이음매
LINES = ("A PIXEL ART ENGINE AND AGENT SKILL", "NO IMAGE MODEL NEEDED")

WRIGHT = {
    "r": "#d05848", "R": "#9c3848", "h": "#7c4838", "s": "#ffdcc0", "b": "#f8a898", "e": OUTLINE,
    "c": "#f4ecdc", "C": "#c8bccc", "a": "#4c7c9c", "A": "#34587c", "p": "#6c5a70", "k": "#6c4434",
}
HEAD = """
....rrrrrrr....
..rrrrrrrrrrr..
.rrrrrrrrrrrrr.
.rrrrrrrrrrrrrR
rrrrrrrrrrrrrRR
.hhhsssshhhhhRR
.hsssssssshhhhR
.ssssssssshhhh.
.sesssesssshhh.
.sesssessssshh.
.bbssssbbssshh.
..sssssssssss..
...sssssssss...
"""
BODY = """
......cccccc...
......acccca...
......aaaaaacc.
......aaaaaacc.
......aaaaaacc.
.....aaaaaaaas.
.....aAAaaaaa..
.....aaaaaaaa..
......pp..pp...
......kk..kk...
"""
ARM = """
.ss........
sss........
.ccc.......
.cccc......
..cccccccc.
...cccccccc
....CCccccc
"""


def title():
    """이름과 비어 있는 한 칸의 자리. 도트 하나하나가 보이도록 저마다 모서리를 준다."""
    wide = sum(len(LETTERS[c].split()[0]) + 1 for c in "DOTWRIGHT") - 1
    out, x, gap = blank(wide * TILE + 2, 7 * TILE + 2), 0, None
    for word, tones in DOT.items():
        for c in word:
            rows = LETTERS[c].split()
            for j, row in enumerate(rows):
                for i, dot in enumerate(row):
                    if dot == "#":
                        gap = (1 + (x + i) * TILE, 1 + j * TILE)
                        if word == "WRIGHT" and x + i == wide - 1 and j == 0:
                            hole = gap
                            continue
                        tile(out, *gap, tones)
            x += len(rows[0]) + 1
    outline(out)
    return out, hole


def tile(out, x, y, tones):
    for j in range(TILE):
        for i in range(TILE):
            out[y + j][x + i] = tones[2] if TILE - 1 in (i, j) else tones[1] if 0 in (i, j) else tones[0]


def wright():
    out = blank(24, 25)
    paint(out, BODY, 7, 14, WRIGHT)
    paint(out, HEAD, 8, 1, WRIGHT)
    paint(out, ARM, 2, 10, WRIGHT)
    outline(out)
    return out


def build(clock):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#80a8b4"), (1, "#80a8b4"))), light=Light(key_intensity=0, occlusion=0, bloom=0))
    x = np.arange(W)
    far = scene.layer("clouds", depth=900)
    bank = below(np.full(W, 70.0), H)
    for k in range(W // 17 + 2):
        bank = bank | ellipse(k * 17 + 9 * hash2(k, 0, 6) - 6, 72 - 8 * hash2(k // 3, 1, 6), 13 + 7 * hash2(k, 2, 6), 9 + 9 * hash2(k, 3, 6))
    far.paint(bank, flat_color("#a0c0c4"))
    for cx, cy, balls in ((40, 34, ((-20, 4, 7), (-8, -2, 10), (7, -6, 13), (21, 1, 9), (32, 6, 5))), (150, 22, ((-13, 3, 6), (0, -2, 9), (13, 2, 7))), (214, 40, ((-22, 5, 6), (-9, 0, 9), (6, -4, 11), (20, 3, 7)))):
        puffs = [ellipse(cx + dx, cy + dy, r, r * 0.86) for dx, dy, r in balls]
        body = puffs[0]
        for one in puffs[1:]:
            body = body | one
        body = body & rect(0, 0, W, cy + 8)  # 밑은 평평하다
        far.paint(body, flat_color("#a0c0c4"))
        far.paint(body & body.moved(-2, -4), flat_color("#c0d4d0"))
    wood = scene.layer("woods", depth=300)
    wood.paint(below(treetops(W, 80, (58, 16), step=17, seed=12), H), flat_color("#6c948c"))
    wood.paint(lit_edge(wood.mask, 0), flat_color("#80a898"))
    s = scene.layer("play")
    s.paint(below(np.full(W, FLOOR - 4.0) + 1.5 * value_noise(x / 34, 0, 5), H), flat_color("#88a878"))
    near = below(np.full(W, FLOOR + 8.0) + 3 * value_noise(x / 30, 0, 9), H)
    for k, cx in enumerate((9, 47, 88, 131, 160, 204, 243)):  # 풀밭의 경계에 풀포기를 세운다
        y = FLOOR + 11
        for dx, tall in ((-4, 4), (-1, 7), (2, 5), (5, 3))[k % 2:]:
            near = near | polygon((cx + dx - 1, y), (cx + dx + (k % 3 - 1), y - tall), (cx + dx + 2, y))
    s.paint(near, flat_color("#587c68"))
    front = scene.layer("front", depth=-40)
    for balls in (((-2, 124, 13), (9, 130, 11), (20, 133, 8)), ((W + 1, 122, 14), (W - 11, 129, 11), (W - 22, 133, 8))):
        bush = ellipse(*balls[0][:2], balls[0][2], balls[0][2])
        for cx, cy, r in balls[1:]:
            bush = bush | ellipse(cx, cy, r, r)
        front.paint(bush, flat_color("#4c7064"))
        front.paint(bush & bush.moved(2, 3), flat_color("#3c5c58"))
    return scene


def act(stage):
    name, hole = title()
    left = 12
    middle = lambda art, x: x + len(art[0]) // 2
    stage.put(name, middle(name, left), FLOOR + 1, light=1, order=1)
    gx, gy = left + hole[0], FLOOR + 1 - len(name) + hole[1]
    bear, cat, hero = [row[::-1] for row in beast("bear")], beast("cat"), wright()
    stage.put(bear, gx + 11, FLOOR + 2, light=1, order=3)
    stage.put(hero, gx + 16, FLOOR + 2 - 13, light=1, order=4)
    one = blank(TILE + 2, TILE + 2)
    tile(one, 1, 1, ("#ffd860", "#fff4b8", "#e8a840"))
    outline(one)
    stage.put(one, gx + 7, gy + 2, light=1, order=5)
    stage.put(cat, left + 59, FLOOR + 2 - len(name) + 1, light=1, order=2)
    for k, line in enumerate(LINES):
        text = blank(width(line), 13)
        write(text, line, 0, 0, "#f4ecd8")
        stage.put(text, W // 2, FLOOR + 25 + 14 * k, light=1, order=9)
