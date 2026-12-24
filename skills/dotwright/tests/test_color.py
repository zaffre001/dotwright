import unittest

import numpy as np

from dotwright import *
from dotwright.brief import hues as spread
from dotwright.color import to_linear, to_oklab
from dotwright.mold import DEEP, LIT, PLAIN, SHADE, inked, planes, shaded
from dotwright.render import develop
from dotwright.stamp import OUTLINE, pixels, still

ROOM = Perspective(cx=80, horizon=30, front=130, far=110)
QUAD = upright(0, 60, 160, 90)


def look(art):
    return to_oklab(to_linear(np.asarray(art)[..., :3] / 255.0))


def ball(size=24, color="#60a0a0"):
    ys, xs = np.mgrid[0:size, 0:size]
    on = np.hypot(xs - size / 2 + 0.5, ys - size / 2 + 0.5) < size / 2
    return still("\n".join("".join("c" if v else "." for v in row) for row in on), {"c": color})


def head():
    rows = [["s"] * 22 for _ in range(18)]
    for y, x in ((8, 9), (9, 9), (8, 14), (9, 14)):
        rows[y][x] = "e"
    return still("\n".join(map("".join, rows)), {"s": "#ffd2a8", "e": OUTLINE})


class PoolTests(unittest.TestCase):
    """볕이 닿은 바닥은 타일마다 갈라지지 않고 한 웅덩이로 보인다."""

    COLORS = "#dcc0a4", "#c8a898"

    def floor(self, sun, pool=True):
        rays = Rays(ROOM, toward=(0.3, 0.2, -2), sun="#ffe8bc", power=1.65, shade="#b0b4cc", dim=0.6) if sun else Rays(ROOM, sun=None, shade="#b0b4cc", dim=0.6)
        scene = Scene(160, 130, sky=Sky(stops=((0, "#ff00ff"), (1, "#ff00ff"))), rays=rays)
        layer = scene.layer("floor")
        ROOM.tiles(layer, rug(0, 0, 160, 60), 6, 3, self.COLORS)
        if not pool:
            layer.kin[:] = 0
        plate = develop(scene)["floor"]
        return to_oklab(plate.color[plate.mask])

    def width(self, lab):
        return np.linalg.norm(np.percentile(lab, 95, axis=0) - np.percentile(lab, 5, axis=0))

    def test_sunlit_tiles_gather(self):
        self.assertLess(self.width(self.floor(True)), self.width(self.floor(True, pool=False)) * 0.4)

    def test_tiles_in_the_shade_keep_their_two_colours(self):
        self.assertTrue(np.allclose(self.floor(False), self.floor(False, pool=False)))

    def test_what_is_painted_over_a_tile_keeps_its_own_colour(self):
        scene = Scene(160, 130, sky=Sky(stops=((0, "#ff00ff"), (1, "#ff00ff"))), rays=Rays(ROOM, sun="#ffe8bc"))
        layer = scene.layer("floor")
        ROOM.tiles(layer, rug(0, 0, 160, 60), 6, 3, self.COLORS)
        self.assertTrue(layer.kin.any())
        layer.paint(ROOM.face(*rug(0, 0, 160, 60)), matte("#4080c0"), plane=True)
        self.assertFalse(layer.kin.any())


