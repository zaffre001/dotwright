"""그림체를 저장하고 새 그림을 견주는 일."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from dotwright import house, png
from dotwright.stamp import blank, outline, paint, pixels

COLORS = {"h": "#3c62b4", "s": "#ffdcc0", "e": "#2a1c30", "r": "#c43c48", "p": "#4c4468", "w": "#f4f0e8"}
KID = """
....hhhhhh....
..hhhhhhhhhh..
.hhhhhhhhhhhh.
.hhhhhhhhhhhh.
.hhssssssssh..
.hsssssssssh..
.hssesssesss..
..ssesssesss..
..sssssssss...
...sssssss....
...rrrrrrr....
..rrrrrrrrr...
..rrrrrrrrr...
..rrrrrrrrr...
...ppp.ppp....
...ppp.ppp....
"""
TALL_HAT = "...wwwwwwww...\n" * 3


def drawn(art, **colors):
    lines = art.strip("\n").split("\n")
    canvas = blank(max(map(len, lines)) + 2, len(lines) + 2)
    paint(canvas, art, 1, 1, {**COLORS, **colors})
    outline(canvas)
    return house.cut(pixels(canvas))


class StyleTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.folder = Path(self.home.name) / "styles" / "kid"
        self.data = house.add(self.folder, {"blue": drawn(KID), "green": drawn(KID, h="#3c8c5c", r="#e8b048")})

    def test_the_same_style_passes_with_other_colors(self):
        self.assertEqual(house.check(drawn(KID, h="#8c5a40", r="#6c4c94"), self.data), [])

    def test_a_tall_hat_is_not_a_new_style(self):
        self.assertEqual(house.check(drawn(TALL_HAT + KID.strip("\n")), self.data), [])

    def test_long_legs_are_caught(self):
        self.assertTrue(any("턱에서 발끝까지" in line for line in house.check(drawn(KID.rstrip("\n") + "\n...ppp.ppp...." * 6), self.data)))

    def test_eyes_and_line_are_part_of_the_style(self):
        faceless = drawn(KID.replace("e", "s"))
        self.assertTrue(any("눈을 찾지 못했습니다" in line for line in house.check(faceless, self.data)))
        bare = drawn(KID)
        bare[..., :3][(bare[..., :3] == tuple(bytes.fromhex("2a1c30"))).all(-1)] = (60, 98, 180)
        self.assertTrue(any("테두리" in line for line in house.check(bare, self.data)))

    def test_words_survive_a_new_sample(self):
        data = {**self.data, "title": "꼬마", "do": ["크게"], "never": ["코"], "say": "작다"}
        (self.folder / "style.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        again = house.add(self.folder, {"red": drawn(KID, h="#c43c48")})
        self.assertEqual((again["title"], again["do"], len(again["kinds"]["사람"]["samples"])), ("꼬마", ["크게"], 3))
        self.assertEqual(house.blanks(again), [])

    def test_few_colors_are_locked(self):
        four = {"h": "#486c48", "s": "#dce498", "e": "#1c3028", "r": "#90ac58", "p": "#486c48"}
        folder, made = self.folder.parent / "four", []
        for swap in ({}, {"r": "#486c48", "p": "#90ac58"}):
            canvas = blank(16, 18)
            paint(canvas, KID, 1, 1, {**COLORS, **four, **swap})
            outline(canvas, "#1c3028")
            made.append(house.cut(pixels(canvas)))
        data = house.add(folder, dict(zip("ab", made)))
        self.assertEqual(len(data["locked"]), 4)
        self.assertTrue(any("정해진 색" in line for line in house.check(drawn(KID), data)))

    def test_an_enlarged_picture_is_read_at_its_own_size(self):
        big = np.repeat(np.repeat(np.pad(drawn(KID), ((2, 2), (2, 2), (0, 0))), 6, 0), 6, 1)
        self.assertEqual(house.cut(big).shape, drawn(KID).shape)

    def test_the_order_carries_words_and_numbers(self):
        folder = house.find("tall")
        text = house.order(house.load(folder), folder, "소방관")
        for word in ("소방관", "테두리 선", "31도트", 'STYLE = "tall"'):
            self.assertIn(word, text)

    def test_shipped_styles_are_whole_and_pass_themselves(self):
        for name in ("little", "pocket", "tall"):
            folder = house.BUILT_IN / name
            data = house.load(folder)
            self.assertEqual(house.blanks(data), [])
            for sample, kind, image in house.samples(folder):
                self.assertEqual(house.check(image, data, kind), [], (name, sample))


if __name__ == "__main__":
    unittest.main()
