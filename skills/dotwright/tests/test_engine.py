import json
import re
import runpy
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

import numpy as np

from dotwright import *
from dotwright import bundle, material, palette, png, twins
from dotwright.clock import MAX_FRAMES
from dotwright.light import irradiance, normals
from dotwright.render import develop, journey, offset, shoot

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "works"))  # 장면이 곁의 인물 파일을 불러온다

SCENES = Path(__file__).resolve().parents[3] / "works"
GREY = Material(ramp("#808080", "#808080", steps=3))
PLANES = ramp("#1d5660", "#34905e", "#74c65c", "#c6f580", steps=4)


def flat_layer(w=60, h=60, **options):
    layer = Layer(w, h, "test", **options)
    layer.paint(rect(0, 0, w, h), GREY)
    return layer


def piece_sizes(index, wrap=False):
    """상하좌우로 이어진 같은 번호 조각마다의 도트 수. 검사 대상과 다른 방법으로 센다."""
    h, w = index.shape
    left, sizes = set(np.ndindex(h, w)), []
    while left:
        stack, size = [left.pop()], 0
        while stack:
            y, x = stack.pop()
            size += 1
            for b, a in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                spot = (b, a % w if wrap else a)
                if spot in left and index[spot] == index[y, x]:
                    left.remove(spot)
                    stack.append(spot)
        sizes.append(size)
    return sizes


def lit_by(layer, lamp):
    """등불 하나만 켰을 때의 밝기."""
    dark = Light(ambient=0, key_intensity=0, bands=0)
    return irradiance(layer, dark, [lamp])[0].sum(axis=-1)


class PlaneTests(unittest.TestCase):
    def crown(self, azimuth):
        layer = Layer(80, 60, "test", light=Light(azimuth=azimuth, elevation=34))
        foliage(layer, [(30, 30, 16), (50, 30, 16)], Material(PLANES, base=0), seed=1)
        return layer

    def test_foliage_is_made_of_a_few_flat_colours(self):
        layer = self.crown(142)
        self.assertEqual(len(np.unique(layer.albedo[layer.mask], axis=0)), 4)

    def test_the_bright_plane_faces_the_sun(self):
        for azimuth, side in ((142, -1), (38, 1)):
            layer = self.crown(azimuth)
            ys, xs = np.nonzero((layer.albedo == PLANES[3]).all(axis=-1))
            self.assertGreater((xs.mean() - 40) * side, 2)
            self.assertLess(ys.mean(), 30)  # 하늘빛도 위에서 온다


class CragTests(unittest.TestCase):
    def wall(self, **options):
        layer = Layer(160, 80, "test", **options)
        for seed, shape in enumerate((rect(0, 0, 160, 80), rect(0, 50, 160, 30))):
            crag(layer, shape, Material(PLANES, base=0), size=20, seed=seed)
        return layer

    def test_one_face_has_one_colour_and_one_brightness(self):
        layer = self.wall()
        light = irradiance(layer, Light(bands=0), [Lamp(70, 30, "#ffa040", radius=90, intensity=3, z=20)])[0]
        for face in np.unique(layer.face):
            on = layer.face == face
            self.assertEqual(len(np.unique(layer.albedo[on], axis=0)), 1)
            self.assertLess(np.ptp(light[on], axis=0).max(), 1e-9)
        self.assertGreater(len(np.unique(light.round(6), axis=1)), 10)  # 면끼리는 다르다

    def test_the_wall_continues_across_the_seam(self):
        z = self.wall(wrap=True).z
        steps = np.abs(z - np.roll(z, 1, axis=1)).max(axis=0)
        self.assertLessEqual(steps[0], steps[1:].max())
        self.assertGreater(np.abs(self.wall().z[:, 0] - self.wall().z[:, -1]).max(), steps[1:].max())  # 이어지지 않는 벽은 어긋난다

    def test_loose_crumbs_do_not_float(self):
        layer = Layer(80, 60, "test")
        crag(layer, rect(0, 40, 80, 20) | rect(30, 10, 4, 1), Material(PLANES, base=0), size=20)
        self.assertFalse(layer.mask[:30].any())
        self.assertTrue(layer.mask[45:].all())


