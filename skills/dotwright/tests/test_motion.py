"""움직임을 재고, 영상에서 읽고, 움직이는 부품이 이어지는가."""
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

from dotwright import *
from dotwright import film, motion
from dotwright.render import render

FFMPEG = shutil.which("ffmpeg")
W, H = 64, 48


def slide(at, size=8):
    """네모 하나가 옮겨 다니는 장들. 구석마다 한 도트씩 느리게 움직이는 것이 있다."""
    out = np.full((len(at), H, W, 3), 90, np.uint8)
    for k, x in enumerate(at):
        out[k, 20:20 + size, int(x):int(x) + size] = (240, 200, 90)
        out[k, 2:5, 4 + (k // 4) % 2:8 + (k // 4) % 2] = 40
        out[k, 40:43, 54 + (k // 5) % 2:58 + (k // 5) % 2] = 40
    return out


class WatchTests(unittest.TestCase):
    def test_a_closed_loop_passes(self):
        t = np.arange(20) / 20
        self.assertEqual(motion.watch(slide(np.rint(28 + 8 * np.sin(2 * np.pi * t))), 10), [])

    def test_a_jump_at_the_seam_is_named(self):
        self.assertIn("이어지지 않습니다", "\n".join(motion.watch(slide(np.linspace(4, 40, 20)), 10)))

    def test_boiling_dots_are_named(self):
        frames = slide(np.full(20, 28))
        dots = np.random.default_rng(1).random((20, H, W)) < 0.5
        dots[:, ::2], dots[:, :, ::2] = False, False
        frames[dots] = 200
        self.assertIn("끓어", "\n".join(motion.watch(frames, 10)))

    def test_a_flash_is_named_and_a_slow_fade_is_not(self):
        frames = slide(np.rint(28 + 8 * np.sin(2 * np.pi * np.arange(20) / 20)))
        flash = frames.copy()
        flash[10:12] = 255 - flash[10:12]
        self.assertIn("한꺼번에", "\n".join(motion.watch(flash, 10)))
        fade = np.clip(frames + (12 * np.sin(2 * np.pi * np.arange(20) / 20))[:, None, None, None], 0, 255).astype(np.uint8)
        self.assertNotIn("한꺼번에", "\n".join(motion.watch(fade, 10)))

    def test_a_still_picture_is_named(self):
        self.assertEqual(motion.watch(np.zeros((8, 8, 8, 3), np.uint8), 10), ["움직이는 것이 하나도 없습니다."])

    def test_the_strip_shows_moments_and_heat(self):
        frames = slide(np.linspace(4, 40, 20))
        self.assertEqual(motion.strip(frames, 1, 4, [0, 5, 10]).shape, (H + 8, 4 * (W + 4) + 4, 3))


@unittest.skipUnless(FFMPEG, "ffmpeg가 없습니다")
class OnceTests(unittest.TestCase):
    """한 번 일어나는 일과 그것을 그리는 부품."""

    def test_pick_and_within_share_a_named_time(self):
        at = lambda t: Clock(t, 4.0)
        poses = (0, "잔다"), (2.0, "본다"), (3.2, "잔다")
        self.assertEqual([at(t).pick(*poses) for t in (0, 1.9, 2.0, 3.1, 3.2)], ["잔다", "잔다", "본다", "본다", "잔다"])
        self.assertEqual(at(0.5).pick((1.0, "a"), (3.0, "b")), "b")  # 처음 때보다 이르면 지난 바퀴의 끝이다
        self.assertIsNone(at(1.0).within(2.0, 3.0))
        self.assertAlmostEqual(at(2.5).within(2.0, 3.0), 0.5)
        self.assertAlmostEqual(at(0.25).within(3.75, 4.75), 0.5)     # 이음매를 넘어간다

    def test_a_ring_is_born_once(self):
        def drawn(t):
            layer = Scene(80, 60, clock=Clock(t, 4.0), sky=Sky(stops=((0, "#405080"), (1, "#405080")))).layer("water")
            rings(layer, 40, 30, "#ffffff", reach=20, born=2.0, life=1.0)
            return int(layer.mask.sum())
        self.assertEqual([drawn(1.9), drawn(3.9)], [0, 0])
        self.assertGreater(drawn(2.6), drawn(2.1))

    def test_ripples_lie_down_near_and_far(self):
        scene = Scene(240, 160, clock=Clock(1.0, 4.0), sky=Sky(stops=((0, "#405080"), (1, "#405080"))))
        layer = scene.layer("water")
        swell(layer, rect(0, 80, 240, 80), "#304070", "#506090")
        for rows in (slice(82, 100), slice(130, 158)):
            on = layer.mask[rows]
            self.assertGreater(on.mean(), 0.05)
            across, down = (on[:, 1:] != on[:, :-1]).mean(), (on[1:] != on[:-1]).mean()
            self.assertGreater(down, across * 2.5)  # 옆으로 이어지고 위아래로 끊긴다

    def test_a_cloud_has_thin_ends_and_no_crumbs(self):
        for seed in range(6):
            layer = Scene(140, 60, sky=Sky(stops=((0, "#405080"), (1, "#405080")))).layer("dusk")
            cloud(layer, 20, 40, 96, 9, "#8c649c", "#f49c90", seed)
            tall = layer.mask.sum(0)[20:116]
            self.assertLessEqual(max(tall[:4].max(), tall[-4:].max()), 2)
            self.assertGreater(tall.max(), 7)
            low = np.where(layer.mask.any(0), 59 - layer.mask[::-1].argmax(0), 0)[20:116]
            edges = np.flatnonzero(np.diff(low)) + 1
            self.assertTrue(all(b - a > 1 for a, b in zip(edges, edges[1:])))  # 밑면에 한 도트짜리 혹이 없다

    def test_leaning_keeps_the_seat(self):
        art = "\n".join(["ttttt"] * 10)
        left = lambda text: [line.index("t") for line in text.split("\n")]
        for push in (2, -2):
            at = left(lean(art, push))
            steps = [b - a for a, b in zip(at, at[1:])]
            self.assertEqual(at[0] - at[-1], push)
            self.assertTrue(all(s * push <= 0 and abs(s) <= 1 for s in steps))  # 한쪽으로만, 한 도트씩
        self.assertEqual(len(set(left(lean(art, 2, fixed=3))[-4:])), 1)

    def test_a_stroke_never_breaks(self):
        for middle in ((20, 4), (30, 12), (10, 30)):
            canvas = stroke(blank(50, 40), [(4, 36), middle, (46, 6)], "#2a1c30")
            on = {(x, y) for y, row in enumerate(canvas) for x, c in enumerate(row) if c}
            run, seen = [(4, 36)], {(4, 36)}
            for x, y in run:
                near = {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} & on - seen
                seen |= near
                run += near
            self.assertEqual(seen, on)
            self.assertIn((46, 6), on)

    def test_tilt_moves_columns_whole(self):
        self.assertEqual(tilt("ab\ncd", 1), "a.\ncb\n.d")
        self.assertEqual(sorted(tilt("abc\ndef", 2).replace(".", "").replace("\n", "")), sorted("abcdef"))


class ClipTests(unittest.TestCase):
    def test_reads_when_it_holds_and_when_it_moves(self):
        at = [10] * 10 + list(np.linspace(10, 40, 6)) + [40] * 10 + list(np.linspace(40, 10, 4))
        still_ = np.full((30, H, W, 3), 60, np.uint8)
        for k, x in enumerate(at):
            still_[k, 20:30, int(x):int(x) + 8] = (240, 220, 90)
        with tempfile.TemporaryDirectory() as folder:
            film.save(Path(folder) / "a.gif", still_, 10, 4)
            frames, fps = motion.read(Path(folder) / "a.gif")
        self.assertEqual((len(frames), round(fps)), (30, 10))
        keys, lines = motion.study(frames, fps)
        text = "\n".join(lines)
        self.assertGreaterEqual(text.count("멈춤"), 2)
        self.assertGreaterEqual(text.count("가장 빠른 때"), 2)
        self.assertTrue(set(keys) <= set(range(30)))

    def test_two_movers_and_the_ever_moving_water_are_told_apart(self):
        frames = np.full((40, 96, 128, 3), 60, np.uint8)
        for k in range(40):
            frames[k, 84:92, (np.arange(0, 128, 8) + 3 * k) % 128] = 150  # 늘 흐르는 물
            nod = 6 if 10 <= k < 20 else 0
            frames[k, 20 + nod:36 + nod, 20:36] = (240, 220, 90)
            dip = 5 * (k % 2) if 26 <= k < 34 else 0
            frames[k, 40 + dip:48 + dip, 100:108] = (230, 80, 70)
        text = "\n".join(motion.study(frames, 10)[1])
        self.assertIn("늘 움직이는 둘레: 아래", text)
        self.assertRegex(text, r"나\(0\.90초\) → 가\(2\.60초\)")

    def test_says_what_is_wrong_with_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.mp4").write_text("그림이 아니다")
            with self.assertRaisesRegex(ValueError, "읽지 못했습니다"):
                motion.read(Path(folder) / "a.mp4")
        with self.assertRaises(FileNotFoundError):
            motion.read("없는.mp4")


class ClockTests(unittest.TestCase):
    def test_beat_holds_each_value_for_its_share(self):
        loop = Loop(4, 10)
        seen = [loop.at(k).beat((3, "a"), (1, "b")) for k in range(loop.frames)]
        self.assertEqual((seen.count("a"), seen.count("b")), (30, 10))

    def test_blend_closes_and_stays(self):
        stops = (0.0, dict(a=0.0, c="#000000")), (0.5, dict(a=1.0, c="#ffffff")), (0.7, dict(a=1.0, c="#ffffff"))
        at = lambda t: Clock(t * 4, 4).blend(*stops)
        self.assertEqual((at(0)["c"], at(0.5)["c"], at(0.6)["c"]), ("#000000", "#ffffff", "#ffffff"))
        self.assertAlmostEqual(at(0.9999)["a"], 0, places=3)
        self.assertAlmostEqual(at(0.25)["a"], 0.5)

    def test_mix_reaches_into_lights(self):
        a, b = Bulb(0, 0, 0, "#ff0000", 10, 0.0), Bulb(10, 0, 0, "#ff0000", 30, 2.0)
        half = mix(a, b, 0.5)
        self.assertEqual((half.x, half.reach, half.strength, half.color), (5, 20, 1.0, "#ff0000"))
        with self.assertRaisesRegex(ValueError, "수를 맞추세요"):
            mix((1, 2), (1,), 0.5)


class LifeTests(unittest.TestCase):
    def scene(self, clock):
        scene = Scene(96, 64, clock=clock, sky=Sky(stops=((0, "#8090c0"), (1, "#8090c0"))), light=Light(key_intensity=0, occlusion=0, bloom=0))
        flock(scene.layer("birds"), 10)
        hang = scene.layer("hang")
        self.at = pendulum(hang, 70, 0, 14, ".yy.\nyyyy\nyyyy\n.yy.", {"y": "#f0c060"}, phase=0.2)
        lake = rect(0, 40, 96, 24)
        water = scene.layer("water")
        water.paint(lake, Material(ramp("#4060a0", steps=1), base=0, unlit=True))
        rings(water, 40, 52, "#c0d0f0", within=lake)
        return scene

    def test_parts_move_and_come_back(self):
        loop = Loop(3, 8)
        shots = [render(self.scene(loop.at(k))).image for k in (0, 5, 11, loop.frames)]
        np.testing.assert_array_equal(shots[0], shots[3])
        self.assertFalse(np.array_equal(shots[0], shots[1]))

    def test_rings_stay_in_the_water_and_leave_no_crumbs(self):
        image = render(self.scene(Clock(1.0, 3))).image
        light = (image[..., 0] > 170) & (image[..., 2] > 220)
        self.assertTrue(light.any())
        self.assertGreaterEqual(np.nonzero(light)[0].min(), 40)

    def test_flicker_holds_a_level(self):
        loop = Loop(3, 12)
        seen = [flicker(loop.at(k), 9) for k in range(loop.frames)]
        self.assertEqual(len(set(seen)), 9)
        self.assertTrue(all(0.8 < v <= 1 for v in seen))


class ReflectedFigureTests(unittest.TestCase):
    def test_a_put_figure_is_upside_down_in_the_pond(self):
        from dotwright.stage import Stage
        scene = Scene(40, 40, sky=Sky(stops=((0, "#202020"), (1, "#202020"))), light=Light(key_intensity=0, occlusion=0, bloom=0))
        lake = rect(0, 20, 40, 20)
        water = scene.layer("water")
        water.paint(lake, Material(ramp("#304060", steps=1), base=0, unlit=True))
        water.set_mirror(lake, 20, strength=0.6)
        image = render(scene).image
        stage = Stage(image.copy(), scene, scene.clock)
        stage.put([["#ff0000"] * 9] * 3 + [["#00ff00"] * 9] * 3, 20, 20, light=1, water=20)
        out = stage.finish().astype(int)
        self.assertGreater(out[21, 20, 1], out[21, 20, 0])  # 물가에는 발(초록)이, 아래에는 머리(빨강)가 온다
        self.assertGreater(out[24, 20, 0], out[24, 20, 1])
