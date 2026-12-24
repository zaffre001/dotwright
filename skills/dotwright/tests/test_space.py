import runpy
import sys
import unittest
from pathlib import Path

import numpy as np

from dotwright import *
from dotwright.stage import Stage, moment
from dotwright.stamp import rows, still

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "works"))  # 장면이 곁의 인물 파일을 불러온다
ROOM = Perspective(cx=70, horizon=6, front=110, far=100)
VIEWS = (ROOM, Topdown(front=120), Topdown(front=120, tilt=0.7), Iso(20, 80))


def dots(shape):
    ys, xs = np.nonzero(shape.mask)
    return set(zip((xs + shape.x).tolist(), (ys + shape.y).tolist()))


def pieces(points):
    """대각선까지 이웃으로 쳐서 이어진 조각의 수."""
    left, count = set(points), 0
    while left:
        edge, count = [left.pop()], count + 1
        while edge:
            x, y = edge.pop()
            for q in {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & left:
                left.discard(q)
                edge.append(q)
    return count


class ViewTests(unittest.TestCase):
    def test_a_place_on_the_floor_can_be_read_back_from_the_screen(self):
        for view in VIEWS:
            for x, y in ((0, 0), (31, 12), (80, 64)):
                np.testing.assert_allclose(view.ground(*view.at(x, y)), (x, y), atol=1e-9)

    def test_only_the_faces_that_can_be_seen_are_painted(self):
        layer = Layer(160, 120, "t")
        look = lambda *box: set(ROOM.box(layer, *box, ("#ffffff", "#808080", "#404040")))
        self.assertEqual(look(10, 40, 0, 20, 20, 20), {"top", "right", "front"})
        self.assertEqual(look(110, 40, 0, 20, 20, 20), {"top", "left", "front"})
        self.assertEqual(look(60, 40, 110, 20, 20, 20), {"bottom", "front"})

    def test_faces_of_a_box_meet_without_gaps_or_overlaps(self):
        iso = Iso(20, 60)
        faces = [dots(s) for s in iso.box(Layer(160, 160, "t"), 0, 0, 0, 24, 32, 18, ("#ffffff", "#808080", "#404040")).values()]
        self.assertEqual(sum(map(len, faces)), len(set().union(*faces)))
        together = set().union(*faces)
        for x in {x for x, _ in together}:
            column = sorted(y for a, y in together if a == x)
            self.assertEqual(column, list(range(column[0], column[-1] + 1)))

    def test_every_slanted_edge_steps_two_dots_at_a_time(self):
        top = dots(Iso(20, 60).floor(0, 0, 24, 32))
        for edge in (min, max):
            line = [edge(y for a, y in top if a == x) for x in sorted({x for x, _ in top})]
            turns = [k for k in range(1, len(line)) if line[k] != line[k - 1]]
            self.assertTrue(all(abs(line[k] - line[k - 1]) == 1 for k in turns))
            self.assertTrue(all(b - a in (2, 4) for a, b in zip(turns, turns[1:])), turns)  # 꼭짓점에서만 넷이다

    def test_a_picture_on_a_wall_keeps_every_dot_and_stays_on_the_wall(self):
        iso, art = Iso(20, 60), still("ab\ncd\nab\ncd".replace("ab", "abcabcab").replace("cd", "cddcacdc"), {"a": "#ff0000", "b": "#00ff00", "c": "#0000ff", "d": "#ffff00"}, edge=False)
        for wall, face, place in (("front", iso.wall(0, 0, 24, 18), (6, 0, 6)), ("right", iso.side(24, 0, 32, 18), (24, 6, 6))):
            layer = Layer(160, 120, "t")
            iso.hang(layer, art, *place, wall=wall)
            painted = {(x, y) for y, x in zip(*np.nonzero(layer.mask))}
            self.assertEqual(len(painted), sum(c is not None for row in art for c in row))
            self.assertLessEqual(painted, dots(face), wall)

    def test_a_thin_line_never_breaks(self):
        for view in VIEWS:
            for a, b in (((5, 10, 0), (5, 80, 0)), ((0, 10, 5), (70, 90, 40)), ((60, 20, 0), (60, 20, 44))):
                line = dots(view.line(a, b))
                self.assertEqual(pieces(line), 1)
                wide, high = (max(p[k] for p in line) - min(p[k] for p in line) + 1 for k in (0, 1))
                self.assertLessEqual(len(line), max(wide, high) + 1)

    def test_light_falls_down(self):
        self.assertEqual(cast([(10, 50, 20)], (1, -2, -4)), [(15.0, 40.0, 0)])
        with self.assertRaises(ValueError):
            cast([(0, 0, 10)], (1, 0, 0))

    def test_a_ring_on_a_wall_is_one_smooth_piece(self):
        for on in ("floor", "front", "side"):
            disc = Iso(60, 60).face(*ring(0, 20, 20, 10, on=on))
            self.assertEqual(pieces(dots(disc)), 1)
            for row in disc.mask[disc.mask.any(axis=1)]:  # 줄마다 끊긴 데가 없다
                self.assertEqual(int(np.diff(np.flatnonzero(row)).max(initial=1)), 1)

    def test_stairs_climb_from_the_front_and_the_near_step_is_painted_last(self):
        flight = steps(0, 10, 20, 12, 0, 24, 4)
        self.assertEqual(len(flight), 4)
        self.assertEqual(min(p[2] for p in flight[-1][0]), 0)
        self.assertEqual({p[2] for p in flight[0][1]}, {24.0})
        for (riser, tread), (near, _) in zip(flight, flight[1:]):
            self.assertLess(near[0][1], riser[0][1])
            self.assertAlmostEqual(max(p[2] for p in riser), tread[0][2])

    def test_a_drum_stands_on_its_foot_and_narrows_to_its_top(self):
        for view in (Topdown(front=120), Iso(60, 90)):
            layer = Scene(140, 130, clock=Clock(0, 1), sky=Sky(stops=((0, "#000"), (1, "#000"))), light=Light()).layer("a")
            body = view.drum(layer, 40, 30, 0, 12, 40, ("#ffffff", "#808080", "#404040"), top=6, flat=0.4)
            self.assertEqual(pieces(dots(body)), 1)
            wide = [int(row.sum()) for row in body.mask if row.any()]
            self.assertGreater(max(wide[-12:]), max(wide[:4]))
            cone = view.drum(layer, 40, 30, 0, 12, 40, ("#ffffff", "#808080", "#404040"), top=0)
            self.assertLessEqual(min(int(r.sum()) for r in cone.mask if r.any()), 3)

    def test_a_pool_lies_on_the_floor(self):
        xs = [x for x, _ in dots(ROOM.pool((140, 110), 70, 40, 30, 10, seed=2))]
        ys = [y for _, y in dots(ROOM.pool((140, 110), 70, 40, 30, 10, seed=2))]
        self.assertGreater(max(xs) - min(xs), 3 * (max(ys) - min(ys)))


class BoardTests(unittest.TestCase):
    def test_boards_are_whole_and_their_joints_are_staggered(self):
        quad = ((0, 0, 0), (60, 0, 0), (60, 90, 0), (0, 90, 0))
        for seed in range(20):
            laid = boards(quad, 6, 4, seed=seed)
            area = sum((q[1][0] - q[0][0]) * (q[3][1] - q[0][1]) for q, _, _ in laid)
            self.assertAlmostEqual(area, 60 * 90)
            self.assertGreater(min(q[3][1] - q[0][1] for q, _, _ in laid), 90 / 4 * 0.34)
            joints = [{round(q[3][1], 3) for q, _, k in laid if k == row} - {90.0} for row in range(6)]
            for a, b in zip(joints, joints[1:]):
                self.assertFalse(a & b)

    def test_the_eave_hides_as_much_wall_as_the_guide_says(self):
        front, back, *_ = gable(0, 10, 36, 80, 40, 26, over=4)
        self.assertAlmostEqual((36 - front[0][2]) + (10 - front[0][1]), 4 * (1 + 26 / 20))
        self.assertEqual(front[1], back[2])


PLAN = """
gggggggg
gggggggg
pppppggg
ggggpggg
ggggpppp
gggggggg
"""


CLIFF = "wwwwwwww\nwwwwwwww\nwwwwwwww\nwwwwwwww\nwwgggwww\nwgggggww\nwwggwwww\nwwwwwwww"


class FieldTests(unittest.TestCase):
    def test_a_path_keeps_its_width_and_loses_its_corners(self):
        land = Field(PLAN, 16, wobble=0)
        path = land.mask("p")
        self.assertEqual(path[:, 20].sum(), 16)
        self.assertFalse(path[33, 78])  # 바깥 모서리가 깎였다
        self.assertEqual(pieces(dots(land.area("p"))), 1)

    def test_no_two_stretches_of_a_shore_are_the_same(self):
        land = Field("wwwwwwwwwwww\ngggggggggggg", 16, wobble=4, seed=1)
        shore = land.mask("w").sum(0)
        self.assertGreater(shore.max() - shore.min(), 2)
        cells = [tuple(shore[k:k + 16] - shore[k]) for k in range(0, 192, 16)]
        self.assertEqual(len(set(cells)), len(cells))

    def test_what_people_built_stays_straight(self):
        land = Field("gggggg\nggssgg\nggssgg\ngggggg", 16, wobble=5, built="s", seed=3)
        want = np.zeros((64, 96), bool)
        want[16:48, 32:64] = True
        self.assertTrue((land.mask("s") == want).all())

    def test_water_and_banks_and_cliffs_fill_the_same_ground(self):
        land = Field("ggwwwwgg\ngggwwwgg\nggwwwwgg\nggwwwwgg", 16, wobble=4, seed=2)
        low, bank = land.sunken("w", 6)
        self.assertFalse((low.mask & bank.mask).any())
        self.assertTrue(((low.mask | bank.mask) == land.mask("w")).all())
        self.assertFalse(bank.mask[0].any())  # 지도 밖에도 물이 이어진다
        top, cliff = Field("gggggg\ngghhgg\ngghhgg\ngggggg", 16, wobble=3, seed=2).raised("h", 12)
        self.assertFalse((top.mask & cliff.mask).any())
        self.assertLess(np.nonzero(top.mask)[0].mean(), np.nonzero(cliff.mask)[0].mean())

    def test_a_cliff_leaves_no_crumbs_of_grass_under_it(self):
        land = Field(CLIFF, 16, wobble=4, seed=5)
        top, cliff = land.raised("g", 24)
        self.assertEqual(dots(top), dots(land.area("g", 24)))
        self.assertFalse(dots(top) & dots(cliff))

    def test_an_upper_tier_ends_on_the_lower_one(self):
        land = Field(CLIFF, 16, wobble=4, seed=5)
        whole, wall = land.raised("g", 40), land.raised("g", 40, low=16)[1]
        self.assertTrue(dots(wall) < dots(whole[1]))
        ground = dots(land.area("g", 16))
        lowest = {}
        for x, y in dots(wall):
            lowest[x] = max(y, lowest.get(x, 0))
        self.assertTrue(all((x, y) in ground for x, y in lowest.items()))

    def test_a_shape_grows_the_same_on_every_side(self):
        small = rect(10, 12, 9, 7)
        big = small.grown(3)
        self.assertEqual((big.x, big.y, big.w, big.h), (7, 9, 15, 13))
        self.assertTrue(dots(small) < dots(big))
        self.assertNotIn((7, 9), dots(big))  # 모서리는 둥글다

    def test_things_are_set_apart_and_inside(self):
        land = Field(PLAN, 16, wobble=3)
        spots = land.spots("g", 6, 24, seed=1)
        self.assertEqual(len(spots), 6)
        self.assertTrue(all(land.mask("g")[y, x] for x, y in spots))
        self.assertGreaterEqual(min(np.hypot(a - c, b - d) for k, (a, b) in enumerate(spots) for c, d in spots[:k]), 24)

    def test_a_crooked_plan_is_refused(self):
        with self.assertRaises(ValueError):
            Field("ggg\ngg")


class BehindTests(unittest.TestCase):
    def test_a_figure_goes_behind_what_stands_in_front_of_it(self):
        scene = Scene(40, 60, sky=Sky(stops=((0, "#204060"), (1, "#204060"))))
        image = np.full((60, 40, 3), 7, np.uint8)
        mask = np.zeros((60, 40), bool)
        mask[20:40, 10:30] = True
        image[mask] = 200
        for foot, hidden in ((35, True), (45, False)):
            stage = Stage(image.copy(), scene, Clock(0, 1), stands=[(40, mask)])
            stage.put([["#ff0000"] * 6] * 10, 20, foot, light=1)
            seen = (stage.finish()[30:35, 18:22] == (255, 0, 0)).all() if hidden else (stage.finish()[36:39, 18:22] == (255, 0, 0)).all()
            self.assertEqual(bool(seen), not hidden)

    def test_a_tree_from_above_is_mostly_leaves_and_stands_on_its_foot(self):
        for seed in range(8):
            layer = Layer(100, 100, "t")
            crown(layer, 50, 90, 40, 44, Material(ramp("#2c6048", "#468a50", "#74b058", "#a8d068", steps=4), base=0), Material(ramp("#6e4a40", steps=1)), seed=seed)
            ys, xs = np.nonzero(layer.mask)
            self.assertLessEqual(ys.max(), 90)
            self.assertLessEqual(abs((ys.max() - ys.min()) - 44), 8)
            self.assertLess(layer.mask[84:].sum(), 0.12 * layer.mask.sum())


class WorkTests(unittest.TestCase):
    def check(self, path):
        module = runpy.run_path(str(path))
        image, result = moment(path, Clock(0.7, module["LOOP"].seconds))
        plan = module["BRIEF"]
        self.assertEqual((image.shape[1], image.shape[0]), plan.size)
        self.assertLessEqual(len(np.unique(result.image[..., :3].reshape(-1, 3), axis=0)), plan.colors)  # 인물은 제 색을 들고 온다

    def test_sunny_room(self):
        self.check(ROOT / "works/sunny_room.py")

    def test_stream_home(self):
        self.check(ROOT / "works/stream_home.py")

    def test_rooftop(self):
        self.check(ROOT / "works/rooftop.py")

    def test_lighthouse(self):
        self.check(ROOT / "works/lighthouse.py")

    def test_bakery(self):
        self.check(ROOT / "works/bakery.py")

    def test_snow_bench(self):
        self.check(ROOT / "works/snow_bench.py")

    def test_pier(self):
        self.check(ROOT / "works/pier.py")

    def test_canal(self):
        self.check(ROOT / "works/canal.py")

    def test_the_first_map_and_shop(self):
        for name in ("map", "shop"):
            self.check(ROOT / f"skills/dotwright/starts/{name}.py")

    def test_the_first_room(self):
        self.check(ROOT / "skills/dotwright/starts/room.py")