class BoulderTests(unittest.TestCase):
    def stone(self, seed=0, w=40, h=24, **options):
        layer = Layer(80, 80, "test")
        boulder(layer, 40, 40, w, h, Material(PLANES, base=0), seed=seed, **options)
        return layer

    def test_no_two_stones_share_an_outline(self):
        stones = [self.stone(seed).mask for seed in range(12)]
        for k, a in enumerate(stones):
            for b in stones[:k]:
                self.assertLess((a & b).sum() / (a | b).sum(), 0.95)

    def test_a_stone_is_one_block_cut_into_flat_faces(self):
        for seed in range(12):
            layer = self.stone(seed)
            edges = np.diff(np.pad(layer.mask, ((0, 0), (1, 1))).astype(int), axis=1)
            self.assertLessEqual((edges == 1).sum(axis=1).max(), 1)  # 줄마다 끊기지 않는다
            self.assertGreaterEqual(len(np.unique(layer.albedo[layer.mask], axis=0)), 3)

    def test_a_long_stone_leans_the_way_it_is_told(self):
        for lean, way in ((30, 1), (-30, -1)):
            ys, xs = np.nonzero(self.stone(3, w=50, h=12, lean=lean).mask)
            self.assertGreater(way * np.corrcoef(xs, ys)[0, 1], 0.5)


class TwinTests(unittest.TestCase):
    STONE = Material(PLANES, base=0)

    def found(self, draw, count=6):
        scene = Scene(320, 120, sky=Sky(stops=((0.0, "#4a7ab0"), (1.0, "#ffe0a8"))))
        layer = scene.layer("play")
        for k in range(count):
            draw(layer, 30 + 50 * k, k)
        return twins.check(scene)

    def test_the_same_stone_in_another_place_and_size_is_caught(self):
        self.assertTrue(self.found(lambda layer, x, k: boulder(layer, x, 60, 32 + 4 * k, 24 + 3 * k, self.STONE, seed=5), 2))

    def test_one_way_of_drawing_is_caught_even_when_no_pair_is_a_copy(self):
        def dome_like(layer, x, k):  # 시드는 달라도 언제나 반원인 바위
            with layer.thing("dome"):
                layer.paint(ellipse(x, 80, 18 + k, 15) - rect(0, 80, 320, 40), Material(PLANES, facets(6), base=0), seed=k)
        self.assertTrue(any("한 가지 모양" in line for line in self.found(dome_like)))

    def test_our_own_props_do_not_repeat(self):
        for draw in (lambda layer, x, k: boulder(layer, x, 60, 36, 24, self.STONE, 40 * k, 5 + k % 3, seed=k),
                     lambda layer, x, k: rock(layer, x, 90, 36 - 3 * k, 20, self.STONE, seed=k),
                     lambda layer, x, k: bush(layer, x, 60, 17, 10, self.STONE, seed=60 + k),
                     lambda layer, x, k: conifer(layer, x, 100, 60 + 5 * k, 30, self.STONE, seed=40 + k)):
            self.assertEqual(self.found(draw), [])

    def test_a_tree_counts_as_one_thing(self):
        layer = Layer(160, 150, "test")
        tree(layer, 80, 140, 84, 50, self.STONE, self.STONE, self.STONE, seed=1)
        self.assertEqual([kind for kind, _ in layer.things], ["tree"])


class PassingOnTests(unittest.TestCase):
    """부품이 받은 것을 말없이 버리지 않는가."""
    def test_plants_and_rocks_keep_what_the_material_says(self):
        glowing = Material(PLANES, unlit=True)
        for draw in (lambda l: conifer(l, 40, 70, 50, 30, glowing), lambda l: bush(l, 40, 50, 16, 10, glowing), lambda l: rock(l, 40, 70, 30, 20, glowing)):
            layer = Layer(80, 80, "test")
            draw(layer)
            self.assertTrue(layer.mask.any())
            self.assertTrue(layer.unlit[layer.mask].all())

    def test_beam_takes_a_layer_or_its_name_and_refuses_strangers(self):
        def look(after):
            scene = Scene(40, 30, sky=Sky(stops=((0, "#202040"), (1, "#202040"))))
            layer = scene.layer("play")
            layer.paint(rect(0, 20, 40, 10), GREY)
            scene.beams.append(Beam(rect(5, 5, 10, 10), "#ffffff", 0.3, layer if after is None else after))
            return render(scene).image
        self.assertTrue(np.array_equal(look(None), look("play")))
        self.assertGreater(int(look("play")[8, 8].sum()), int(look("play")[8, 30].sum()))
        with self.assertRaisesRegex(ValueError, "빛줄기"):
            look("plya")

    def test_spill_takes_a_shape_of_any_size(self):
        ground = rect(0, 30, 60, 30)
        pool = spill((60, 40), (30, 34, 20, 8), within=ground)
        self.assertTrue(pool.mask.any())
        self.assertFalse(pool.mask[:30].any())


