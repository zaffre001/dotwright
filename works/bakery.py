"""새벽 네 시, 동네 빵집만 먼저 일어나 빵을 굽는다. 지붕을 걷고 앞의 두 벽을 무릎 높이로 잘라 속을 보인다. 이 저장소만 읽은 새 에이전트가 그렸다."""
from dotwright import *
from dotwright.brief import Brief
from dotwright.stamp import still

W, H = 216, 188
LOOP = Loop(seconds=4, fps=10)
BRIEF = Brief(
    sentence="새벽 네 시, 온 동네가 자는데 빵집만 먼저 일어나 빵을 굽는다.",
    keep=("가마에서 빵을 꺼내는 제빵사", "이 집에서만 새어 나오는 불빛", "네 시를 가리키는 벽시계"),
    drop={"지붕과 앞벽": "속이 보여야 한다. 벽은 무릎 높이만 남겼다", "간판과 차양": "빵과 가마가 이미 빵집이라고 말한다",
          "손님과 진열장": "아직 문 열기 전이다", "가로등": "불빛은 이 집에만 있어야 한다"},
    push="가마를 사람 키보다 크게, 아가리를 몸 하나가 들어갈 만큼 넓게",
    size=(W, H), colors=63,
    light="가마와 벽등이 가게 안만 데우고, 문으로 새어 나온 만큼만 길이 밝다. 동네는 남색으로 가라앉는다.",
)
V = Iso(36, 122)
SW, SD, SH = 84, 60, 38  # 가게의 폭, 깊이, 벽 높이
LOW = 8                  # 잘라 낸 앞벽의 높이

C = {"h": "#fff6e4", "H": "#e0c4b0", "s": "#f8c498", "p": "#ec8c70", "n": "#7c4434", "e": "#2a1c30", "r": "#d84c40",
     "b": "#6c90ac", "B": "#4c6c90", "a": "#fff0d8", "A": "#e0c4b0", "t": "#4c4464", "k": "#7c4434", "g": "#e89c48", "G": "#b86430"}
PUSH = """
...hhhhhh.........
.hhhhhhhhhh.......
hhhhhhhhhhhh......
hhhhhhhhhhhhh.....
hhhhHhhhhHhhh.....
.hhhHhhhhHhh......
..hhhhhhhhhh......
..HHHHHHHHHH......
.nnssssssssss.....
.nnssssssssss.....
.nnssssessess.....
.nsssssessess.....
..sppssssss.......
...ssssssss.......
..rrrrrrr.........
.bbbbbbaaa........
.bbbbbbbaaa.......
bbbbbbbbbbbbbbss..
bbbBBBBBBBBBBBss..
bbbbbbaaaaa.......
.bbbbaaaaaa.......
.bbbbaaaaaa.......
..bbbaaaaaa.......
..tttt.tttt.......
.tttt...ttt.......
.kkkk...kkkk......
"""
LOAF = """
...gggggg...
.ggyygyyggg.
ggyggyggygg.
gggggggggggg
gggggggggggg
GGggggggggGG
.GGGGGGGGGG.
"""
LONG = """
............ggg.
.........gggyggg
......gggyygggGG
...gggyygggGGG..
.ggyygggGGG.....
ggggGGGG........
.GGG............
"""
BREAD = {"g": "#e89c48", "y": "#ffd480", "G": "#b05c30"}
GLASS = """
nnnnffnnnn
nnnnffnnnn
nnnnffnnnn
nnnnffnnnn
nnnnffnnnn
nnnnffnnnn
nnnnffnnnn
nnnnffnnnn
ffffffffff
ffffffffff
"""


def dial(y, z, radius):
    """왼쪽 안벽에 걸린 둥근 판. 벽을 따라 기운다."""
    return V.face(*ring(0, y, z, radius, on="side"))


def arch(half, sill, spring, rise):
    """가마 앞면에 난 홍예. half는 반폭, spring은 곧은 옆선이 끝나는 높이다. 벽 위의 점을 이어서 그려야 윗선이 톱니가 되지 않는다."""
    return V.face((28 - half, 40, sill), (28 + half, 40, sill), *ring(28, 40, spring, half, rise, "front", 0, 180))


