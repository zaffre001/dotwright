"""위에서 본 지도의 첫 화면. 베껴서 BRIEF와 PLAN부터 고친다.

    python -m dotwright draw map.py --out out --time 0
"""
import numpy as np
from dotwright import *
from dotwright.brief import Brief

LOOP = Loop(seconds=4, fps=10)
# w 바다, s 모래밭, h 솟은 땅, p 솟은 땅 위의 길. 솟은 땅은 솟기 전의 자리로 적는다. 그림에서는 HIGH만큼 위로 올라간다
PLAN = """
wwwwwwwwww
wwwwwwwwww
wwwwwwwwww
wwwwwwwwww
wwwhhhhwww
wwhhhphhww
wwhhhphhhw
wwwhhphhww
wwsssssssw
wwwssswwww
"""
LAND = Field(PLAN, cell=16, wobble=4, seed=2)
W, H, HIGH = LAND.width, LAND.height, 28
MAP = Topdown(front=H)
BRIEF = Brief(
    sentence="이 섬에 먼저 다녀간 사람이 있다.",
    keep=("절벽 위의 깃발", "거기까지 난 길"),
    drop={"나무와 바위": "깃발이 묻힌다", "배": "이미 떠났다"},
    push="깃발을 섬 높이만큼 크게",
    size=(W, H), colors=40,
    light="왼쪽 뒤에서 든 아침 해가 섬을 비추고, 절벽의 그림자가 모래밭에 눕는다.",
)


def build(clock):
    high = LAND.relief({"hp": HIGH})
    rays = Rays(MAP, toward=(0.9, -0.5, -1), sun="#fff0c4", power=0.9, shade="#b0b8e4", dim=0.42, relief=high)
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#3c88a8"), (1, "#3c88a8"))), rays=rays)
    layer = scene.layer("ground")
    put = lambda shape, color, **o: layer.paint(shape, matte(color), plane=True, **o)
    flat = lambda shape, color, z=0, **o: put(MAP.lay(shape, z), color, **o)  # 글자로 만든 땅은 어느 높이에 누웠는지 알려 준다
    xs, ys = np.meshgrid(np.arange(W), np.arange(H))

    # 물은 뭍에서 멀수록 깊다. 깊은 색을 먼저 깔고 뭍을 부풀려 얕은 띠를 얹는다
    top, cliff = LAND.raised("hp", HIGH)
    beach = LAND.area("shp")
    flat(rect(0, 0, W, H), "#3c88b4")
    flat(rect(0, 0, W, H) & Shape(0, 0, fbm(xs / 60, ys / 34, 6, 2) > 0.52), "#3480ac")
    flat(beach.grown(14), "#4c9cc0")
    flat(beach.grown(8), "#6cc0cc")
    flat(beach.grown(3), "#e4f4ec")
    flat(LAND.area("s"), "#f0dca4")
    put(MAP.rise(cliff), "#b89c88")
    put(MAP.rise(cliff - cliff.moved(0, -5)), "#988078")  # 절벽 밑
    flat(top, "#a0c860", HIGH)
    flat(top - top.inner(5, 3, 2), "#8cbc58", HIGH)
    flat(top & Shape(0, 0, fbm(xs / 44, ys / 26, 3, 2) > 0.58), "#8cbc58", HIGH)
    flat(LAND.area("p", HIGH), "#ecd098", HIGH)

    # 길 끝의 계단과 깃발
    x, edge = 88, 32  # 가운데 x, 절벽 밑의 y. y는 그림의 아랫변에서 안쪽으로 센다
    for riser, tread in steps(x - 9, edge - 6, 18, 10, 0, HIGH, 5):
        put(MAP.face(*riser), "#c0a898")
        put(MAP.face(*tread), "#f4e4c4")
    fx, fy = MAP.at(x, 74, HIGH)
    ROLL = [int(round(1.4 * clock.wave(1, -k / 18) * k / 16)) for k in range(18)]
    layer.solids.append((x - 1, 73, HIGH, 2, 2, 40))
    layer.solids.append((x, 73, HIGH + 27, 18, 2, 12))
    layer.paint(rect(int(fx) - 1, int(fy) - 40, 2, 40), paper("#4a3044"))
    for k, down in enumerate(ROLL):
        layer.paint(rect(int(fx) + 1 + k, int(fy) - 39 + down, 1, 12), paper("#e8583c"), plane=True)
    return scene
