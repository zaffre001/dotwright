"""우산 쓴 달팽이. 스케치(snail.sketch.jpg)의 비율을 지키고 계단만 골랐다. 이 저장소의 스킬만 읽은 새 에이전트가 그렸다."""
from dotwright.brief import Brief
from dotwright.stamp import OUTLINE, blank, outline, paint

APART = 1  # 우산은 가는 대 하나로만 꽂혀 있다
SKETCH = dict(path="snail.sketch.jpg", dots=48, close=1.0, box=None)
BRIEF = Brief(
    sentence="달팽이가 제 집보다 큰 우산을 등에 꽂고 흐뭇하게 웃는다.",
    keep=("물결진 큰 우산", "한 바퀴 반 도는 집", "우산 밑으로 쑥 내민 까만 두 눈"),
    drop={"비와 땅": "그린 사람이 그리지 않았다", "우산살": "그린 사람이 그리지 않았다", "선의 떨림": "손이 한 일이라 고르게 잇는다"},
    push="우산이 달팽이 집보다 1.4배 넓다. 스케치의 과장을 그대로 둔다",
    size=(48, 47), colors=14,
)
COLORS = {"e": OUTLINE,
          "u": "#e8504c", "U": "#ff8468", "d": "#bc3848", "p": "#8c2c44",  # 우산, p는 속으로 비치는 대
          "w": "#a86840",  # 우산대
          "a": "#6c9cc0", "A": "#94c4d8", "h": "#5078a4", "s": "#3c5080",  # 집, s는 소용돌이
          "c": "#f4e4b0", "g": "#d8bc84"}  # 몸

CANOPY = """
............uuuuuuuuu.............
..........UUUuuuuuuuuuuu..........
........UUUUuuuuuuuuuuuuuu........
.......UUUuuuuuuuuuuuuuuuuud......
......UUUuuuuuuuuuuuuuuuuuudd.....
.....UUUuuuuuuuuuuuuuuuuuuuudd....
....UUUuuuuuuuuuuuuuuuuuuuuuddd...
...UUUuuuuuuuuuuuuuuuuuuuuuuuddd..
...UUuuuuuuuuuuupuuuuuuuuuuuuuddd.
..UUUuuuuuuuuuuupuuuuuuuuuuuuuddd.
..UUuuuuuuuuuuuupuuuuuuuuuuuuuuddd
.uuuuuuuddddduuuupudddduuuuuuddddd
.uuuuuud.....uuuupu....uuuuud...dd
dddddd........dddp.......ddd.....d
"""
SHELL = """
.........aaaaaaa........
.......AAAAaaaaaaa......
.....AAAAaaaaaaaaaaa....
....AAAaaaaaaaaaaaaaa...
...AAAaaaaaaaaaaaaaaaa..
..AAAaaaaassssssaaaaah..
.AAAaaaassaaaaaassaaahh.
.AAaaaasaaaaaaaaaasaahh.
.AAaaaasaaaaaaaaaaasahhh
AAaaaasaaaaaaaaaaaasahhh
AAaaaasaaaaaasaaaaasahhh
AAaaaasaaaaasaaaaaasahhh
aaaaaasaaaaasaaaaaasahhh
aaaaaasaaaaaasaaaasahhhh
.aaaaaasaaaaaassssaahhhh
.aaaaaasaaaaaaaaaahhhhh.
..aaaaaassaaaaaaahhhhhh.
...aaaaaaassaaahhhhhhh..
....aaaaaaaasshhhhhhh...
.....aaaahhhhhhhhhhh....
......hhhhhhhhhhhhhh....
"""
NECK = """
.....cccc.
....cccccc
....cccccc
....cccccg
....cccccg
....cccccg
....cccccg
....cccccg
....cecceg
....cceecg
....cccccg
....cccccg
....cccccg
...ccccccg
..cccccccg
.cccccccg.
"""
FOOT = """
.....cccccgggggggggggggggcccccccccccccccg
..ccccccccccccccccccccccccccccccccccccgg.
.cccccccccccccccccccccccccccccccccccgggg.
ccccccccccccccccccccccccccccccccccggggg..
....gggggggggggggggggggggggggggggggg.....
"""
STALKS = """
........
c......c
.c....c.
.c....c.
..c..c..
"""
EYE = "ee\nee"
POLE = [31] * 4 + [32] * 5 + [33] * 15  # 우산 밑(15줄)에서 등(38줄)까지. 스케치처럼 휜다


def draw():
    c = blank(49, 48)
    at = lambda art, x, y: paint(c, art, x + 1, y + 3, COLORS)
    at("w\nw", 28, -2)
    at(CANOPY, 13, 0)
    at(NECK, 33, 23)
    at(FOOT, 0, 39)
    at(SHELL, 5, 18)
    at(STALKS, 36, 18)
    at(EYE, 35, 16)
    at(EYE, 43, 16)
    outline(c)
    for y, x in enumerate(POLE, 15):  # 가는 대에는 테두리를 두르지 않는다. 두르면 세 배로 굵어져 목과 집에 붙는다
        at("w", x, y)
    return [c]
