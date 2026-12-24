"""방의 첫 화면. 베껴서 BRIEF부터 고친다. 자리는 (오른쪽, 안쪽, 위)로 적는다.

    python -m dotwright draw room.py --out out --time 0
"""
from dotwright import *
from dotwright.brief import Brief

W, H = 160, 100
LOOP = Loop(seconds=4, fps=10)
BRIEF = Brief(
    sentence="다 떠나고 의자 하나만 남았다.",
    keep=("의자 하나", "바닥에 누운 창의 빛"),
    drop={"다른 가구": "하나만 남아야 한다", "창밖": "의자만 본다"},
    push="방을 의자의 열 배로 넓게",
    size=(W, H), colors=63,
    light="뒤창의 볕이 의자 앞 바닥에만 떨어지고, 벽과 구석은 푸르게 어둡다.",
)
ROOM = Perspective(cx=96, horizon=6, front=124, far=110)  # cx는 한가운데(80)를 비켜 놓았다
LEFT, RIGHT, DEEP, HIGH = -24, 184, 110, 150  # HIGH는 front - horizon + horizon / ROOM.scale(DEEP)보다 커야 천장이 비지 않는다
PANES = [upright(20 + a * 23, DEEP, 21, 56, 44) for a in (0, 1)]  # 유리 한 장마다 하나. 사이가 창살의 그림자가 된다


def build(clock):
    rays = Rays(ROOM, toward=(0.45, -1, -1.15), sun="#ffdc98", power=2.2, windows=PANES, shade="#98a4d0", dim=0.34, bounce=1.4, air=0.05)
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#4c5468"), (1, "#4c5468"))), rays=rays)
    layer = scene.layer("room")
    put = lambda shape, color, **o: layer.paint(shape, matte(color), plane=True, **o)  # 흰 빛 아래의 색. 밝고 어두운 색은 빛이 정한다

    # 먼 것부터. 나중에 칠한 것이 앞에 온다
    put(ROOM.wall(LEFT, DEEP, RIGHT - LEFT, HIGH), "#dcdcd0")
    put(ROOM.side(LEFT, 0, DEEP, HIGH), "#dcdcd0")
    put(ROOM.side(RIGHT, 0, DEEP, HIGH), "#dcdcd0")
    put(ROOM.floor(LEFT, 0, RIGHT - LEFT, DEEP), "#b89480")

    # 창. 유리는 스스로 밝으므로 paper로 칠한다
    around = lambda z, h: [((x, a, z), (y, b, z), (y, b, z + h), (x, a, z + h)) for x, a, y, b in ((LEFT, 0, LEFT, DEEP), (LEFT, DEEP, RIGHT, DEEP), (RIGHT, DEEP, RIGHT, 0))]
    for quad, n in zip(around(0, 48), (5, 9, 5)):
        ROOM.panels(layer, quad, n, "#6c8494")                                          # 판자벽. 틈과 모서리 빛까지 그린다
    for quad in around(48, 5) + around(0, 7):
        ROOM.rail(layer, quad, "#8c7464")                                               # 허리띠와 걸레받이
    ROOM.rail(layer, upright(16, DEEP, 52, 64, 40), "#8c7464")                          # 창틀
    for quad in PANES:
        layer.paint(ROOM.face(*quad), paper("#fff4d0"))

    # 의자. box로 지으면 볕을 가려 그림자가 저절로 진다
    x, y, wood = 78, 46, "#c88058"
    for a, b, h in ((0, 15, 44), (15, 15, 44), (0, 0, 18), (15, 0, 18)):
        ROOM.box(layer, x + a, y + b, 0, 3, 3, h, wood)
    ROOM.box(layer, x, y + 15, 34, 18, 3, 9, wood)
    ROOM.box(layer, x - 1, y - 1, 18, 20, 19, 4, wood)
    return scene
