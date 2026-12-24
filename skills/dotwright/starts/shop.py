"""모서리를 앞에 두고 속을 들여다보는 건물의 첫 화면. 지붕과 앞의 두 벽을 걷었다. 베껴서 BRIEF부터 고친다.

    python -m dotwright draw shop.py --out out --time 0
"""
from dotwright import *
from dotwright.brief import Brief
from dotwright.stamp import still

W, H = 176, 136
LOOP = Loop(seconds=4, fps=10)
BRIEF = Brief(
    sentence="문은 닫았는데 불을 끄지 못하고 있다.",
    keep=("계산대에 내려앉은 불빛", "걷어 낸 벽 안의 빈 가게"),
    drop={"진열장과 물건": "비어 있어야 한다", "간판": "이름은 문장에 없다"},
    push="불빛을 계산대의 두 배로 넓게",
    size=(W, H), colors=48,
    light="매단 등 하나가 계산대와 안벽만 데우고, 길과 구석은 남색으로 가라앉는다.",
)
V = Iso(24, 80)  # x는 오른쪽 아래로, y는 오른쪽 위로 간다. (24, 80)은 왼쪽 모서리의 자리다. 크기는 모두 짝수로 적는다
WIDE, DEEP, HIGH, LOW = 72, 52, 40, 8
WINDOW = """
ffffffffffff
fnnnnffnnnnf
fnnnnffnnnnf
fnnnnffnnnnf
fnnnnffnnnnf
fnnnnffnnnnf
fnnnnffnnnnf
ffffffffffff
"""


LAMP = (40, 23, 34)
CUT = ((-4, -4, WIDE + 8, 4), (WIDE, 26, 4, DEEP - 22), (WIDE, -4, 4, 12))  # 앞의 두 벽 (x, y, 폭, 깊이). 문 자리는 비운다


def build(clock):
    rays = Rays(V, sun=None, bulbs=(Bulb(*LAMP, "#ffbc78", reach=84, strength=1.3),), shade="#8088d0", dim=0.17,
                solids=[(x, y, 0, w, d, HIGH) for x, y, w, d in CUT])  # 그림에서는 잘라 낸 벽도 빛은 막는다
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#20264a"), (1, "#20264a"))), rays=rays)
    layer = scene.layer("shop")
    put = lambda shape, color, **o: layer.paint(shape, matte(color), plane=True, **o)  # 흰 빛 아래의 색
    box = lambda x, y, z, w, d, h, color: V.box(layer, x, y, z, w, d, h, color)

    # 길, 바닥, 안쪽 두 벽
    put(V.lay(rect(0, 0, W, H)), "#8890a8")
    put(V.floor(0, 0, WIDE, DEEP), "#b88868")
    box(-4, 0, 0, 4, DEEP + 4, HIGH, "#ecd8c0")
    box(0, DEEP, 0, WIDE + 4, 4, HIGH, "#ecd8c0")
    # 안벽에 거는 것. 왼쪽 벽(x=0)은 right, 오른쪽 벽(y=DEEP)은 front다. 벽의 빛을 그대로 받는다
    glass = still(WINDOW, {"f": "#8c6858", "n": "#4c5480"}, edge=False)
    V.hang(layer, glass, 0, 18, 16, wall="right")
    V.hang(layer, glass, 44, DEEP, 16, wall="front")

    # 계산대와 매단 등. 켜진 것은 paper로 칠해 스스로 밝다
    box(26, 16, 0, 30, 14, 14, "#d0a080")
    x, y = V.at(*LAMP[:2], LAMP[2] + 8)
    layer.paint(rect(int(x), 0, 1, int(y) - 2), paper("#4c3c50"), keep=True)
    layer.paint(polygon((x - 2, y - 4), (x + 3, y - 4), (x + 8, y + 3), (x - 7, y + 3)), paper("#c85848"))
    layer.paint(rect(int(x) - 3, int(y) + 3, 7, 2), paper("#fff0b8"))

    # 앞의 두 벽은 무릎 높이만 남기고 맨 나중에 칠한다
    for x, y, w, d in CUT:
        box(x, y, 0, w, d, LOW, "#ecd8c0")
    return scene