class MoldTests(unittest.TestCase):
    def test_the_side_that_sees_the_light_is_bright(self):
        art = pixels(ball())
        level = planes(art, (-1, -0.4))
        mid = level.shape[0] // 2
        self.assertEqual(level[mid, 3], LIT)
        self.assertEqual(level[mid, -4] in (SHADE, DEEP), True)
        self.assertEqual(level[mid, mid], PLAIN)
        other = planes(art, (1, -0.4))
        self.assertEqual(other[mid, -4], LIT)

    def test_planes_are_few_and_have_no_crumbs(self):
        from dotwright.mold import _pieces
        level = planes(pixels(ball(30)), (-1, -1))
        for k in (LIT, SHADE, DEEP):
            self.assertTrue(all(len(run) >= 7 for run in _pieces(level == k)))

    def test_eyes_are_never_touched(self):
        art = pixels(head())
        level = planes(art, (-1, 0))
        eyes = [(9, 10), (10, 10), (9, 15), (10, 15)]
        for y, x in eyes:
            self.assertTrue((level[y - 2:y + 3, x - 2:x + 3] == PLAIN).all())
        self.assertTrue((level < 0).any())  # 눈에서 먼 뺨은 어두워진다
        out = shaded(art, (-1, 0))
        for y, x in eyes:
            self.assertLess(look(out)[y, x, 0], 0.3)

    def test_small_bits_on_a_cloth_do_not_tear_the_shade(self):
        rows = [["w"] * 26 for _ in range(26)]
        clean = planes(pixels(still("\n".join(map("".join, rows)), {"w": "#fff8f0"})), (-1, -0.5))
        for x in (17, 18, 19):
            rows[13][x] = "h"
        art = pixels(still("\n".join(map("".join, rows)), {"w": "#fff8f0", "h": "#804030"}))
        self.assertLess((planes(art, (-1, -0.5)) != clean).mean(), 0.05)

    def test_shade_turns_the_hue_and_white_keeps_room_for_light(self):
        art = pixels(ball(26, "#fffaf0"))
        out = look(shaded(art, (-1, -0.4), 1.1, "#ffc080", "#8088d0"))
        mid = out.shape[0] // 2
        lit, plain, dark = out[mid, 3], out[mid, mid], out[mid, -4]
        self.assertGreater(lit[0], plain[0] + 0.01)
        self.assertGreater(plain[0], dark[0] + 0.05)
        self.assertGreater(lit[2], dark[2] + 0.01)  # 볕은 노란 쪽, 그늘은 파란 쪽

    def test_the_outline_is_a_dark_tone_of_the_material(self):
        art = pixels(ball(24, "#40a060"))
        out, mid = look(shaded(art, (-1, 0))), 12
        lit, dark = out[mid, 0], out[mid, -1]
        self.assertLess(dark[0], lit[0] - 0.05)  # 빛 쪽은 옅고 등진 쪽은 짙다
        self.assertLess(lit[0], out[mid, mid, 0] - 0.1)
        for line in (lit, dark):
            self.assertLess(line[1], -0.03)  # 초록 공의 테두리는 짙은 초록이다
            self.assertGreater(line[0], look([[tuple(bytes.fromhex(OUTLINE[1:]))]])[0, 0, 0])

    def test_dark_tones_do_not_turn_to_olive_or_blood(self):
        skin, hair = (look(shaded(pixels(ball(24, c)), (-1, 0)))[12, -1] for c in ("#ffd2a8", "#7c4838"))
        self.assertGreater(skin[1], 0.02)  # 살의 테두리는 갈색 쪽이다
        self.assertLess(np.hypot(*hair[1:]), 0.07)

    def test_the_outline_sinks_where_the_wall_is_as_dark(self):
        art = pixels(ball(24, "#40a060"))
        lab = look(art)
        free = inked(lab, art, (-1, 0), "#8088d0", np.ones(lab.shape[:2]))
        wall = inked(lab, art, (-1, 0), "#8088d0", np.full(lab.shape[:2], free[12, 0, 0]))
        self.assertLess(wall[12, 0, 0], free[12, 0, 0] - 0.05)

    def test_an_eye_on_the_rim_stays_and_a_notch_does_not(self):
        face = ["ssssssss", "ssssssse", "ssssssse", "ssssssss", "sssssss.", "cccccccc", "cccccccc"]
        art = pixels(still("\n".join(face), {"s": "#ffd2a8", "c": "#60a898", "e": OUTLINE}))
        lab = look(art)
        out = inked(lab, art, (-1, 0), "#8088d0")
        self.assertTrue(np.allclose(out[2:4, 8], lab[2:4, 8]))
        self.assertGreater(out[5, 8, 0], lab[5, 8, 0] + 0.05)

    def test_gaps_between_leaves_are_not_eyes(self):
        rows = ["gg.ggg.gg", "gg.ggg.gg", "ggggggggg", "gggeggegg", "gggeggegg", "ggggggggg"]
        art = pixels(still("\n".join(rows), {"g": "#60a060", "e": OUTLINE}))
        lab = look(art)
        plant, face = (inked(lab, art, (-1, 0), "#8088d0", eyes=e) for e in (False, True))
        self.assertGreater(plant[4:6, 4, 0].min(), lab[4, 4, 0] + 0.05)
        self.assertTrue(np.allclose(face[4:6, 4], lab[4:6, 4]))

    def test_the_outline_fades_with_distance(self):
        art = pixels(ball(24, "#40a060"))
        near, far = (inked(look(art), art, (-1, 0), "#8088d0", far=f)[12, -1, 0] for f in (0, 1))
        self.assertGreater(far, near + 0.05)

    def test_gaps_in_a_bunch_take_the_leaf_colour(self):
        rows = "ppppp\npp.pp\nppppp"
        self.assertEqual(still(rows, {"p": "#f08090"})[2][3], OUTLINE)
        bunch = still(rows, {"p": "#f08090"}, holes="#5c8c60")
        self.assertEqual((bunch[2][3], bunch[0][3]), ("#5c8c60", OUTLINE))

    def test_a_grey_tool_does_not_take_the_outline_of_the_coat(self):
        rows = ["c" * 20] * 14 + ["......gggggggg......"] * 9
        art = pixels(still("\n".join(rows), {"c": "#60a898", "g": "#a8a8bc"}))
        out = look(shaded(art, (-1, 0)))
        self.assertGreater(out[-1, 10, 1], out[7, -1, 1] + 0.03)

    def test_the_drawing_itself_is_left_alone(self):
        art = pixels(ball())
        before = art.copy()
        shaded(art, (-1, 0))
        np.testing.assert_array_equal(art, before)


