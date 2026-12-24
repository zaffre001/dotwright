"""방 안을 들여다본 장면. 모든 자리는 (오른쪽, 안쪽, 위)로 적고 시점 하나가 도트로 옮긴다."""
import numpy as np
from dotwright import *
from dotwright.brief import Brief
import campers

W, H = 200, 120
LOOP = Loop(seconds=4, fps=10)
BRIEF = Brief(
    sentence="볕 드는 자리는 고양이가 먼저 맡았다.",
    keep=("바닥에 길게 누운 볕", "등을 보이고 앉은 고양이", "갠 이불"),
    drop={"벽지 무늬와 액자": "볕이 묻힌다", "소반과 귤": "주인공이 둘이 된다", "창밖 풍경": "고양이만 본다"},
    push="볕을 고양이보다 다섯 배 넓게, 창은 고양이 키의 여섯 배로",
    size=(W, H), colors=63,
    light="뒤창의 볕이 고양이 앞바닥에만 눕고, 나머지 방은 서늘하게 어둡다.",
)
ROOM = Perspective(cx=120, horizon=8, front=148, far=120)
LEFT, RIGHT, DEEP, HIGH = -30, 230, 120, 170
SUN = (0.35, -1, -1.3)
CAT = (88, 56)


PANES = [upright(24 + a * 49, DEEP, 46, 41, 34 + b * 44) for a in (0, 1) for b in (0, 1)]


def build(clock):
    rays = Rays(ROOM, toward=SUN, sun="#ffd890", power=2.1, windows=PANES, shade="#a4b0d0", dim=0.4, bounce=1.0, air=0.05)
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#5c7078"), (1, "#5c7078"))), rays=rays)
    r = scene.layer("room")
    put = lambda shape, color, **o: r.paint(shape, matte(color), plane=True, **o)

    for z, h, color in ((0, HIGH, "#c0ccb8"), (0, 9, "#7c5444")):
        put(ROOM.wall(LEFT, DEEP, RIGHT - LEFT, h, z), color)
        put(ROOM.side(LEFT, 0, DEEP, h, z), color)
        put(ROOM.side(RIGHT, 0, DEEP, h, z), color)
    put(ROOM.floor(LEFT, 0, RIGHT - LEFT, DEEP), "#d49c68")
    for (a, b, *_), _, k in boards(((LEFT, 0, 0), (RIGHT, 0, 0), (RIGHT, DEEP, 0), (LEFT, DEEP, 0)), 9, 1, seed=3):
        if k:
            put(ROOM.line(a, (a[0], DEEP, 0)), "#b88050", keep=True)

    # 미닫이문. 종이가 볕을 받아 조금 밝다
    put(ROOM.side(LEFT, 30, 62, 112), "#7c5444")
    for y, d in ((33, 26), (63, 26)):
        put(ROOM.side(LEFT, y, d, 101, 7), "#ece4c4")
        for row in (1, 2, 3):
            put(ROOM.line((LEFT, y, 7 + row * 25), (LEFT, y + d, 7 + row * 25)), "#7c5444", keep=True)
        put(ROOM.line((LEFT, y + d / 2, 7), (LEFT, y + d / 2, 107)), "#7c5444", keep=True)

    x, w, z, h = 24, 96, 34, 86
    put(ROOM.wall(x - 7, DEEP, w + 14, h + 14, z - 7), "#7c5444")
    put(ROOM.wall(x - 11, DEEP, w + 22, 6, z - 11), "#94644c")
    for quad in PANES:
        r.paint(ROOM.face(*quad), paper("#fff4d0"))

    # 반닫이. 앞판의 위쪽 반이 열린다
    bx, by, bw, bd, bh = 146, 82, 72, 36, 44
    ROOM.box(r, bx, by, 5, bw, bd, bh, "#a45844")
    for leg in (bx, bx + bw - 7):
        put(ROOM.wall(leg, by, 7, 6), "#84403c")
    put(ROOM.wall(bx, by, bw, 2, 28), "#84403c")
    for px, pz, pw, ph in ((bx + 12, 22, 5, 14), (bx + bw - 17, 22, 5, 14), (bx + bw / 2 - 4, 25, 9, 11)):
        put(ROOM.wall(px, by, pw, ph, pz), "#e8b860")
    # 갠 이불. 앞은 접힌 자리라 둥글다
    for k, (top, front, fold, a, b) in enumerate((("#70a8b8", "#70a8b8", "#4c7c94", 3, 68), ("#fff6e0", "#fff6e0", "#d8c0a0", 5, 65), ("#f07468", "#f07468", "#c04c54", 2, 66))):
        base = bh + 5 + 13 * k
        (x0, y0), (x1, y1), (_, y2) = ROOM.at(bx + a, by + 3, base), ROOM.at(bx + b, by + 3, base + 13), ROOM.at(bx, by + 30, base + 13)
        put(limb(x0 + 4, y2 + 4, x1 - 5, y2 + 4, 4, 4) | limb(x0 + 4, y1 + 3, x1 - 4, y1 + 3, 4, 4), top)
        put(limb(x0 + 4, y0 - 4, x1 - 4, y0 - 4, 4, 4), front)
        put(rect(int(x0) + 3, int(y0) - 4, int(x1 - x0) - 5, 1), fold)
    return scene


def act(stage):
    stage.stand(campers.pose("cat"), *CAT)