class TreeTests(unittest.TestCase):
    TRUNK = ramp("#201010", "#a06040")

    def grown(self, seed):
        layer = Layer(160, 150, "test")
        tree(layer, 80, 140, 84, 50, Material(PLANES, base=0), Material(PLANES[:2], base=0), Material(self.TRUNK, base=0.5), seed=seed)
        return layer

    def test_every_seed_grows_a_lopsided_tree_of_its_own(self):
        crowns = [self.grown(seed).mask[:80] for seed in range(4)]
        for k, crown in enumerate(crowns):
            self.assertGreater((crown ^ crown[:, ::-1]).sum() / crown.sum(), 0.08)  # 뒤집으면 겹치지 않는다
            for other in crowns[:k]:
                self.assertGreater((crown ^ other).sum() / crown.sum(), 0.08)
        self.assertTrue((self.grown(2).albedo == self.grown(2).albedo).all())

    def test_branches_show_between_the_trunk_and_the_leaves(self):
        for seed in range(4):
            layer = self.grown(seed)
            wood = (layer.albedo[..., None, :] == self.TRUNK).all(axis=-1).any(axis=-1) & layer.mask
            ys = np.nonzero(wood)[0]
            self.assertLess(ys.min(), 140 - 84 * 0.55)  # 줄기가 갈라지는 곳보다 위에도 나무가 보인다


class Recorder:
    """칠한 도형을 차례로 적어 두는 가짜 레이어."""
    def __init__(self):
        self.shapes = []

    def paint(self, shape, material, z=0.0, form=None, seed=0, glow=0.0, uv=None, plane=False, keep=False):
        if not keep:  # 부재 사이의 틈은 세지 않는다
            self.shapes.append(shape)


class BuildingTests(unittest.TestCase):
    def rows(self, build):
        """줄마다 놓인 조각의 (왼쪽 끝, 폭). 줄 전체를 까는 바탕은 뺀다."""
        layer, rows = Recorder(), {}
        build(layer)
        for shape in layer.shapes:
            rows.setdefault(shape.y, []).append((shape.x, shape.w))
        return [pieces[1:] for y, pieces in sorted(rows.items(), reverse=True)]

    def check(self, rows, unit):
        for pieces in rows:
            for x, w in pieces[1:-1]:
                self.assertAlmostEqual(w, unit, delta=1)  # 끝이 아닌 것은 온전하다
            for x, w in (pieces[0], pieces[-1]):
                self.assertLess(min(abs(w - unit), abs(w - unit / 2)), 1.5)  # 끝은 온전하거나 반 장이다
        for low, high in zip(rows, rows[1:]):
            seams = {x for x, _ in low[1:]}
            self.assertFalse(any(x + d in seams for x, _ in high[1:] for d in (-1, 0, 1)))  # 이음매가 위아래로 이어지지 않는다

    def test_stones_are_whole_and_staggered(self):
        self.check(self.rows(lambda s: courses(s, 10, 90, 98, 5, GREY, block=(11, 6))), 98 / 9 - 1)  # 1은 줄눈

    def test_shakes_are_whole_and_staggered(self):
        self.check(self.rows(lambda s: shakes(s, 100, 90, 6, 15, GREY, width=(120, 120))), 8)

    def test_logs_cross_at_both_corners(self):
        layer = Recorder()
        logs(layer, 20, 90, 96, 7, GREY, GREY)
        walls = [s for s in layer.shapes if s.w > 90]
        self.assertEqual(len(walls), 7)
        self.assertTrue(all(s.x < 20 and s.x + s.w > 116 for s in walls))  # 통나무가 모서리 밖으로 나온다


class ShapeTests(unittest.TestCase):
    def test_polygon_matches_rect(self):
        self.assertTrue(polygon((2, 3), (8, 3), (8, 7), (2, 7)).mask.all())
        self.assertEqual(polygon((2, 3), (8, 3), (8, 7), (2, 7)).mask.shape, (4, 6))

    def test_combining_keeps_screen_position(self):
        cut = rect(0, 0, 10, 4) - rect(5, 0, 9, 4)
        ys, xs = np.nonzero(cut.mask)
        self.assertEqual((xs.min() + cut.x, xs.max() + cut.x, ys.max() + cut.y), (0, 4, 3))

    def test_painting_outside_the_frame_is_clipped(self):
        layer = Layer(10, 10, "test")
        layer.paint(rect(-5, -5, 8, 8), GREY)
        layer.paint(rect(40, 40, 8, 8), GREY)
        self.assertEqual(layer.mask.sum(), 9)


