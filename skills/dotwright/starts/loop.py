"""움직이는 그림의 첫 화면. 베껴서 BRIEF부터 고친다. 멈춘 한 장(--time 0)이 마음에 든 뒤에 움직인다.

    python -m dotwright draw loop.py --out out --time 0      한 장
    python -m dotwright draw loop.py --out out               한 바퀴와, 여러 순간을 늘어놓은 loop.strip.png
"""
import numpy as np
from dotwright import *

W, H = 160, 90
LOOP = Loop(seconds=4, fps=10)
SHORE = 58  # 물가의 줄
STARTLE = 2.4  # 놀라는 때. 자세와 물결이 함께 쓴다
BRIEF = Brief(
    sentence="오리가 졸다가 제 물결에 놀란다.",
    keep=("고개를 묻은 오리", "번지는 물결"),
    drop={"갈대": "물결이 묻힌다", "구름": "하늘은 비워 둔다"},
    push="놀란 목을 두 배로 길게",
    size=(W, H), colors=60,
)
COLORS = {"w": "#fff4e0", "s": "#dcc8c0", "o": "#f09040", "e": OUTLINE}
BODY = """
...........ww.
.wwwwwwwwwwww.
wwwwwwwwwwwww.
wwwwssswwwww..
.wwwwwsssww...
..wwwwwwww....
"""
ASLEEP = """
.wwww.
wwwwww
wweeww
woowww
"""
AWAKE = """
.wwww.
wweeww
wweeww
oowwww
ooowww
..www.
..www.
..www.
"""
flat = lambda color: Material(ramp(color, steps=1), base=0, unlit=True)


def duck(state):
    canvas = blank(22, 20)
    paint(canvas, BODY, 5, 12, COLORS)
    paint(canvas, *((ASLEEP, 5, 10) if state == "asleep" else (AWAKE, 3, 5 if state == "awake" else 7)), COLORS)
    outline(canvas)
    return canvas


def build(clock):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#8878a8"), (0.6, "#f0b8a0"), (1, "#f0b8a0"))), light=Light(key_intensity=0, occlusion=0, bloom=0))
    x = np.arange(W)
    far = scene.layer("far", depth=300)
    far.paint(below(50 - 14 * smoothstep(100, 30, x) + 4 * value_noise(x / 20, 0, 3), SHORE), flat("#6c6490"))
    flock(far, 14, 4, "#584c78", crossings=0, x=112)                      # 뒤에서 천천히 맴도는 것
    water = scene.layer("water")
    lake = rect(0, SHORE, W, H - SHORE)
    water.paint(lake, flat("#7888b0"))
    water.set_mirror(lake, SHORE, strength=0.6)
    rings(water, 84, 74, "#f4d8d0", reach=34, born=STARTLE, life=1.3, within=lake)  # 놀란 때 한 번 번지는 물결
    return scene


def act(stage):
    # 버티는 자세는 길게, 놀라는 순간은 짧게
    state = stage.clock.pick((0, "asleep"), (STARTLE, "awake"), (STARTLE + 0.3, "look"), (STARTLE + 1.1, "asleep"))
    up = {"asleep": bob(stage.clock, 1, 2), "awake": -2, "look": 0}[state]
    stage.put(duck(state), 84, 76 + up, shadow=0, water=75)