def house(r, put, x, y, w, d, h, rise):
    """자는 이웃집. 불 꺼진 창만 있다."""
    put(V.wall(x, y, w, h), "#8c94b0")
    put(V.side(x + w, y, d, h), "#8c94b0")
    front, back, _, right = gable(x, y, h, w, d, rise, 4)
    put(V.face(*back), "#7080b0")
    put(V.face(*right), "#8c94b0")
    put(V.face(*front), "#7080b0")
    put(V.line(front[1], front[2]), "#90a0d0", keep=True)
    glass = still(GLASS, {"f": "#b8c0d8", "n": "#505878"}, edge=False)
    for a in range(10, w - 12, 24):
        V.hang(r, glass, x + a, y, 13)
    for a in range(10, d - 12, 24):
        V.hang(r, glass, x + w, y + a, 13, wall="right")


def build(clock):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#1c2244"), (1, "#1c2244"))), rays=Rays(V, sun=None, bulbs=(Bulb(28, 34, 14, "#ffac68", 78, 1.3), Bulb(46, 26, 34, "#ffc880", 84, 0.95)), shade="#8088d0", dim=0.16,
                 solids=[(-4, -4, 0, SW + 8, 4, 60), (SW, 22, 0, 4, SD - 18, 60), (SW, -4, 0, 4, 10, 60)]))  # 그림에서 잘라 낸 앞벽도 빛은 막는다
    r = scene.layer("shop")
    put = lambda shape, color, **o: r.paint(shape, matte(color), plane=True, **o)
    glowing = lambda shape, color, **o: r.paint(shape, paper(color), plane=True, **o)
    box = lambda x, y, z, w, d, h, color: V.box(r, x, y, z, w, d, h, color)
    set_ = lambda art, x, y, z: r.stamp(still(art, BREAD), *V.at(x, y, z))

    # 자는 동네
    put(V.lay(rect(0, 0, W, H)), "#707c98")
    house(r, put, -86, 10, 56, 56, 34, 20)
    house(r, put, 12, 92, 70, 50, 34, 20)
    put(V.floor(-14, -18, SW + 32, SD + 32), "#a0a0b0")
    # 안쪽 두 벽과 바닥
    floor = V.floor(0, 0, SW, SD)
    put(floor, "#d09060")
    box(-4, 0, 0, 4, SD + 4, SH, "#f0d8b8")
    box(0, SD, 0, SW + 4, 4, SH, "#f0d8b8")
    put(dial(17, 25, 9.5), "#6c3c30")
    put(dial(17, 25, 7.5), "#fff0d8")
    # 벽이 오른쪽으로 들려 있어 네 시를 곧이곧대로 그으면 세 시로 보인다. 짧은바늘을 더 숙인다
    put(V.line((0, 17, 31), (0, 17, 25), (0, 21, 21)), "#2a1c30", keep=True)

    # 가마와 굴뚝
    box(8, 40, 0, 40, 20, 36, "#c87058")
    put(arch(18, 5, 14, 18), "#e0a070")
    glowing(arch(14, 8, 14, 14), "#c84c2c")
    glowing(arch(10, 8, 12, 11), "#ff9c3c")
    glowing(arch(14, 8, 9, 5), "#ffe08c")
    box(22, 46, 36, 12, 12, 34, "#c87058")
    cx, cy = V.at(28, 52, 68)
    wisp(r, cx, cy, 38, color="#8c88a8", thick=7, sway=4, wave=24, times=1)

    # 구워 낸 빵을 식히는 탁자
    box(56, 26, 0, 22, 30, 12, "#d89868")
    for art, x, y in ((LOAF, 69, 53), (LONG, 64, 40), (LOAF, 75, 30)):
        set_(art, x, y, 11)

    # 제빵사와 빵삽
    put(V.line((28, 14, 8), (28, 32, 8)), "#6c3c30", keep=True)
    put(V.line((28, 14, 9), (28, 32, 9)), "#ffe0a8", keep=True)
    put(V.floor(21, 28, 14, 14, 7), "#6c3c30", keep=True)
    put(V.floor(21, 28, 14, 14, 8), "#ffe0a8")
    set_(LOAF, 28, 34, 7)

    # 잘라 낸 앞벽. 문 자리는 비운다
    box(-4, -4, 0, SW + 8, 4, LOW, "#f0d8b8")
    box(SW, 22, 0, 4, SD - 18, LOW, "#f0d8b8")
    box(SW, -4, 0, 4, 10, LOW, "#f0d8b8")
    return scene


def act(stage):
    stage.stand(still(PUSH, C), 26, 10)