class LightTests(unittest.TestCase):
    def test_normals_face_away_from_higher_ground(self):
        z = np.tile(np.arange(20.0), (20, 1)) * 0.3  # 오른쪽으로 올라가는 비탈은 왼쪽을 본다
        self.assertLess(normals(z)[10, 10, 0], 0)

    def test_key_casts_shadow_on_the_far_side(self):
        layer = flat_layer()
        layer.paint(rect(28, 20, 4, 20), GREY, z=10)
        shadow = irradiance(layer, Light(azimuth=0, elevation=45), [])[1]["shadow"]
        self.assertLess(shadow[30, 24], 0.1)   # 해는 오른쪽에 있으므로 왼쪽이 그늘
        self.assertGreater(shadow[30, 36], 0.9)
        self.assertGreater(shadow[30, 5], 0.9)  # 높이 10의 그림자는 10도트쯤에서 끝난다

    def test_lamp_is_blocked_by_a_wall_and_fades(self):
        lamp = Lamp(15, 30, "#ffffff", radius=50, z=8)
        open_, walled = flat_layer(), flat_layer()
        walled.paint(rect(28, 0, 3, 60), GREY, z=30)
        self.assertGreater(lit_by(open_, lamp)[30, 40], 0)
        self.assertLess(lit_by(walled, lamp)[30, 40], lit_by(open_, lamp)[30, 40] * 0.05)
        self.assertGreater(lit_by(open_, lamp)[30, 20], lit_by(open_, lamp)[30, 45])

    def test_lamp_does_not_reach_a_distant_layer(self):
        lamp = Lamp(30, 30, "#ffffff", radius=50)
        self.assertEqual(lit_by(flat_layer(depth=300), lamp).max(), 0)


class PaletteTests(unittest.TestCase):
    def test_few_colours_are_kept(self):
        colors = np.array([rgb("#000000"), rgb("#ffffff"), rgb("#ff0000")])
        self.assertEqual(len(palette.build(np.repeat(colors, 50, axis=0), 63)), 3)

    def test_small_pieces_join_their_surroundings(self):
        index = np.zeros((12, 12), int)
        index[2, 2] = 1  # 외톨이
        index[5, 5], index[6, 6] = 1, 1  # 모서리만 닿은 둘
        index[9, 2:5] = 1  # 세 도트
        index[9, 7:11] = 1  # 네 도트부터는 그림이다
        keep = np.zeros((12, 12), bool)
        table = ramp("#101010", "#f0f0f0")
        out = palette.tidy(index, keep, table)
        self.assertEqual([tuple(p) for p in np.argwhere(out == 1)], [(9, x) for x in range(7, 11)])
        keep[2, 2] = True  # 별은 남긴다
        self.assertEqual(palette.tidy(index, keep, table)[2, 2], 1)

    def test_a_small_thing_survives_only_when_asked(self):
        for keep in (False, True):
            scene = Scene(40, 40, sky=Sky(stops=((0, "#203040"), (1, "#203040"))))
            layer = scene.layer("play")
            layer.paint(rect(0, 0, 40, 40), GREY)
            layer.paint(rect(20, 20, 1, 2), Material(ramp("#ff4020", "#ff4020", steps=3)), keep=keep)
            image = render(scene).image
            self.assertEqual(bool((image[20:22, 20] != image[20:22, 23]).any()), keep)

    def test_holes_are_filled_and_crumbs_are_dropped(self):
        index = np.full((10, 10), -1)
        index[1:6, 1:6] = 0
        index[3, 3] = -1  # 구멍
        index[8, 8] = 0  # 허공의 부스러기
        out = palette.tidy(index, np.zeros((10, 10), bool), ramp("#101010", "#f0f0f0"))
        self.assertEqual((out[3, 3], out[8, 8]), (0, -1))

    def test_nothing_small_is_left_anywhere(self):
        rng = np.random.default_rng(3)
        table = ramp("#203040", "#80a060", "#f0e0c0", steps=5)
        for wrap in (False, True):
            out = palette.tidy(rng.integers(-1, 5, (24, 40)), np.zeros((24, 40), bool), table, wrap=wrap)
            self.assertGreaterEqual(min(piece_sizes(out, wrap)), 4)

    def test_a_thin_twig_is_not_eaten_by_the_sky(self):
        index = np.zeros((9, 9), int)
        for k in range(1, 8):
            index[k, k], index[k, k - 1] = 1 + k % 2, 1 + k % 2  # 두 가지 갈색이 번갈아 나오는 비스듬한 가지
        table = np.stack([ramp(c, c)[0] for c in ("#a0c0d8", "#4a3020", "#5c3c28")])
        out = palette.tidy(index, np.zeros((9, 9), bool), table)
        self.assertGreater((out[index > 0] > 0).mean(), 0.8)

    def test_a_lonely_dot_beside_an_object_stays_background(self):
        index = np.zeros((7, 7), int)
        index[:4] = 2  # 위쪽은 나무 난간, 아래는 하늘
        index[4, 2:5] = 0, 1, 0  # 난간 바로 밑에 조금 밝은 하늘 도트 하나
        index[5, 2:5] = 0, 3, 3
        table = np.stack([ramp(c, c)[0] for c in ("#88a0a8", "#90a8b0", "#4a3020", "#98b0b8")])
        out = palette.tidy(index, np.zeros((7, 7), bool), table)
        self.assertNotEqual(out[4, 3], 2)


