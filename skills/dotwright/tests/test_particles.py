"""파티클."""
import unittest

from dotwright import Burst, Effect, Flip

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


if __name__ == "__main__":
    unittest.main()
