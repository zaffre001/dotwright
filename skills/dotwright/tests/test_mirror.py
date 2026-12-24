import unittest

import numpy as np

from dotwright import *
from dotwright.look import bare, gaze
from dotwright.stage import Stage
from dotwright.render import panes
from dotwright.stamp import still

ROOM = Perspective(cx=60, horizon=30, front=90, far=80)
LEFT, RIGHT, DEEP, HIGH = 5, 115, 60, 120
QUAD = upright(30, DEEP, 70, 50, 40)
SKY = Sky(stops=((0, "#ff00ff"), (1, "#ff00ff")))
HEAD = """
...ssssssss...
..ssssssssss..
.ssssssssssss.
.ssssssssssss.
.sss..ss..sss.
.ssssssssssss.
.ssssssssssss.
..ssssssssss..
"""
SKIN = {"s": "#ffd2a8", "e": "#2a1c30"}


def head(*dots):
    rows = [list(row.replace(".ss.", "ssss")) for row in HEAD.strip("\n").split("\n")]
    rows[4] = list(".ssssssssssss.")
    for x, y in dots:
        rows[y][x] = "e"
    return still("\n".join(map("".join, rows)), SKIN)


def room(glass, extra=lambda layer, put: None, wall="#d0a080"):
    scene = Scene(120, 80, sky=SKY, rays=Rays(ROOM, sun=None, windows=(), dim=1.0))
    layer = scene.layer("room")
    put = lambda shape, color, **o: layer.paint(shape, matte(color), plane=True, **o)
    put(ROOM.wall(LEFT, DEEP, RIGHT - LEFT, HIGH), wall)
    put(ROOM.side(LEFT, 0, DEEP, HIGH), wall)
    put(ROOM.side(RIGHT, 0, DEEP, HIGH), wall)
    put(ROOM.floor(LEFT, 0, RIGHT - LEFT, DEEP), "#806050")
    if glass:
        put(glass.wall(LEFT, -50, RIGHT - LEFT, HIGH), "#5080c0")
        put(glass.floor(LEFT, -50, RIGHT - LEFT, DEEP + 50), "#806050")
    extra(layer, put)
    return scene, layer


class MirrorTests(unittest.TestCase):
    def setUp(self):
        self.glass = ROOM.mirror(*QUAD)

    def test_a_point_is_seen_where_the_mirror_folds_it(self):
        self.assertEqual(self.glass.at(50, 20, 30), ROOM.at(50, 2 * DEEP - 20, 30))
        side = ROOM.mirror((RIGHT, 10, 20), (RIGHT, 50, 20), (RIGHT, 50, 80), (RIGHT, 10, 80))
        self.assertEqual(side.at(100, 30, 40), ROOM.at(2 * RIGHT - 100, 30, 40))
        self.assertLess(self.glass.scale(20), ROOM.scale(20))

    def test_the_glass_remembers_the_real_place(self):
        _, layer = room(self.glass)
        ys, xs = np.nonzero(np.isfinite(layer.hit[..., 0]))
        self.assertGreater(len(ys), 300)
        np.testing.assert_allclose(layer.hit[ys, xs, 1], DEEP, atol=1e-3)
        blue = [(y, x) for y, x in zip(ys, xs) if layer.turned[y, x][1] > 0.5]  # 맞은편 벽은 안쪽을 본다
        self.assertTrue(blue)
        for y, x in blue[::40]:
            self.assertAlmostEqual(float(layer.spot[y, x][1]), -50, places=2)
            np.testing.assert_allclose(self.glass.at(*layer.spot[y, x]), (x + 0.5, y + 0.5), atol=0.02)

    def test_nothing_is_painted_outside_of_the_glass(self):
        plain, layer = room(None)[1].albedo.copy(), room(self.glass)[1]
        out = np.ones(plain.shape[:2], bool)
        g = self.glass.glass
        out[g.y:g.y + g.h, g.x:g.x + g.w] &= ~g.mask
        np.testing.assert_array_equal(layer.albedo[out], plain[out])

    def test_a_box_shows_its_back_and_shades_once(self):
        _, layer = room(self.glass)
        shown = self.glass.box(layer, 50, 10, 0, 20, 10, 50, "#a06040")
        self.assertIn("back", shown)
        self.assertNotIn("front", shown)
        self.assertEqual(layer.solids, [])

    def test_the_back_of_a_head_is_cut_by_the_glass_and_never_hides_the_person(self):
        def shoot(act):
            scene, _ = room(self.glass)
            result = render(scene)
            stage = Stage(result.image.copy(), scene, scene.clock, dusk=result.dusk, spot=result.spot)
            act(stage)
            return stage.finish(), np.isfinite(panes(scene)[..., 0]), result.image
        art = still("\n".join(["k" * 12] * 30), {"k": "#20c040"})
        image, glass, before = shoot(lambda s: s.reflect(self.glass, art, 60, 20, 20))
        changed = (image != before).any(-1)
        self.assertTrue(changed.any())
        self.assertFalse((changed & ~glass).any())
        tall = still("\n".join(["k" * 12] * 60), {"k": "#20c040"})
        image, glass, before = shoot(lambda s: s.stand(tall, 60, 20, contact=0))
        self.assertGreater(((image != before).any(-1) & glass).sum(), 100)

    def test_shine_only_touches_the_glass(self):
        _, layer = room(self.glass)
        before = layer.albedo.copy()
        self.glass.shine(layer, (0.3, 0.2))
        changed = (layer.albedo != before).any(-1)
        self.assertTrue(changed.any())
        self.assertFalse((changed & np.isnan(layer.hit[..., 0])).any())


    def test_the_reflected_head_is_as_high_as_the_real_one(self):
        scene, _ = room(self.glass)
        stage = Stage(np.zeros((80, 120, 3), np.uint8), scene, scene.clock)
        art = still("\n".join(["k" * 8] * 9), {"k": "#20c040"})
        stage.reflect(self.glass, art, 60, 20, tall=40)
        glass, small, foot, _ = stage.echoes[0]
        top = foot[2] + small.shape[0] / glass.scale(20)
        self.assertAlmostEqual(top, 40 / ROOM.scale(20))


