import tempfile
import unittest
from pathlib import Path

import numpy as np

from dotwright import *
from dotwright.brief import Brief
from dotwright.clock import Clock
from dotwright.color import luminance
from dotwright.render import render
from dotwright.stage import Stage, moment, play, steady
from dotwright.stamp import still

ROOM = Perspective(cx=70, horizon=6, front=110, far=100)
MAP = Topdown(front=120)
VIEWS = (ROOM, MAP, Topdown(front=120, tilt=0.7), Iso(20, 80))
PANE = upright(30, 100, 40, 40, 40)
SUN = (0.3, -1, -1.2)
LIT = cast(PANE, SUN)[0][0] + 16, cast(PANE, SUN)[0][1] - 14  # 볕 한가운데의 자리
FIGURE = still("""
..hhhh..
.hhhhhh.
.hsssss.
.ssesse.
..ssss..
..rrrr..
.rrrrrr.
.rrrrrr.
..bbbb..
..b..b..
..b..b..
""", {"h": "#5c3c34", "s": "#f8d0a8", "e": "#2a1c30", "r": "#d85040", "b": "#48587c"})

MOVING = """
from dotwright.stamp import still
BOY = still("rrrr\\nrrrr\\nrrrr\\nrrrr", {"r": "#d85040"})


def act(stage):
    stage.stand(BOY, 50, 40)
"""


def room(rays, box=None):
    scene = Scene(140, 110, clock=Clock(0), sky=Sky(stops=((0, "#505868"), (1, "#505868"))), rays=rays)
    layer = scene.layer("room")
    layer.paint(ROOM.wall(-60, 100, 260, 140), matte("#c8ccc8"))
    layer.paint(ROOM.side(-60, 0, 100, 140), matte("#c8ccc8"))
    layer.paint(ROOM.side(200, 0, 100, 140), matte("#c8ccc8"))
    layer.paint(ROOM.floor(-60, 0, 260, 100), matte("#c89468"))
    if box:
        ROOM.box(layer, *box, "#a87058")
    return scene


def bright(image, x, y, z=0):
    sx, sy = (int(v) for v in ROOM.at(x, y, z))
    return float(luminance((image[sy, sx, :3] / 255.0) ** 2.2))


