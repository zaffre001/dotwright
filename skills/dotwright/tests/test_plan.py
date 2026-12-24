import contextlib
import io
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from dotwright import *
from dotwright import __main__ as cli
from dotwright.brief import Brief
from dotwright.plan import Plan, alike, board, hole, measure
from dotwright.rays import hue

SMALL = (120, 80)
ROOM = Perspective(cx=52, horizon=26, front=89, far=75)
BOX = (-20, 125, 55, 113)
BACK = (upright(-7, 55, 42, 44, 31),)
STARTS = Path(__file__).resolve().parents[1] / "starts"
WORDS = dict(sentence="깎는다.", keep=("가위",), drop={"가": "나", "다": "라"}, push="크게", size=SMALL, colors=9)


class PlanTests(unittest.TestCase):
    def test_a_small_low_figure_is_flagged(self):
        good = Plan(ROOM, SMALL, room=BOX, who=((49, 26, 25, 33),), windows=BACK, toward=(0.8, -1, -1.3))
        poor = Plan(Perspective(cx=69, horizon=10, front=98, far=65), SMALL, room=(-22, 145, 60, 130), who=((54, 4, 12, 18),), windows=BACK)
        self.assertNotIn("작습니다", " ".join(measure(good, good.draw())))
        found = " ".join(measure(poor, poor.draw()))
        self.assertIn("작습니다", found)
        self.assertIn("몰려", found)

    def test_outside_of_the_room_is_flagged(self):
        low = Plan(ROOM, SMALL, room=(-20, 125, 55, 60), who=((49, 17, 25, 33),))
        self.assertIn("방 밖", " ".join(measure(low, low.draw())))

    def test_every_view_can_be_planned(self):
        for view in (Topdown(front=80), Iso(10, 50)):
            plan = Plan(view, SMALL, who=((40, 20, 10, 18),), things=((60, 20, 0, 20, 16, 20),), bulb=(40, 24, 40))
            image, who, lead, busy = plan.draw()
            self.assertEqual(image.shape[:2], (80, 120))
            self.assertTrue(lead.any() and (busy & ~who).any())

    def test_twins_are_alike_and_others_are_not(self):
        a = Plan(ROOM, SMALL, room=BOX, who=((40, 17, 25, 33),), things=((60, 40, 0, 40, 10, 30),))
        b = Plan(ROOM, SMALL, room=BOX, who=((41, 17, 25, 33),), things=((60, 40, 0, 40, 10, 30),))
        c = Plan(ROOM, SMALL, room=BOX, who=((90, 17, 25, 33),), things=((-10, 40, 0, 40, 10, 30),))
        a, b, c = (p.draw() for p in (a, b, c))
        self.assertGreater(alike(a, b), 0.8)
        self.assertLess(alike(a, c), 0.3)
        self.assertEqual(board([a, c]).shape[1], 120 * 2 * 2 + 8)

    def test_the_widest_empty_box_is_found(self):
        busy = np.ones((80, 120), bool)
        busy[20:60, 40:100] = False
        share, place = hole(busy)
        self.assertEqual(place, (40, 20, 60, 40))
        self.assertAlmostEqual(share, 60 * 40 / 9600)

    def test_the_start_gives_different_layouts_without_flags(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as said:
            with mock.patch.object(sys, "argv", ["dotwright", "layouts", str(STARTS / "layouts.py"), "--out", folder]):
                cli.main()
            self.assertTrue((Path(folder) / "layouts.layouts.png").exists())
        self.assertNotIn("걸림", said.getvalue())


class RoomTests(unittest.TestCase):
    def test_checks_and_stripes_cover_half(self):
        quad = ((0, 0, 0), (80, 0, 0), (80, 40, 0), (0, 40, 0))
        view = Topdown(front=40)
        for parts, share in ((checks(quad, 8, 4), 0.5), (stripes(quad, 8), 0.5), (stripes(quad, 8, 0.2), 0.2)):
            seen = np.zeros((40, 80), int)
            for p in parts:
                s = view.face(*p)
                seen[s.y:s.y + s.h, s.x:s.x + s.w] += s.mask
            self.assertLessEqual(seen.max(), 1)
            self.assertAlmostEqual(seen.mean(), share, delta=0.03)

    def test_soft_light_on_a_wall_does_not_change_with_height(self):
        rays = Rays(ROOM, windows=BACK, tint="#ff9060")
        p = np.array([[-20.0, y, z] for y in (6.0, 30.0) for z in (5.0, 40.0, 80.0)])
        n = np.tile([1.0, 0, 0], (6, 1))
        rays.gather(())
        light = rays._upright(hue("#ff9060") * rays._panes(p, n)[:, None], p, n, np.ones(6, int))
        np.testing.assert_allclose(light[:3], light[:1].repeat(3, 0))
        self.assertGreater(light[3, 0], light[0, 0])  # 창에 가까운 쪽이 밝다

    def test_a_narrow_band_at_the_edge_of_a_wall_is_merged(self):
        rays = Rays(ROOM, windows=BACK)
        known = np.ones((60, 100), bool)
        sides = np.ones((60, 100), int)
        soft = np.full((60, 100, 3), 0.2)
        soft[:, 48:56] = 0.33  # 위아래 끝에 닿은 좁은 띠
        _, level, _ = rays._even(soft[known], np.zeros(6000), sides, known, walls=[1])
        self.assertEqual(len(np.unique(level)), 1)
        soft[:, 40:] = 0.33
        _, level, _ = rays._even(soft[known], np.zeros(6000), sides, known, walls=[1])
        self.assertGreater(len(np.unique(level)), 1)

    def test_the_written_rule_aims_the_sun_at_the_chest(self):
        wx, wz = 14.5, 53.0  # BACK의 한가운데
        for x, y in ((49.0, 17.0), (10.0, 25.0), (70.0, 12.0)):
            rays = Rays(ROOM, toward=(x - wx, y - 55, 40 - wz), windows=BACK)
            rays.gather(())
            self.assertGreater(rays.sunny(np.array([[x, y, 40.0]]))[0], 0)

    def test_props_must_be_of_many_kinds(self):
        things = {"가위": ("도구", "일"), "빗": ("도구", "일"), "비": ("도구", "일"), "수건": ("천", "일")}
        with self.assertRaises(ValueError):
            Brief(**WORDS, things=things)
        with self.assertRaises(ValueError):
            Brief(**WORDS, things={"가위": ("쇠", "일")})
        Brief(**WORDS, things={**things, "화분": ("풀", "가꾼다"), "인형": ("사연", "무서워서 들고 왔다")})


if __name__ == "__main__":
    unittest.main()
