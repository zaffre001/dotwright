"""파티클."""
import unittest

from dotwright import Burst, Effect, Flip, Trail, arc, gust
from dotwright.particles import _swept, curve

COLORS = {"y": "#ffe08a", "o": "#e8742c"}
BITS = ("yy\nyy", "oo\noo", "o")


class ParticleTests(unittest.TestCase):
    def test_same_seed_same_frames(self):
        make = lambda seed: Effect((Burst(BITS, count=8, seed=seed),), COLORS, line=None).frames(12)
        self.assertEqual(make(3), make(3))
        self.assertNotEqual(make(3), make(4))

    def test_frames_share_one_size_and_origin(self):
        frames, (x, y) = Effect((Flip(BITS, 0.1), Burst(BITS, count=8, pull=200)), COLORS, line=None).frames(12)
        self.assertEqual(len({(len(f), len(f[0])) for f in frames}), 1)
        self.assertTrue(0 <= x < len(frames[0][0]) and 0 <= y < len(frames[0]))

    def test_it_ends_empty_handed(self):
        frames, _ = Effect((Burst(BITS, count=8, life=(0.2, 0.4)),), COLORS, line=None).frames(20)
        self.assertLessEqual(len(frames), 10)

    def test_only_given_colors_are_used(self):
        cold = Effect((Burst(BITS, count=8),), COLORS, line=None).tinted(y="#c8ecff", o="#4c98d8")
        used = {c for f in cold.frames(12)[0] for row in f for c in row if c}
        self.assertEqual(used, {"#c8ecff", "#4c98d8"})

    def test_things_fall_to_the_floor_and_stay_above_it(self):
        effect = Effect((Burst(("o",), count=12, life=(1, 1), way=(60, 120), speed=(60, 90), pull=300, floor=6),), COLORS, line=None)
        frames, (_, y) = effect.frames(20)
        self.assertTrue(all(not any(row) for f in frames for row in f[y + 8:]))


class TrailTests(unittest.TestCase):
    cut = Trail(arc(26, 120, -50), arc(8, 120, -50), "yo", time=0.1, keep=0.3, fade=0.7, taper=(0.5, 0.2), rough=0.8)

    def test_the_tail_goes_after_the_head(self):
        line = Trail(((0, 0), (40, 0)), None, "yo", width=3, time=0.4, keep=0.2, rush=1)
        spread = [sorted(x for x, _ in _swept(line, t)) for t in (0.1, 0.3, 0.55)]
        self.assertLess(spread[0][-1], spread[1][-1])
        self.assertLess(spread[0][0], spread[1][0])
        self.assertGreater(spread[2][0], 20)
        self.assertEqual(_swept(line, 0.61), {})

    def test_a_cut_is_a_crescent(self):
        """가운데가 두껍고 처음과 끝은 뾰족하다."""
        dots = _swept(self.cut, 0.12)
        thick = lambda angle: sum(any((round(x), round(y)) in dots for x, y in (arc(r, angle, angle)(0),)) for r in range(6, 28))
        self.assertGreater(thick(35), thick(110) + 4)
        self.assertGreater(thick(35), 9)

    def test_no_crumbs_are_left(self):
        for trail in (self.cut, Trail(gust(40, 6), None, "yo", width=2, time=0.8, keep=0.4, rush=1, fade=0, nose=0.1)):
            for k in range(1, 30):
                left = set(_swept(trail, k / 24))
                while left:
                    group, stack = 0, [left.pop()]
                    while stack:
                        x, y = stack.pop()
                        group += 1
                        for near in [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (x + i, y + j) in left]:
                            left.discard(near)
                            stack.append(near)
                    self.assertGreaterEqual(group, 4)

    def test_a_ring_splits_into_back_and_front(self):
        ring = lambda half: set(_swept(Trail(arc(20, 180, -180, 0.3), None, "y", width=2, time=0.1, keep=9, half=half), 0.2))
        back, front = ring("back"), ring("front")
        self.assertLess(max(y for _, y in back), 2)
        self.assertGreater(min(y for _, y in front), -2)
        self.assertTrue(ring("") <= back | front)

    def test_a_ring_above_the_ground_splits_at_its_own_middle(self):
        ring = lambda half: _swept(Trail(arc(20, 180, -180, 0.3, at=(0, -40)), None, "y", width=2, time=0.1, keep=9, half=half), 0.2)
        self.assertTrue(ring("back") and ring("front"))

    def test_no_frame_of_a_cut_is_empty(self):
        self.assertTrue(all(any(any(row) for row in frame) for frame in Effect((self.cut,), COLORS).frames(12)[0]))

    def test_a_path_goes_through_every_point(self):
        points = ((0, 0), (10, -8), (30, 4), (44, 0))
        for k, point in enumerate(points):
            for got, want in zip(curve(points)(k / 3), point):
                self.assertAlmostEqual(got, want)

    def test_one_dot_lines_have_no_corners(self):
        dots = _swept(Trail(arc(14, 0, 200), None, "y", width=1, time=0.1, keep=9), 0.2)
        for x, y in dots:
            self.assertFalse(any((x + i, y) in dots and (x, y + j) in dots and (x + i, y + j) not in dots and sum((x + a, y + b) in dots for a in (-1, 0, 1) for b in (-1, 0, 1)) == 3 for i in (-1, 1) for j in (-1, 1)), (x, y))

    def test_a_steady_trail_closes(self):
        ring = Effect((Trail(arc(16, 90, -270, 0.3), None, "yo", width=3, time=0.5, keep=0.4, rush=1),), COLORS, steady=0.5)
        self.assertEqual(ring.canvas(0.1, (20, 10, 20, 10)), ring.canvas(0.6, (20, 10, 20, 10)))

    def test_bits_fall_along_the_way(self):
        path = ((0, 0), (60, 0))
        early, late = ([x for x, *_ in Effect((Burst(BITS, count=20, speed=(0, 0), life=(0.1, 0.1), along=path, over=1.0),), COLORS).pieces(t)] for t in (0.15, 0.9))
        self.assertLess(max(early), min(late))

if __name__ == "__main__":
    unittest.main()
