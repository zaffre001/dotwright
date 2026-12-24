"""물과 거울이 되쏘는 빛, 하루가 도는 빛."""
import unittest

import numpy as np

from dotwright import *
from dotwright.color import luminance
from dotwright.render import render
from dotwright.stage import Stage

VIEW = Perspective(cx=60, horizon=20, front=90, far=100)
SKY = Sky(stops=((0, "#90b0d8"), (1, "#90b0d8")))


def lake(clock=Clock(), strength=0.6, ripple=0.0, sun="#fff0d0", shines=(), bulbs=()):
    rays = Rays(VIEW, toward=(0.4, 0.6, -1), sun=sun, bulbs=bulbs, shines=shines)
    scene = Scene(120, 90, clock=clock, sky=SKY, rays=rays)
    layer = scene.layer("play")
    sea = VIEW.floor(-200, 0, 520, 900)
    layer.paint(sea, matte("#305070"), plane=True)
    layer.set_water(sea, strength, ripple)
    VIEW.box(layer, 40, 60, 0, 40, 20, 30, "#e04030")
    return scene


class WaterTests(unittest.TestCase):
    def test_a_wall_is_seen_upside_down_below_itself(self):
        image = render(lake()).image.astype(int)
        x, foot = (int(v) for v in VIEW.at(60, 60, 0))
        above, below_, aside = image[foot - 6, x], image[foot + 5, x], image[foot + 5, 6]
        self.assertGreater(above[0] - above[2], 80)
        self.assertGreater(below_[0] - below_[2], aside[0] - aside[2] + 60)
        self.assertLess(below_[0], above[0])  # 비친 것은 본래보다 어둡다

    def test_without_strength_nothing_is_reflected(self):
        image = render(lake(strength=0.0)).image.astype(int)
        x, foot = (int(v) for v in VIEW.at(60, 60, 0))
        np.testing.assert_allclose(image[foot + 5, x], image[foot + 5, 6], atol=24)

    def test_ripples_move_and_the_loop_closes(self):
        loop = Loop(2, 8)
        shots = [render(lake(loop.at(k), ripple=1.5)).image for k in (0, 5, loop.frames)]
        np.testing.assert_array_equal(shots[0], shots[2])
        self.assertFalse(np.array_equal(shots[0], shots[1]))

    def test_a_standing_figure_is_reflected_and_a_pier_hides_it(self):
        man = [["#40e040"] * 9] * 16
        x, y = (int(v) for v in VIEW.at(20, 20, 0))

        def green(pier):
            scene = lake()
            if pier:
                VIEW.box(scene.layers[0], 0, 0, 0, 40, 19, 14, "#806050")
            result = render(scene)
            stage = Stage(result.image.copy(), scene, scene.clock, dusk=result.dusk, spot=result.spot)
            stage.stand(man, 20, 20)
            out = stage.finish().astype(int)[y + 3:y + 12, x - 3:x + 4]
            return (out[..., 1] - np.maximum(out[..., 0], out[..., 2]) > 25).mean()
        self.assertGreater(green(False), 0.6)
        self.assertLess(green(True), 0.1)

    def test_set_water_needs_rays(self):
        scene = Scene(20, 20, sky=SKY)
        with self.assertRaisesRegex(ValueError, "set_mirror"):
            scene.layer("a").set_water(rect(0, 0, 5, 5))


class ShineTests(unittest.TestCase):
    ROOM = Perspective(cx=60, horizon=30, front=90, far=100)

    def rays(self, **options):
        rays = Rays(self.ROOM, toward=(1, 0, -1), sun="#ffffff", power=1.0, **options)
        rays.gather([])
        return rays

    def test_the_sun_bounces_off_a_floor_mirror_to_where_it_should(self):
        rays = self.rays(shines=(Shine(rug(0, 0, 10, 10), 0.5),))
        p, n = np.array([[25.0, 5, 20], [25.0, 5, 40], [5.0, 5, 20]]), np.array([[-1.0, 0, 0]] * 3)
        out = luminance(rays._glint(p, n))  # (5, 5, 0)에 닿은 볕은 (25, 5, 20)으로 튄다
        self.assertGreater(out[0], 0.2)
        self.assertEqual(out[1], 0)  # 볕이 거울 밖을 지난 자리
        self.assertEqual(out[2], 0)

    def test_a_box_in_the_way_stops_it(self):
        rays = self.rays(shines=(Shine(rug(0, 0, 10, 10), 0.5),), solids=[(12, 0, 0, 4, 10, 30)])
        self.assertEqual(luminance(rays._glint(np.array([[25.0, 5, 20]]), np.array([[-1.0, 0, 0]])))[0], 0)

    def test_a_lamp_has_a_twin_behind_the_mirror(self):
        rays = Rays(self.ROOM, sun=None, bulbs=(Bulb(5, 5, 20, "#ffffff", 100, 1.0),), shines=(Shine(rug(0, 0, 40, 10), 0.5),))
        rays.gather([])
        self.assertGreater(luminance(rays._glint(np.array([[35.0, 5, 20]]), np.array([[-1.0, 0, 0]])))[0], 0.05)

    def test_water_makes_a_web_that_changes(self):
        loop = Loop(4, 10)
        q = np.stack([*(a.ravel().astype(float) for a in np.meshgrid(np.arange(60), np.arange(40))), np.zeros(2400)], 1)
        one, two = (Shine(rug(0, 0, 60, 40), 0.5, loop.at(k)).web(q) for k in (0, 10))
        self.assertTrue(0.03 < one.mean() < 0.5)
        self.assertFalse(np.array_equal(one, two))

    def test_nothing_changes_without_shines(self):
        a, b = render(lake(strength=0.0)).image, render(lake(strength=0.0, shines=())).image
        np.testing.assert_array_equal(a, b)


