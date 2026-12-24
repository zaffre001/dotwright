"""모서리를 앞에 두고 내려다본 옥탑. 벽에 붙는 것은 정면으로 찍어서 두 칸에 한 줄씩 밀어 붙인다."""
import numpy as np
from dotwright import *
from dotwright.brief import Brief
from dotwright.stamp import still

W, H = 208, 160
LOOP = Loop(seconds=4, fps=10)
BRIEF = Brief(
    sentence="방은 하나인데 빨래는 식구 수대로 널렸다.",
    keep=("크기가 다른 옷 넷", "불 켜진 작은 방", "방보다 넓은 옥상"),
    drop={"옆 건물과 거리": "이 집만 보면 된다", "안테나와 실외기": "빨래가 묻힌다", "사람": "옷이 식구를 대신한다"},
    push="아빠 셔츠를 방문만큼 크게, 아기 옷은 그 반의반으로",
    size=(W, H), colors=40,
)
ROOF = Iso(16, 104)
SIDE = 88  # 옥상 한 변
SUN = (-1, 0.2, -0.9)  # 오른쪽에서 지는 해. 오른쪽 벽이 밝고 앞 벽은 그늘이라 창불이 보인다
SHIRT = """
.......wwwbbwww.......
.....wwwwwbbwwwww.....
...wwwwwwwwbwwwwwww...
.wwwwwwwwwwwwwwwwwwww.
wwwwwwwwwwwbwwwwwwwwww
wwwwwwwwwwwwwwwwwwwwww
wwwwwbwwwwwbwwwwbwwwww
.wwww.wwwwwwwwww.wwww.
......wwwwwbwwww......
......wwwwwwwwww......
......wwwwwbwwww......
......wwwwwwwwww......
......wwwwwbwwww......
......wwwwwwwwww......
......wwwwwbwwww......
......wwwwwwwwww......
......wwwwwbwwww......
......wwwwwwwwww......
......bbwwwwwwbb......
"""
DRESS = """
...rr....rr...
...rrr..rrr...
...rrrrrrrr...
....rrrrrr....
....rrrrrr....
....yyyyyy....
....rrrrrr....
...rrrrrrrr...
...rrrRrrrr...
..rrrrRrrrrr..
..rrrRRrrRrr..
.rrrrRrrrRrrr.
.rrrrRrrrRRrr.
rrrrRRrrrrRrrr
RRRRRRRRRRRRRR
"""
STRIPES = """
...gg..gg...
.gggggggggg.
gggggggggggg
gg.wwwwww.gg
...wwwwww...
...gggggg...
...gggggg...
...wwwwww...
...wwwwww...
"""
# 이 크기의 옷은 벽을 따라 기울면 소매가 뭉개진다. 기울어도 그대로인 세로 모양(어깨끈과 두 다리)으로 읽히게 했다
BABY = """
yy....yy
yy....yy
yy....yy
yyy..yyy
yyyyyyyy
yyyyyyyy
yyyyyyyy
yyyyyyyy
yyy..yyy
www..www
www..www
"""
CLOTH = {"w": "#fff4e0", "b": "#d0b8b4", "r": "#d85048", "R": "#a83848", "y": "#ffd878", "g": "#3c8c90"}
LINE = ((SHIRT, 7), (DRESS, 34), (STRIPES, 54), (BABY, 72))
DOOR = """
ffffffffffffff
fddddddddddddf
fddddddddddddf
fdDDDDDDDDDDdf
fdDDDDDDDDDDdf
fddddddddddddf
fddddddddddddf
fddddddddddddf
fddddddddddddf
fddddddddddddf
fddddddddddkdf
fddddddddddkdf
fddddddddddddf
fddddddddddddf
fdDDDDDDDDDDdf
fdDDDDDDDDDDdf
fdDDDDDDDDDDdf
fdDDDDDDDDDDdf
fdDDDDDDDDDDdf
fdDDDDDDDDDDdf
fddddddddddddf
fddddddddddddf
fddddddddddddf
fddddddddddddf
"""
WINDOW = """
ffffffffffffff
fyyyyyffyyyyyf
fyyyyyffyyyyyf
fyyyyyffyyyyyf
fyyyyyffyyyyyf
fyyyyyffyyyyyf
fyyyyyffyyyyyf
fyyyyyffyyyyyf
fyyyyyffyyyyyf
ffffffffffffff
"""
FITTING = {"f": "#4a3044", "d": "#4c7888", "D": "#3c6074", "k": "#ffd878", "y": "#ffd878"}


