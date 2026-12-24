"""도트 그림과 게임 화면 읽기."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from dotwright import png, reference, style
from dotwright.stamp import blank, still

FFMPEG = shutil.which("ffmpeg")
COAT = {"y": "#f0c040", "Y": "#c08830", "s": "#ffdcc0", "e": "#2a1c30", "p": "#5868a0"}
MAN = """
..yyyyyy..
.yyyyyyyy.
.yssssssy.
.ysessesy.
.yssssssy.
..yyyyyy..
.yyyyyyyy.
yyyyyyyyyy
YYYYYYYYYY
..pp..pp..
..pp..pp..
"""


def screen():
    """벽돌과 풀밭 앞에 선 사람. 원래 도트로 (60, 80)."""
    a = np.zeros((60, 80, 4), np.uint8)
    a[..., 3] = 255
    a[:40, :, :3], a[40:, :, :3] = (150, 170, 200), (110, 160, 90)
    for y in range(4, 38, 6):
        a[y, (y * 5) % 40:(y * 5) % 40 + 24, :3] = (128, 148, 186)
    for x in range(3, 78, 9):
        a[44 + x % 7:46 + x % 7, x:x + 5, :3] = (84, 134, 76)
    for j, row in enumerate(still(MAN, COAT)):
        for i, c in enumerate(row):
            if c:
                a[36 + j, 30 + i, :3] = tuple(bytes.fromhex(c[1:]))
    return a


def grown(a, scale):
    return np.repeat(np.repeat(a, scale, 0), scale, 1)


class GridTests(unittest.TestCase):
    def test_finds_the_scale_and_returns_the_same_picture(self):
        for scale in (2, 3, 4, 7):
            small, found, sure = style.native(grown(screen(), scale))
            self.assertEqual((found, sure > 0.9), (scale, True))
            np.testing.assert_array_equal(small, screen())

    def test_an_offset_grid_is_found(self):
        small, found, _ = style.native(grown(screen(), 4)[3:, 2:])
        self.assertEqual(found, 4)

    def test_native_art_is_left_alone(self):
        small, found, _ = style.native(screen())
        self.assertEqual(found, 1)
        np.testing.assert_array_equal(small, screen())

    def test_a_flat_picture_does_not_break(self):
        flat = np.full((40, 40, 4), 255, np.uint8)
        self.assertEqual(style.native(flat)[1], 1)

    @unittest.skipUnless(FFMPEG, "ffmpeg가 없습니다")
    def test_survives_jpeg_and_uneven_scales(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            png.write(folder / "a.png", screen()[..., :3])
            for name, grow, scale in (("b.jpg", "320:240", 4), ("c.png", "296:222", 3.7)):
                subprocess.run([FFMPEG, "-v", "error", "-i", folder / "a.png", "-vf", f"scale={grow}:flags=neighbor", "-q:v", "3", folder / name], check=True)
                small, found, _ = style.native(reference.load(folder / name))
                self.assertAlmostEqual(found, scale, delta=0.05)
                self.assertEqual(small.shape[:2], (60, 80))
                self.assertLess((np.abs(small[..., :3].astype(int) - screen()[..., :3]).max(-1) > 40).mean(), 0.03)


class RuleTests(unittest.TestCase):
    BOX = (0.34, 0.55, 0.56, 0.85)

    def test_finds_the_person_inside_the_box(self):
        _, _, who, lines = style.study(screen(), self.BOX)
        real = np.zeros((60, 80), bool)
        for j, row in enumerate(still(MAN, COAT)):
            for i, c in enumerate(row):
                real[36 + j, 30 + i] = bool(c)
        self.assertGreater((who & real).sum() / (who | real).sum(), 0.85)
        self.assertIn("테두리 한 색 #2a1c30", "\n".join(lines))

    def test_tells_a_colored_outline_from_none(self):
        ground = np.zeros((20, 20, 4), np.uint8)
        ground[4:16, 4:16] = (230, 180, 90, 255)
        who = ground[..., 3] > 0
        self.assertEqual(style.border(ground, who)[0], "없음")
        ground[4, 4:16] = ground[15, 4:16] = (130, 80, 40, 255)
        ground[4:16, 4] = ground[4:16, 15] = (40, 90, 60, 255)
        self.assertEqual(style.border(ground, who)[0], "재질의 짙은 색")

    def test_groups_shades_of_one_material(self):
        names = np.array([[60, 90, 50], [90, 130, 70], [130, 180, 100], [200, 80, 60], [150, 50, 40]], np.uint8)
        groups = style.families(names, np.array([10, 20, 10, 8, 8]))
        self.assertEqual([len(c) for c, _ in groups], [3, 2])
        self.assertEqual(groups[0][0][0], "#3c5a32")  # 어두운 색부터

    def test_check_names_what_does_not_belong(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "screen.png"
            png.write(path, screen())
            self.assertEqual(style.check(still(MAN, COAT), path, self.BOX), [])
            loud = still(MAN, {**COAT, "y": "#ff00c0"}, edge=False)
            found = "\n".join(style.check(loud, path, self.BOX))
            self.assertIn("없는 색", found)
            self.assertIn("테두리가 다릅니다", found)
            fixed = style.into(loud, style.colors(path))
            self.assertNotIn("없는 색", "\n".join(style.check(fixed, path)))

    def test_blacks_split_by_compression_are_one_color(self):
        ground = np.zeros((20, 20, 4), np.uint8)
        ground[4:16, 4:16] = (230, 180, 90, 255)
        who = ground[..., 3] > 0
        for k, c in enumerate(((18, 19, 15), (24, 28, 25), (25, 28, 20), (34, 30, 28))):
            ground[4 + 3 * k:7 + 3 * k, (4, 15)] = (*c, 255)
            ground[(4, 15), 4 + 3 * k:7 + 3 * k] = (*c, 255)
        self.assertEqual(style.border(ground, who)[0], "한 색")

    def test_trace_uses_the_color_of_each_material(self):
        canvas = blank(8, 6)
        for x in range(2, 6):
            canvas[2][x], canvas[3][x] = "#f0c040", "#5868a0"
        lined = style.trace(canvas)
        self.assertNotEqual(lined[1][3], lined[4][3])
        self.assertLess(sum(bytes.fromhex(lined[1][3][1:])), sum(bytes.fromhex("f0c040")))
        self.assertIsNone(style.trace(canvas, light=(0, -1))[1][3])  # 위에서 빛이 오면 위에는 두르지 않는다
        self.assertIsNotNone(style.trace(canvas, light=(0, -1))[4][3])

    def test_place_puts_the_feet_on_the_spot(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "screen.png"
            png.write(path, screen())
            out = style.place([["#ff0000"] * 3] * 2, path, 10, 20)
            self.assertEqual({(int(y), int(x)) for y, x in zip(*np.nonzero((out == (255, 0, 0)).all(-1)))}, {(18, 9), (18, 10), (18, 11), (19, 9), (19, 10), (19, 11)})


class PaletteTests(unittest.TestCase):
    def test_a_scene_can_be_held_to_given_colors(self):
        from dotwright import Material, Scene, Sky, ramp, rect
        from dotwright.render import render
        colors = ("#203040", "#c08040", "#80a0c0")
        scene = Scene(32, 24, sky=Sky(stops=((0, "#88a8c8"), (1, "#7090b0"))), palette=colors)
        scene.layer("a").paint(rect(4, 12, 20, 12), Material(ramp("#b07838", steps=1), base=0, unlit=True))
        used = {"#" + bytes(c.tolist()).hex() for c in np.unique(render(scene).image.reshape(-1, 3), axis=0)}
        self.assertLessEqual(used, set(colors))
        self.assertEqual(len(used), 2)