class DayTests(unittest.TestCase):
    def test_the_light_goes_round_and_comes_back(self):
        day, night = dict(sun="#fff0c8", power=1.2, dim=0.6, toward=(0.8, 0.4, -1)), dict(sun="#8098d8", power=0.3, dim=0.34, toward=(-0.8, 0.4, -1))

        def at(t):
            rays = Rays(VIEW, **Clock(t * 6, 6).blend((0, day), (0.3, day), (0.5, night), (0.8, night)))
            scene = Scene(120, 90, sky=SKY, rays=rays)
            VIEW.box(scene.layer("play"), 20, 30, 0, 60, 30, 30, "#d0a070")
            return render(scene).image[54:72, 34:70].mean()
        self.assertGreater(at(0.1), at(0.6) + 25)
        self.assertAlmostEqual(at(0.0), at(1.0), delta=1)

    def test_a_long_day_still_fits_an_apng(self):
        import tempfile
        from pathlib import Path
        from dotwright import film, png
        frames = np.random.default_rng(2).integers(0, 255, (2, 20, 40, 3), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as folder:
            film.save(Path(folder) / "a.png", frames, 10, 1)
            self.assertLessEqual(len(np.unique(png.read(Path(folder) / "a.png")[..., :3].reshape(-1, 3), axis=0)), 256)


class LampTests(unittest.TestCase):
    def test_a_hung_lamp_leaves_no_streak_of_what_is_behind_it(self):
        def water(hung):
            scene = lake()
            back = Scene(120, 90, sky=SKY, rays=scene.rays)
            far = back.layer("far", depth=300)
            far.paint(rect(0, 12, 120, 8), paper("#207020"), plane=True)  # 수평선의 숲. 자리를 모른다
            layer = back.layer("play")
            sea = VIEW.floor(-200, 0, 520, 900)
            layer.paint(sea, matte("#305070"), plane=True)
            layer.set_water(sea, 0.6, 0.0)
            if hung:
                layer.paint(VIEW.stand(rect(90, 0, 6, 12), 90, 20), matte("#c04030"), plane=True)
            return render(back).image.astype(int)
        plain, lamp = water(False), water(True)
        green = lambda a: a[60:, 90:96, 1] - a[60:, 90:96, 0]
        self.assertLessEqual(int((green(lamp) > green(plain) + 12).sum()), 6)

    def test_a_held_light_stays_bright_at_night(self):
        def lantern(shine):
            rays = Rays(VIEW, toward=(0.4, 0.6, -1), sun="#8098d8", power=0.2, dim=0.3)
            scene = Scene(120, 90, sky=SKY, rays=rays)
            scene.layer("play").paint(VIEW.floor(-200, 0, 520, 900), matte("#305070"), plane=True)
            result = render(scene)
            stage = Stage(result.image.copy(), scene, scene.clock, dusk=result.dusk, spot=result.spot)
            stage.stand([["#ffe08c"] * 10 for _ in range(12)], 60, 40, shine=shine)
            return stage.finish().astype(int).sum(-1).max()
        self.assertGreater(lantern(("#ffe08c",)), lantern(()) + 60)

    def test_lamps_can_be_kept_off_the_web(self):
        bulb = (Bulb(60, 40, 20, "#ffd080", 120, 1.5),)
        sea = VIEW.floor(20, 20, 80, 40).lies
        quad = rug(20, 20, 80, 40)
        q = np.array([[60.0, 70, 10]]), np.array([[0.0, -1, 0]])
        loud, quiet = (Rays(VIEW, sun=None, bulbs=bulb, shines=(Shine(quad, 0.6, lamps=v),)) for v in (1.0, 0.0))
        for r in (loud, quiet):
            r.gather([])
        self.assertGreater(loud._glint(*q).sum(), quiet._glint(*q).sum())


class SinkTests(unittest.TestCase):
    def test_only_the_part_under_water_fades(self):
        def put(sink):
            scene = Scene(60, 60, sky=SKY)
            stage = Stage(np.full((60, 60, 3), (60, 80, 140), np.uint8), scene, scene.clock)
            stage.put([["#ff0000"] * 8 for _ in range(12)], 30, 40, shadow=0, sink=sink)
            return stage.finish().astype(int)
        dry, wet = put(None), put(34)
        np.testing.assert_array_equal(dry[:34], wet[:34])
        self.assertGreater(dry[37, 30, 0] - dry[37, 30, 2], wet[37, 30, 0] - wet[37, 30, 2] + 60)