def swing(canvas, push):
    """바람에 밀린 옷. 줄에 걸린 위쪽은 그대로이고 아래로 갈수록 옆으로 간다."""
    wide, high = len(canvas[0]) + 4, len(canvas)
    out = [[None] * wide for _ in range(high)]
    for y, row in enumerate(canvas):
        d = 2 + int(round(push * (y / high) ** 1.5))
        out[y][d:d + len(row)] = row
    return out


def build(clock):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#f0a47c"), (1, "#f0a47c"))), light=Light(key_intensity=0, occlusion=0, bloom=0))
    r = scene.layer("roof")
    put = lambda shape, color, **o: r.paint(shape, paper(color), plane=True, **o)
    box = lambda x, y, z, w, d, h, *colors: ROOF.box(r, x, y, z, w, d, h, colors)
    rim, wall, dark = "#f4cca0", "#d08c6c", "#84505c"
    x, y, w, d, h = 0, 44, 44, 44, 38  # 방
    at, tall = 68, 38  # 빨랫줄의 자리와 장대의 높이
    sag = lambda y: tall - 4 * np.sin(np.pi * np.clip((y - 2) / (SIDE - 4), 0, 1))

    # 나중에 칠한 것이 앞에 온다. 바닥, 그림자, 뒤쪽 난간의 순서다
    floor = ROOF.floor(0, 0, SIDE, SIDE)
    put(floor, "#5c9480")
    hung = []
    for k, (art, a) in enumerate(LINE):
        cloth = still(art, CLOTH)
        wide, high = len(cloth[0]), len(cloth)
        low = sag(a + wide / 2) - high + 2
        hung.append((cloth, a, low))
        put(ROOF.face(*cast(((at, a, low), (at, a + wide, low), (at, a + wide, low + high), (at, a, low + high)), SUN)) & floor, "#447468")
    put(ROOF.floor(x + 24, y - 12, 16, 10), "#b4b878")  # 창에서 새어 나온 빛
    box(-4, SIDE, 0, SIDE + 8, 4, 8, rim, dark, wall)
    box(-4, -4, 0, 4, SIDE + 8, 8, rim, dark, wall)

    box(x, y, 0, w, d, h, "#d0a088", "#94606c", "#ecc498")
    box(x - 2, y - 4, h, w + 6, d + 6, 4, "#b87468", "#6c4048", "#d08c6c")
    ROOF.hang(r, still(DOOR, FITTING, edge=False), x + 4, y, 0)
    ROOF.hang(r, still(WINDOW, FITTING, edge=False), x + 24, y, 13)

    box(8, 8, 0, 30, 22, 7, "#cc905c", "#6c4048", "#a86c50")  # 평상
    for (a, b, *_), _, k in boards(((8, 8, 7), (38, 8, 7), (38, 30, 7), (8, 30, 7)), 5, 1, uneven=0):
        if k:
            put(ROOF.line(a, (a[0], 30, 7)), "#9c6448", keep=True)

    # 빨랫줄은 장대 둘 사이에 처져 있고, 옷은 처진 그 자리에 걸린다
    for a in (SIDE - 2, 2):
        px, py = ROOF.at(at, a)
        put(rect(int(px), int(py) - tall - 2, 2, tall + 3), "#4a3044")
    put(ROOF.line(*((at, a, sag(a)) for a in range(2, SIDE, 4))), "#4a3044", keep=True)
    for k, (cloth, a, low) in reversed(list(enumerate(hung))):
        ROOF.hang(r, swing(cloth, 1.4 * clock.wave(1, k * 0.13)), at, a - 2, low, wall="right")

    # 앞쪽 난간과 건물
    box(-4, -4, -90, SIDE + 8, 4, 98, rim, dark, wall)
    box(SIDE, -4, -90, 4, SIDE + 8, 98, rim, dark, wall)
    return scene