class RaysColorTests(unittest.TestCase):
    light = np.array([[1.2, 0.75, 0.42]])

    def test_a_sunset_does_not_paint_over_teal(self):
        teal = rgb("#4c9088")[None]
        plain = Rays(ROOM, windows=(QUAD,), tint="#ffa060", adapt=0, shift=0).color(teal, self.light)
        kept = Rays(ROOM, windows=(QUAD,), tint="#ffa060", shift=0).color(teal, self.light)
        way = lambda c: to_oklab(c)[0, 1:] / np.hypot(*to_oklab(c)[0, 1:])
        self.assertGreater(way(kept) @ way(teal), way(plain) @ way(teal) + 0.05)  # 본래의 빛깔에 더 가깝다

    def test_other_lights_keep_their_colour(self):
        wall = rgb("#dcdcd0")[None]
        rays = Rays(ROOM, sun=None, bulbs=(Bulb(0, 0, 0),), shift=0)
        np.testing.assert_allclose(rays.color(wall, self.light), np.clip(wall * self.light, 0, 1), atol=1e-6)

    def test_the_hue_turns_without_going_grey(self):
        sea = rgb("#3090c0")[None]
        lit = np.full((1, 3), 1.1)
        still_, turned = (to_oklab(Rays(ROOM, sun="#ffd080", shift=s).color(sea, lit))[0, 1:] for s in (0, 1))
        self.assertGreater(np.hypot(*turned), np.hypot(*still_) * 0.9)


class PatternTests(unittest.TestCase):
    def layer(self):
        scene = Scene(160, 130, sky=Sky(stops=((0, "#ff00ff"), (1, "#ff00ff"))), rays=Rays(ROOM, sun=None, dim=1.0))
        return scene, scene.layer("room")

    def test_neighbour_hues_share_a_lightness(self):
        family = [to_oklab(rgb(c)) for c in hues("#c0a080", 3)]
        self.assertLess(max(c[0] for c in family) - min(c[0] for c in family), 0.03)
        self.assertGreater(min(np.hypot(*(a - b)[1:]) for k, a in enumerate(family) for b in family[k + 1:]), 0.015)

    def test_patterns_fill_the_whole_wall(self):
        for draw in (lambda l: ROOM.wallpaper(l, QUAD, 12, ("#dcd4a8", "#f0c09c")), lambda l: ROOM.panels(l, QUAD, 9, "#4c9088"),
                     lambda l: ROOM.rail(l, QUAD, "#b0704c")):
            _, layer = self.layer()
            draw(layer)
            face = ROOM.face(*QUAD)
            whole = np.zeros(layer.mask.shape, bool)
            whole[face.y:face.y + face.h, face.x:face.x + face.w] = face.mask
            self.assertGreater((layer.mask & whole).sum() / whole.sum(), 0.99)
            self.assertFalse((layer.mask & ~whole).any())

    def test_a_box_has_one_unbroken_line_of_light(self):
        iso = Iso(20, 80)
        scene = Scene(160, 130, sky=Sky(stops=((0, "#ff00ff"), (1, "#ff00ff"))), rays=Rays(iso, sun=None, dim=1.0))
        layer = scene.layer("box")
        shown = iso.box(layer, 10, 10, 0, 40, 30, 24, "#a06040")
        plain = scene.layer("plain")
        iso.box(plain, 10, 10, 0, 40, 30, 24, "#a06040", edge=False)
        np.testing.assert_array_equal(layer.mask, plain.mask)  # 옆으로 튀어나오지 않는다
        bright = (layer.albedo.sum(-1) > plain.albedo.sum(-1) + 1e-6)
        front = shown["front"]
        columns = bright[:, front.x:front.x + front.w].sum(0)
        self.assertTrue((columns == 1).all(), columns)

    def test_one_hue_is_told(self):
        red = np.array([[200, 90, 80], [150, 60, 60], [230, 120, 100]] * 50)
        mixed = np.array([[200, 90, 80], [70, 140, 130], [200, 180, 110], [90, 80, 150], [120, 160, 80], [200, 120, 170]] * 50)
        self.assertLess(spread(red), 3)
        self.assertGreater(spread(mixed), 5.2)


if __name__ == "__main__":
    unittest.main()