class RayTests(unittest.TestCase):
    def test_the_line_of_sight_passes_through_the_place(self):
        for view in VIEWS:
            for p in ((20, 30, 0), (60, 12, 25), (41, 70, 8)):
                start, away = view.ray(*(np.array([v]) for v in view.at(*p)))
                gap = np.cross(np.array(p) - start[0], away[0]) / np.linalg.norm(away[0])
                self.assertLess(np.linalg.norm(gap), 1.01, (view, p))

    def test_sun_through_a_window_lands_where_cast_says(self):
        rays = Rays(ROOM, toward=SUN, windows=(PANE,))
        rays.gather(())
        spots = np.array([(x, y, 0.0) for x in range(-20, 160, 3) for y in range(2, 98, 3)])
        shape = ROOM.face(*cast(PANE, SUN))
        at = np.array([ROOM.at(*p) for p in spots])
        col, row = np.floor(at[:, 0]).astype(int) - shape.x, np.floor(at[:, 1]).astype(int) - shape.y
        inside = (col >= 0) & (col < shape.w) & (row >= 0) & (row < shape.h)
        inside[inside] = shape.mask[row[inside], col[inside]]
        lit = rays.sunny(spots) > 0
        self.assertTrue(lit.any() and not lit.all())
        self.assertLess((lit != inside).mean(), 0.02)

    def test_a_box_stops_the_sun(self):
        open_, shut = (render(room(Rays(ROOM, toward=SUN, windows=(PANE,)), box)).image for box in (None, (LIT[0] - 14, LIT[1] + 8, 0, 30, 8, 60)))
        self.assertGreater(bright(open_, *LIT), 1.5 * bright(shut, *LIT))

    def test_light_is_laid_in_planes_not_in_dots(self):
        image = render(room(Rays(ROOM, toward=SUN, windows=(PANE,), air=0.06), (90, 30, 0, 30, 20, 24))).image
        flat = (image[..., :3].astype(int) * (1 << 16, 1 << 8, 1)).sum(-1)
        same = np.zeros(flat.shape, int)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            same += np.roll(flat, (dy, dx), (0, 1)) == flat
        self.assertEqual(int((same[1:-1, 1:-1] == 0).sum()), 0)
        self.assertLess(len(np.unique(flat)), 40)

    def test_sunlight_is_warm_and_shade_is_cool(self):
        image = render(room(Rays(ROOM, toward=SUN, windows=(PANE,), power=2.2))).image.astype(float)
        (ax, ay), (bx, by) = (tuple(int(v) for v in ROOM.at(*p)) for p in (LIT, (150, 20)))
        warm = lambda c: c[0] / c[2]
        self.assertGreater(warm(image[ay, ax]), 1.15 * warm(image[by, bx]))

    def test_a_lamp_fades_with_distance_and_walls_hold_it(self):
        lamp = Bulb(20, 50, 30, reach=90)
        for wall, compare in (((), self.assertGreater), (((40, 0, 0, 4, 100, 80),), self.assertLess)):
            rays = Rays(ROOM, sun=None, bulbs=(lamp,), solids=list(wall))
            rays.gather(())
            near, far, up = np.array([[24.0, 50, 0]]), np.array([[60.0, 50, 0]]), np.array([[0.0, 0, 1]])
            self.assertGreater(rays._bulb(near, up, lamp)[0], rays._bulb(far, up, lamp)[0])
            compare(rays._bulb(far, up, lamp)[0], 0.01)

    def test_high_ground_throws_a_shadow(self):
        land = Field("gggggg\ngghhgg\ngggggg\ngggggg", cell=16, wobble=0)
        view = Topdown(front=land.height)
        rays = Rays(view, toward=(1, 0, -1), relief=land.relief({"h": 20}))
        rays.gather(())
        y = land.height - 24.0
        lit = rays.sunny(np.array([[20.0, y, 1], [72.0, y, 1], [92.0, y, 1]])) > 0
        self.assertEqual(lit.tolist(), [True, False, True])

    def test_a_figure_is_lit_as_a_whole(self):
        rays = Rays(ROOM, toward=SUN, windows=(PANE,))
        result = render(room(rays))
        stage = Stage(result.image.copy(), result.scene, Clock(0), 0, (), (), result.dusk, result.spot)
        stage.stand(FIGURE, *LIT)
        image = stage.finish()
        x, y = (int(v) for v in ROOM.at(*LIT))
        h, w = len(FIGURE), len(FIGURE[0])
        seen = image[y - h:y, x - w // 2:x - w // 2 + w, :3]
        skin = [tuple(seen[j, i]) for j in range(h) for i in range(w) if FIGURE[j][i] == "#f8d0a8"]
        self.assertEqual(len(set(skin)), 1)
        self.assertGreater((image != result.image).any(-1).sum(), h * w * 0.6 + 20)  # 몸 말고 그림자도 졌다

    def test_an_empty_row_under_the_feet_is_cut(self):
        scene = room(Rays(ROOM, toward=SUN, windows=(PANE,)))
        stage = Stage(render(scene).image.copy(), scene, Clock(0))
        stage.stand([*FIGURE, [None] * len(FIGURE[0])], *LIT)
        self.assertEqual(len(stage.people[0][0]), len(FIGURE))

    def test_a_light_edge_is_never_dotted(self):
        line = np.zeros((9, 9, 4), np.uint8)
        line[1, 1:3] = 255  # 두 도트짜리 토막
        line[4, 2:7] = 255
        self.assertEqual(np.unique(np.nonzero(steady(line)[..., 3])[0]).tolist(), [4])

    def test_a_moving_picture_is_lit_like_a_still_one(self):
        path = Path(__file__).resolve().parents[1] / "starts" / "room.py"
        source = path.read_text(encoding="utf-8").replace("Loop(seconds=4, fps=10)", "Loop(seconds=1, fps=2)")
        with tempfile.TemporaryDirectory() as folder:
            scene = Path(folder) / "moving.py"
            scene.write_text(source + MOVING, encoding="utf-8")
            frames, _ = play(scene)
            self.assertEqual(len(frames), 2)
            self.assertTrue((frames[0] == frames[1]).all())
            self.assertLess((frames[0] != moment(scene, Clock(0))[0]).any(-1).mean(), 0.02)

    def test_standing_needs_a_light(self):
        scene = Scene(40, 40, clock=Clock(0), sky=Sky(stops=((0, "#505868"), (1, "#505868"))))
        with self.assertRaises(ValueError):
            Stage(np.zeros((40, 40, 3), np.uint8), scene, Clock(0)).stand(FIGURE, 10, 10)

    def test_the_sun_must_go_down(self):
        with self.assertRaises(ValueError):
            Rays(ROOM, toward=(1, 0, 1))


class BandTests(unittest.TestCase):
    def test_inner_keeps_away_from_the_edge(self):
        body = rect(0, 0, 40, 30) & ellipse(20, 15, 18, 13)
        inside = body.inner(4)
        self.assertTrue(inside.mask.any())
        out = np.pad(body.mask, 3)
        for dy, dx in ((0, 3), (0, -3), (3, 0), (-3, 0)):
            self.assertTrue(np.roll(out, (dy, dx), (0, 1))[3:-3, 3:-3][inside.mask].all())

    def test_a_brief_with_light_asks_for_real_shade(self):
        brief = Brief("볕이 든다.", ("볕",), {"가": "나", "다": "라"}, "볕을 크게", (20, 20), 9, light="왼쪽에서 든다.")
        flat = np.full((20, 20, 3), 200, np.uint8)
        self.assertEqual(len(brief.scene(flat)), 3)  # 한 색, 그늘 없음, 납작함
        flat[:14] = 40
        flat[14:16] = 90
        flat[16:] = 240
        self.assertEqual(brief.scene(flat), [])


if __name__ == "__main__":
    unittest.main()