class TogetherTests(unittest.TestCase):
    def test_two_people_keep_the_places_of_the_sheet(self):
        a = still("\n".join(["k" * 10] * 20), {"k": "#20c040"}, edge=False)
        b = still("\n".join(["r" * 6] * 8), {"r": "#e02020"}, edge=False)
        scene, _ = room(None)
        result = render(scene)
        stage = Stage(result.image.copy(), scene, scene.clock, dusk=result.dusk, spot=result.spot)
        stage.together([(a, 3, 5), (b, 11, 9)], 60, 20, contact=0)
        image = stage.finish().astype(int)
        green = (image[..., 1] > image[..., 0] + 60)
        red = (image[..., 0] > image[..., 1] + 90) & (image[..., 2] < 120)
        (gy, gx), (ry, rx) = (np.argwhere(m).min(0) for m in (green, red))
        self.assertEqual((rx - gx, ry - gy), (8, 4))
        self.assertEqual(red.sum(), 48)  # 뒤에 적은 것이 앞에 온다
        sx, sy = (int(v) for v in ROOM.at(60, 20))
        self.assertEqual(np.argwhere(green).max(0)[0], sy - 1)

    def test_a_poster_leans_with_the_side_wall(self):
        scene, layer = room(None)
        art = [["#ff0000"] * 6 + ["#0000ff"] * 6 for _ in range(12)]
        ROOM.poster(layer, art, (RIGHT, 50, 30), (RIGHT, 10, 30), (RIGHT, 10, 80), (RIGHT, 50, 80))
        red, blue = (layer.albedo[..., k] > 0.9 for k in (0, 2))
        self.assertGreater(red.sum(), 20)
        self.assertLess(np.nonzero(red)[1].max(), np.nonzero(blue)[1].min() + 1)
        self.assertGreater(blue.sum(), red.sum())  # 가까운 쪽이 크다
        np.testing.assert_allclose(layer.spot[red][:, 0], RIGHT, atol=1e-3)


class GazeTests(unittest.TestCase):
    box = (0, 0, 16, 10)

    def test_eyes_in_the_middle_look_at_us(self):
        front = head((5, 4), (5, 5), (9, 4), (9, 5))
        self.assertIn("정면", " ".join(gaze(front, self.box, (60, 6))))
        turned = head((8, 4), (8, 5), (11, 4), (11, 5))
        self.assertEqual(gaze(turned, self.box, (60, 6)), [])
        self.assertIn("왼쪽", " ".join(gaze(turned, self.box, (-60, 6))))

    def test_smiling_eyes_look_at_nothing(self):
        smile = head((7, 5), (8, 4), (9, 5), (10, 4), (11, 5))
        self.assertIn("감겨", " ".join(gaze(smile, self.box, (60, 6))))

    def test_looking_down_needs_low_eyes(self):
        high = head((5, 2), (9, 2))
        self.assertIn("내리고", " ".join(gaze(high, self.box, (8, 60))))


class BareTests(unittest.TestCase):
    def test_an_empty_side_wall_is_found_and_a_shelf_fills_it(self):
        empty = {name: part for name, _, part, _ in bare(room(None)[0])}
        self.assertGreater(empty["오른벽"], 0.4)

        def shelf(layer, put):
            put(ROOM.side(RIGHT, 10, 20, 50, 40), "#604030")
            put(ROOM.side(RIGHT, 36, 16, 30, 50), "#c0c0d0")
        full = {name: part for name, _, part, _ in bare(room(None, shelf)[0])}
        self.assertLess(full["오른벽"], empty["오른벽"] * 0.7)
        self.assertAlmostEqual(full["왼벽"], empty["왼벽"])


if __name__ == "__main__":
    unittest.main()
