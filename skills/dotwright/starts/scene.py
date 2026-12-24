"""면의 첫 화면. 베껴서 BRIEF부터 고친다. 가장 중요한 색은 한 곳(창)에만 있다.

    python -m dotwright draw scene.py --out out --time 0
"""
import numpy as np
from dotwright import *
from dotwright.brief import Brief

W, H = 160, 90
LOOP = Loop(seconds=4, fps=10)
BRIEF = Brief(
    sentence="아직 한 집만 깨어 있다.",
    keep=("불 켜진 창 하나", "언덕의 윤곽"),
    drop={"별": "창이 묻힌다", "길과 울타리": "없어도 집이다"},
    push="언덕을 화면의 절반까지 크게",
    size=(W, H), colors=12,
)
flat_color = lambda color: Material(ramp(color, steps=1), base=0, unlit=True)  # 빛을 따지지 않고 이 색 그대로


def build(clock):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#34406c"), (1, "#34406c"))), light=Light(key_intensity=0, occlusion=0, bloom=0.3))
    x = np.arange(W)
    far = scene.layer("far", depth=300)
    far.paint(below(58 - 10 * smoothstep(20, 90, x) + 14 * smoothstep(90, 160, x) + 3 * value_noise(x / 26, 0, 2), H), flat_color("#2a3460"))
    s = scene.layer("play")
    hill = below(74 - 26 * smoothstep(150, 70, x) + 3 * value_noise(x / 18, 0, 4), H)
    s.paint(hill, flat_color("#1c2446"))
    s.paint(polygon((44, 40), (62, 40), (62, 54), (44, 54)), flat_color("#141a36"))
    s.paint(polygon((40, 41), (51, 30), (66, 41)), flat_color("#0e1228"))
    s.paint(rect(52, 44, 5, 5), flat_color("#ffd070"), glow=1.0)
    snow(scene.layer("front", depth=-40), 24, "#a8b4dc")
    return scene