class PngTests(unittest.TestCase):
    def test_pixels_survive(self):
        image = np.random.default_rng(1).integers(0, 256, (5, 7, 4), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.png"
            png.write(path, image, scale=2)
            data = path.read_bytes()
        w, h = struct.unpack(">II", data[16:24])
        start = data.index(b"IDAT")
        size = struct.unpack(">I", data[start - 4:start])[0]
        rows = np.frombuffer(zlib.decompress(data[start + 4:start + 4 + size]), np.uint8).reshape(h, 1 + w * 4)
        self.assertTrue((rows[:, 1:].reshape(h, w, 4)[::2, ::2] == image).all())


class ClockTests(unittest.TestCase):
    def test_rounded_times_start_on_their_own_frame(self):
        clock = Clock(35 / 12, 5)  # 2.9167초. 사람은 2.92로 적는다
        self.assertEqual(clock.pick((0, "a"), (2.92, "b")), "b")
        self.assertEqual(clock.within(2.92, 3.4), 0)
        self.assertEqual(Clock(34 / 12, 5).pick((0, "a"), (2.92, "b")), "a")

    def test_every_motion_returns_to_its_start(self):
        x = np.arange(200)
        for phase in (0, 0.37):
            for time in (0, 1.3):
                a, b = Clock(time, 4), Clock(time + 4, 4)
                np.testing.assert_allclose(a.wave(3, phase), b.wave(3, phase), atol=1e-9)
                np.testing.assert_allclose(a.cycle(2, phase), b.cycle(2, phase), atol=1e-9)
                np.testing.assert_allclose(a.noise(x / 7, 0, 5, phase), b.noise(x / 7, 0, 5, phase), atol=1e-9)

    def test_noise_changes_smoothly_across_the_seam(self):
        x = np.arange(400) / 5
        steps = [np.abs(Clock(t / 100, 4).noise(x, 0, 4) - Clock((t + 1) / 100, 4).noise(x, 0, 4)).max() for t in range(390, 410)]
        self.assertLess(max(steps), 0.03)

    def test_phase_is_only_a_different_start(self):
        self.assertAlmostEqual(Clock(1.0, 4).cycle(1, 0.25), Clock(2.0, 4).cycle(1))

    def test_motion_that_cannot_loop_is_rejected(self):
        with self.assertRaises(ValueError):
            Clock().wave(1.5)
        with self.assertRaises(ValueError):
            Loop(seconds=0.25, fps=10)

    def test_long_loops_are_only_refused_for_unity(self):
        loop = Loop(seconds=MAX_FRAMES + 1, fps=1)
        self.assertEqual(loop.frames, MAX_FRAMES + 1)
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(ValueError):
            bundle.write(Path(folder), "long", Scene(8, 8, Sky(stops=((0, "#000000"), (1, "#000000")))), {"play": np.zeros((loop.frames, 8, 8, 4), np.uint8)}, 1)


class AnimatedPngTests(unittest.TestCase):
    def test_frames_can_be_rebuilt_from_the_changed_areas(self):
        rng = np.random.default_rng(3)
        index = np.repeat(rng.integers(0, 4, (1, 9, 12), dtype=np.uint8), 4, axis=0)
        index[1, 2:4, 5:9] = 3
        index[3] = rng.integers(0, 4, (9, 12))  # 2번은 1번과 다르고 3번은 전부 다르다
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.png"
            png.write_animation(path, index, np.zeros((4, 3), np.uint8), fps=10)
            data = path.read_bytes()[8:]
        canvas, frames, order, area = np.zeros((9, 12), np.uint8), [], [], None
        while data:
            size, tag = struct.unpack(">I4s", data[:8])
            body, data = data[8:8 + size], data[12 + size:]
            if tag == b"fcTL":
                number, *area = struct.unpack(">IIIII", body[:20])
                order.append(number)
            elif tag in (b"IDAT", b"fdAT"):
                if tag == b"fdAT":
                    order.append(struct.unpack(">I", body[:4])[0])
                    body = body[4:]
                w, h, x, y = area
                canvas[y:y + h, x:x + w] = np.frombuffer(zlib.decompress(body), np.uint8).reshape(h, w + 1)[:, 1:]
                frames.append(canvas.copy())
        self.assertTrue((np.array(frames) == index).all())
        self.assertEqual(order, list(range(len(order))))


SKY = Sky(stops=((0, "#203050"), (1, "#c0a080")), sun=(30, 20, 5, "#ffffff"))


class WrapTests(unittest.TestCase):
    W = 200

    def test_every_pattern_continues_across_the_seam(self):
        u, v = np.meshgrid(np.arange(self.W), np.arange(40))
        patterns = {name: getattr(material, name)() for name in ("blotches", "bricks", "shingles", "planks", "bark", "strata", "facets", "tufts")}
        patterns["planks across"] = material.planks(vertical=False)
        for name, pattern in patterns.items():
            for period in (self.W, 137):  # 칸 크기로 나누어떨어지지 않는 폭도 본다
                here, there = pattern(u.astype(float), v.astype(float), 3, period), pattern(u + float(period), v.astype(float), 3, period)
                np.testing.assert_allclose(here[0], there[0], atol=1e-9, err_msg=name)
                np.testing.assert_allclose(here[1], there[1], atol=1e-9, err_msg=name)

    def test_shapes_come_back_on_the_other_side(self):
        layer = Layer(50, 10, "test", wrap=True)
        layer.paint(rect(47, 2, 8, 3), GREY)
        layer.paint(rect(-104, 7, 6, 1), GREY)  # 두 바퀴 밖
        self.assertEqual(np.flatnonzero(layer.mask[3]).tolist(), [0, 1, 2, 3, 4, 47, 48, 49])
        self.assertEqual(np.flatnonzero(layer.mask[7]).tolist(), [0, 1, 46, 47, 48, 49])
        with self.assertRaises(ValueError):
            layer.paint(rect(0, 0, 51, 5), GREY)

    def ring(self, shift):
        """모든 것을 shift만큼 옆으로 옮겨 그린 장면. 등불과 기둥의 빛과 그림자는 이음매를 넘어간다."""
        scene = Scene(self.W, 90, SKY, Light(azimuth=20, elevation=25), view=100, wrap=True, clock=Clock(0.7, 4))
        s = scene.layer("play")
        uv = lambda u, v: (u - shift, v)
        ground = np.roll(ridge(s, 60, 14, 30, 2), shift)
        s.paint(below(ground, 90), Material(ramp("#102030", "#c0d0a0", steps=7), facets(9)), form=bevel(5), seed=2, uv=uv)
        for x, h in ((4, 40), (70, 30), (150, 25)):
            s.paint(rect(x + shift, 60 - h, 9, h + 8), Material(ramp("#302010", "#e0b080", steps=6), bricks(5, 4)), z=9, form=cylinder(4), seed=x, uv=uv)
        scene.lamps += [Lamp(x + shift, 40, "#ffb050", radius=45, intensity=2, z=12) for x in (20, 188)]
        return develop(scene)["play"]

    def test_the_seam_is_not_a_special_place(self):
        still = self.ring(0)
        for shift in (9, 90, -31):
            moved = self.ring(shift)
            self.assertTrue((np.roll(still.mask, shift, axis=1) == moved.mask).all())
            np.testing.assert_allclose(np.roll(still.color, shift, axis=1), moved.color, atol=1e-6)

    def test_foliage_is_the_same_anywhere_on_the_ring(self):
        def crown(x):
            layer = Layer(self.W, 60, "test", wrap=True)
            foliage(layer, [(x - 9, 30, 12), (x + 9, 28, 13), (x, 36, 12)], Material(PLANES, base=0), seed=4)
            return layer.albedo
        np.testing.assert_array_equal(np.roll(crown(100), -98, axis=1), crown(2))

    def test_wind_and_grass_continue_across_the_seam(self):
        layer = Layer(self.W, 40, "test", wrap=True, clock=Clock(0.7, 4))
        x = np.arange(self.W)
        self.assertTrue((layer.wind(x, 5) == layer.wind(x + self.W, 5)).all())
        np.testing.assert_allclose(layer.noise(x, 13, 1), layer.noise(x + self.W, 13, 1))

    def test_a_river_around_the_whole_map_reflects_without_a_break(self):
        sky = Sky(stops=SKY.stops)  # 해가 있으면 반짝임이 기둥의 경계를 가린다
        scene = Scene(400, 60, sky, Light(ambient=1, bands=0, key_intensity=0), view=100, wrap=True)
        poles = scene.layer("poles", scroll=0.5)
        for x in range(0, poles.width, 40):
            poles.paint(rect(x, 0, 20, 40), Material(ramp("#ff0000", "#ff0000", steps=2)))
        s = scene.layer("play")
        s.paint(rect(0, 40, 400, 20), Material(ramp("#000000", "#000000", steps=2)))
        s.set_mirror(rect(0, 40, 400, 20), 40, 1.0)
        row = develop(scene)["play"].color[40]
        red = row[:, 0] > row[:, 2] * 2
        edges = np.flatnonzero(red != np.roll(red, 1))
        self.assertEqual(len(edges), 20)  # 기둥 열 개가 비친다
        self.assertLessEqual(np.abs(np.diff(edges, append=edges[0] + 400) - 20).max(), 3)

    def test_layers_that_cannot_come_full_circle_are_rejected(self):
        scene = Scene(400, 60, SKY, view=100, wrap=True)
        self.assertEqual(scene.layer("far", scroll=0.25).width, 100)
        self.assertEqual(scene.layer("moon", scroll=0).width, 100)
        for name, scroll in (("too narrow", 0.2), ("not whole", 0.3333)):
            with self.assertRaises(ValueError):
                scene.layer(name, scroll=scroll)
        with self.assertRaises(ValueError):
            scene.layer("far")


class WideTests(unittest.TestCase):
    def test_every_layer_covers_the_screen_wherever_the_camera_is(self):
        scene = Scene(1000, 20, SKY, view=300)
        for scroll in (0, 0.13, 0.5, 1, 1.7):
            layer = scene.layer(f"layer {scroll}", scroll=scroll)
            for view in (300, 220, 90):  # 더 좁은 화면에서도 모자라지 않아야 한다
                self.assertLessEqual(offset(1000 - view, scroll) + view, layer.width, (scroll, view))

    def test_parallax_moves_each_layer_at_its_own_speed(self):
        scene = Scene(400, 20, SKY, Light(bloom=0), view=100)
        for name, scroll, y in (("far", 0.5, 2), ("play", 1, 10)):
            scene.layer(name, scroll=scroll).paint(rect(60, y, 5, 3), Material(ramp("#ff0000", "#ff0000", steps=2)))
        plates = develop(scene)
        left = lambda camera, y: int(np.flatnonzero(shoot(scene, plates, camera).color[y, :, 0] > 3 * shoot(scene, plates, camera).color[y, :, 2])[0])
        self.assertEqual((left(0, 3), left(40, 3)), (60, 40))
        self.assertEqual((left(0, 11), left(40, 11)), (60, 20))

    def test_the_preview_ends_where_it_began(self):
        loop = Loop(seconds=2, fps=10)
        for wrap in (True, False):
            path = journey(Scene(700, 20, SKY, view=200, wrap=wrap), loop)
            self.assertEqual(len(path) % loop.frames, 0)
            self.assertEqual(path[0], 0)
            step = np.abs(np.diff(path)).max()
            self.assertLessEqual(700 - path[-1] if wrap else path[-1], step)
            self.assertLessEqual(path.max(), 700 if wrap else 500)
        self.assertEqual(set(journey(Scene(200, 20, SKY), loop)), {0})

    def test_lamps_do_not_light_layers_that_move_at_another_speed(self):
        lamp = Lamp(30, 30, "#ffffff", radius=50)
        self.assertGreater(lit_by(flat_layer(), lamp).max(), 0)
        self.assertEqual(lit_by(flat_layer(scroll=0.5), lamp).max(), 0)


class FrontTests(unittest.TestCase):
    def test_the_sun_does_not_shine_through_the_frame_in_front(self):
        scene = Scene(80, 40, Sky(stops=((0, "#4a7ab0"),), sun=(40, 20, 8, "#ffffff")), Light(bloom=1))
        for name, depth, x in (("behind", 5, 20), ("front", -5, 44)):
            scene.layer(name, depth=depth).paint(rect(x, 0, 16, 40), Material(ramp("#101010", "#101010", steps=2)))
        plates = develop(scene)
        seen = shoot(scene, plates).color
        self.assertTrue((seen[:, 44:60] == plates["front"].color[:, 44:60]).all())
        self.assertGreater(seen[20, 35].sum(), plates["behind"].color[20, 35].sum())  # 캐릭터 뒤의 것에는 빛이 번진다


class BundleTests(unittest.TestCase):
    def test_tiles_rebuild_the_layer_and_stay_separate_clips(self):
        scene = Scene(700, 16, SKY, view=300)
        scene.layer("play")
        scene.layer("front2", scroll=1.5, depth=-10)
        rng = np.random.default_rng(5)
        play = np.repeat(rng.integers(0, 256, (1, 16, 700, 4), dtype=np.uint8), 3, axis=0)
        play[..., 3] = 255
        play[1, 4, 600] = 0  # 세 번째 조각만 움직인다
        play[:, :, 256:512] = 0  # 두 번째 조각은 비어 있다
        layers = {"play": play, "front2": np.full((1, 16, 1050, 4), 255, np.uint8)}
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            count = bundle.write(folder, "map1", scene, layers, 10)
            info = json.loads((folder / "map1.json").read_text(encoding="utf-8"))
            files = sorted(p.stem for p in folder.glob("*.png"))
        self.assertEqual(len(files), count)
        self.assertEqual([(t["x"], t["width"], t["frames"]) for t in info["layers"][0]["tiles"]], [(0, 256, 1), (512, 188, 3)])
        self.assertEqual([(l["scroll"], l["front"], l["width"]) for l in info["layers"]], [(1, False, 700), (1.5, True, 1050)])
        # Unity 임포터는 끝의 숫자를 떼어 클립을 묶는다. 조각끼리 섞이면 안 된다.
        clips = {re.fullmatch(r"(.*?)[_\-\s]?(\d+)", stem).group(1) for stem in files}
        self.assertEqual(clips, {t["clip"] for l in info["layers"] for t in l["tiles"]})


class FiguresTests(unittest.TestCase):
    def written(self, scene):
        with tempfile.TemporaryDirectory() as folder:
            bundle.write(Path(folder), "map", scene, {}, 10)
            return json.loads((Path(folder) / "map.json").read_text(encoding="utf-8"))

    def test_lamps_are_told_in_world_dots_counted_from_the_bottom(self):
        info = self.written(Scene(480, 270, SKY, lamps=[Lamp(280, 195, "#ffb050", radius=96)], figures=Figures(dark="#000000", lamp="#ffffff")))
        self.assertEqual(info["lamps"], [{"x": 280.5, "y": 74.5, "radius": 96, "tint": 0}])
        self.assertEqual([shade["g"] for shade in info["shades"]], [0, 1 / 3, 2 / 3, 1])

    def test_every_lamp_is_gathered_unless_its_light_bit_is_off(self):
        lamps = [Lamp(10, 20, "#ff8000"), Lamp(30, 20, "#0080ff"), Lamp(50, 20, "#00ff00", figures=False), Lamp(70, 20, "#ff8000")]
        info = self.written(Scene(480, 270, SKY, lamps=lamps, figures=Figures(dark="#808080")))
        self.assertEqual([(lamp["x"], lamp["tint"]) for lamp in info["lamps"]], [(10.5, 0), (30.5, 1), (70.5, 0)])
        dark, *shades = info["shades"]
        self.assertEqual(len(shades), 6)  # 빛깔 둘에 세 단계씩
        warm, cold = shades[2], shades[5]
        self.assertGreater(warm["r"] - dark["r"], warm["b"] - dark["b"])
        self.assertGreater(cold["b"] - dark["b"], cold["r"] - dark["r"])

    def test_a_scene_without_figures_leaves_them_alone(self):
        info = self.written(Scene(480, 270, SKY, lamps=[Lamp(10, 20, "#ff8000")]))
        self.assertEqual((info["lamps"], info["shades"]), ([], []))


class SceneTests(unittest.TestCase):
    """예시 장면이 Dot Enhanced 뱅크의 제약(63색, 반투명 없음, 1024 이하)을 지키는지 본다."""

    def check(self, name):
        path = SCENES / f"{name}.py"
        scene = runpy.run_path(str(path))
        build, length = scene["build"], scene["LOOP"].seconds
        self.assertEqual(scene["LOOP"].fps, 10)  # 임포터가 클립에 넣는 기본 fps

        # 프레임 수를 줄여 확인한다. 제약과 이음매는 프레임 수와 상관없다.
        result = animate(path, Loop(seconds=length, fps=1))
        self.assertLessEqual(len(result.palette), 63)
        self.assertLessEqual(max(result.index.shape), 1024)
        for layer, frames in result.layers.items():
            self.assertTrue(np.isin(frames[..., 3], (0, 255)).all(), layer)
            self.assertLessEqual(len(np.unique(frames[frames[..., 3] == 255], axis=0)), 63, layer)
        self.assertEqual(len(result.layers["play"]), length)
        # 레이어를 겹친 화면도 63색이어야 확인용 그림과 같은 색으로 보인다
        used = [np.unique(frames[frames[..., 3] == 255], axis=0) for frames in result.layers.values()]
        self.assertLessEqual(len(np.unique(np.concatenate(used), axis=0)), 63)

        self.assertEqual(twins.check(result.scene), [])

        # 앞을 거치지 않고 바로 그려도, 한 바퀴 뒤에 그려도 같은 그림이다.
        first, later = develop(build(Clock(1, length))), develop(build(Clock(1 + length, length)))
        for layer in first:
            self.assertTrue((first[layer].color == later[layer].color).all(), layer)
        return result

    def test_forest_hut(self):
        result = self.check("forest_hut")
        self.assertEqual(len(result.layers["mountains"]), 1)  # 움직이지 않는 레이어는 한 장이다
        roof = result.index[:, 150:175, 145:215]
        self.assertTrue((roof == roof[0]).all(), "멈춰 있는 지붕이 프레임마다 떨린다")

    def test_crystal_cave(self):
        self.check("crystal_cave")

    def test_campfire(self):
        self.check("campfire")

    def test_forest_road(self):
        result = self.check("forest_road")
        self.assertEqual({name: frames.shape[2] for name, frames in result.layers.items()},
                         {"sky": 320, "clouds": 320, "mountains": 320, "forest-far": 640, "forest-near": 960, "rise": 1152, "play": 1280, "front": 1920})
        self.assertEqual(result.index.shape[1:], (180, 320))


if __name__ == "__main__":
    unittest.main()
