"""작은 검사 캐릭터. 도트를 글자로 하나씩 직접 찍는다. 실행하면 표정마다 PNG 한 장과, 모두 모아 8배로 키운 미리보기를 옆에 저장한다."""
import sys
from pathlib import Path

from dotwright.stamp import OUTLINE, outline, paint, save, side_by_side

COLORS = {
    "h": "#2b3a78", "H": "#4563b4", "i": "#7fa4e4",  # 머리카락: 그늘, 기본, 윤기
    "S": "#ffd9b8", "b": "#f79c8c",                  # 피부, 볼
    "e": OUTLINE,                                    # 눈
    "r": "#8e2436", "R": "#c93a44",                  # 외투
    "t": "#1f7a70", "T": "#3fb89a",                  # 목도리
    "g": "#f0b840", "p": "#3a3558",                  # 금장식, 바지
    "k": "#5a3426", "K": "#8a5636",                  # 가죽
    "c": "#8fa6bc", "C": "#dcebf4",                  # 칼날
}
HEAD = """
.......HH.......
....HHHHHHHH....
..HHHiiHHHHHH...
.HHHiiHHHHHHHh..
HHHiiHHHHHHHHHh.
.HHiHHHHHHHHHHh.
HHHHHHHHHHHHHHh.
HHHHHHHHHHHHHhh.
.HHHHHHSHHHHHHh.
HHhHHSSSHHSSHHh.
.hHSSSSSSSSSSHh.
hhHSSSSSSSSSSHh.
.hhSSSSSSSSSSh..
..SbbSSSSSSSbb..
...SSSSSSSSSS...
"""

# 입은 그리지 않고 표정은 눈으로만 낸다. 눈이 머리카락에 닿으면 표정이 가려진다.
EYES = {
    "normal": """
.........
.e.....e.
.e.....e.
""",
    "smile": """
.........
.e....e..
e.e..e.e.
""",
    "sleepy": """
.........
.........
.ee...ee.
""",
    "surprised": """
.ee...ee.
.ee...ee.
.ee...ee.
""",
}

BODY = """
...tTTTTTTt.....
..RRtTTTTtRR....
.RRrRRttRRrRRR..
.RRrRRgRRRr.RrSS
.rRrRRgRRRr...SS
.SSrkkgkkkr.....
...rRRRRRRr.....
..rRRRrRRRRr....
..ggggrggggg....
....pp..pp......
....KK..KK......
....kKK.kKK.....
"""

TAIL = """
......TT
....TTTt
..TTTTt.
.TTTtt..
TTtt....
t.......
"""

SWORD = """
.............C
............CC
...........CCc
..........CCc.
.........CCc..
........CCc...
.......CCc....
..g...CCc.....
..gg.CCc......
...ggCc.......
....gg........
.....gg.......
.g............
"""


def figure(mood="normal"):
    canvas = [[None] * 33 for _ in range(29)]
    paint(canvas, TAIL, 1, 15, COLORS)
    paint(canvas, SWORD, 18, 8, COLORS)
    paint(canvas, BODY, 6, 15, COLORS)
    paint(canvas, HEAD, 5, 1, COLORS)
    paint(canvas, EYES[mood], 9, 11, COLORS)
    outline(canvas)
    return canvas


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
    figures = {mood: figure(mood) for mood in EYES}
    for mood, canvas in figures.items():
        save(out / f"swordsman_{mood}.png", canvas)
    save(out / "swordsman@8x.png", side_by_side(list(figures.values())), 8)
