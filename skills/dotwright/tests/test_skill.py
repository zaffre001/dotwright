"""줄이기 계획, 검사, 무대, 새로 지은 재질과 날씨."""
import inspect
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from dotwright import *
from dotwright import film, look, stage
from dotwright.brief import Brief
from dotwright.color import rgb, to_srgb
from dotwright.stamp import OUTLINE, blank, mat, outline, still

WORKS = Path(__file__).resolve().parents[3] / "works"
sys.path.insert(0, str(WORKS))
import haenyeo
import halmeoni
import ramyeon
import snail
from beasts import BEASTS, beast
from swordsman import figure

one = lambda color, **options: Material(ramp(color, steps=1), base=0, **options)


def dark(*, clock=Clock(), lamps=(), **options):
    scene = Scene(48, 32, clock=clock, sky=Sky(stops=((0, "#000000"), (1, "#000000"))), light=Light(key_intensity=0, ambient=0.1, occlusion=0, bloom=0), **options)
    scene.lamps.extend(lamps)
    return scene


def shot(scene):
    return render(scene).image.astype(int)


class BriefTests(unittest.TestCase):
    good = dict(sentence="숨는다", keep=("귀",), drop={"발": "안 보인다", "코": "작다"}, push="귀를 두 배로", size=(10, 10), colors=3)

    def test_a_plan_that_keeps_everything_is_refused(self):
        for wrong in ({"keep": ("a", "b", "c", "d")}, {"keep": ()}, {"drop": {"발": "안 보인다"}}, {"push": " "}, {"sentence": ""}):
            with self.assertRaises(ValueError, msg=wrong):
                Brief(**{**self.good, **wrong})

    def test_the_drawing_is_held_to_its_budget(self):
        plan = Brief(**self.good)
        self.assertEqual(plan.check(still("aaaa\naaaa", {"a": "#ffffff"})), [])
        self.assertEqual(len(plan.check(blank(13, 4))), 1)

    def test_finished_works_keep_their_plans(self):
        for work in (haenyeo, halmeoni, ramyeon, snail):
            for canvas in work.draw():
                self.assertEqual(work.BRIEF.check(canvas), [])


class LookTests(unittest.TestCase):
    def test_primitives_are_caught(self):
        ys, xs = np.mgrid[0:16, 0:20]
        disc = "\n".join("".join("a" if on else "." for on in row) for row in ((ys - 7.5) / 8) ** 2 + ((xs - 9.5) / 10) ** 2 <= 1)
        found = " ".join(look.look(still(disc, {"a": "#80a060"})))
        self.assertIn("타원", found)
        self.assertIn("좌우", found)
        self.assertIn("네모", " ".join(look.look(still("\n".join(["a" * 12] * 9), {"a": "#80a060"}, edge=False))))

    def test_a_head_held_only_by_the_outline_is_caught(self):
        head, body = "\n".join(["ssssssss"] * 6), "\n".join(["rrrrrrrr"] * 8)
        colors = {"s": "#f8d0a8", "r": "#d85040"}
        self.assertEqual(look.loose(still(head + "\n" + body, colors)), [])
        cut = still(head + "\n........\n" + body, colors)
        self.assertEqual(look.loose(cut), [(1, 1, 8, 6)])
        self.assertIn("목", " ".join(look.look(cut)))
        self.assertNotIn("목", " ".join(look.look(cut, apart=1)))

    def test_the_models_hold_together(self):
        for canvas in (*map(figure, ("normal", "smile", "sleepy", "surprised")), *map(beast, BEASTS), *haenyeo.draw(), *halmeoni.draw(), *ramyeon.draw()):
            self.assertEqual(look.loose(canvas), [])

    def test_the_models_are_not_called_primitives(self):
        for canvas in (figure("normal"), *map(beast, BEASTS), *haenyeo.draw(), *halmeoni.draw(), *ramyeon.draw(), *snail.draw()):
            found = " ".join(look.look(canvas))
            for word in ("타원", "네모", "좌우"):
                self.assertNotIn(word, found)


class MatTests(unittest.TestCase):
    def test_the_figure_is_untouched_on_its_mat(self):
        canvas = haenyeo.haenyeo()
        framed = mat(canvas, "#8fb4a8", "#e0e4f0", level=5, pad=4)
        self.assertEqual((len(framed[0]), len(framed)), (len(canvas[0]) + 8, len(canvas) + 8))
        self.assertTrue(all(framed[y + 4][x + 4] == c for y, row in enumerate(canvas) for x, c in enumerate(row) if c))
        self.assertEqual((framed[0][0], framed[-1][0]), ("#8fb4a8", "#e0e4f0"))


class OutlineTests(unittest.TestCase):
    def test_a_gap_shut_inside_can_be_left_open(self):
        art = "aaaaa\na.a.a\naaaaa\na...a"
        shut = lambda **options: outline_of(art, **options)
        self.assertEqual((shut()[2][2], shut(holes=False)[2][2]), (OUTLINE, None))
        same = [(y, x) for y, row in enumerate(shut()) for x, c in enumerate(row) if c != shut(holes=False)[y][x]]
        self.assertEqual(same, [(2, 2), (2, 4)])


def outline_of(art, **options):
    canvas = still(art, {"a": "#ffffff"}, edge=False)
    outline(canvas, **options)
    return canvas


class LightTests(unittest.TestCase):
    def cloth(self, through):
        scene = dark(lamps=[Lamp(24, 16, "#ffffff", radius=30, intensity=3, z=2)])
        scene.layer("play").paint(rect(10, 6, 28, 20), one("#804020", through=through), z=12, plane=True)
        return shot(scene)[16, 24].sum()

    def test_light_behind_a_cloth_comes_through(self):
        self.assertGreater(self.cloth(0.8), self.cloth(0) + 60)

    def test_unlit_is_the_colour_that_was_chosen(self):
        scene = dark()
        scene.layer("play").paint(rect(10, 6, 28, 20), one("#c86c38", unlit=True))
        np.testing.assert_allclose(shot(scene)[16, 24], to_srgb(rgb("#c86c38")) * 255, atol=2)

    def test_gloss_only_adds_light(self):
        def ball(gloss):
            scene = dark(lamps=[Lamp(14, 6, "#ffffff", radius=60, intensity=2, z=30)])
            scene.layer("play").paint(ellipse(24, 16, 12, 12), one("#806020", gloss=gloss), form=dome(12))
            return render(scene, colors=250).image.astype(int).sum(-1)
        difference = ball(0.9) - ball(0)
        self.assertGreater(difference.max(), 100)
        self.assertLess((difference > 60).mean(), 0.2)

    def test_a_beam_is_hidden_by_what_stands_in_front(self):
        scene = dark()
        scene.layer("play").paint(rect(0, 30, 48, 2), one("#202020"))
        scene.layer("front", depth=-10).paint(rect(0, 0, 24, 32), one("#101010", unlit=True))
        without = shot(scene)
        scene.beams.append(Beam(rect(8, 4, 32, 20), "#ffffff", 0.3, "play"))
        change = (shot(scene) - without).sum(-1)
        self.assertGreater(change[10, 30], 60)
        self.assertLess(abs(change[10, 12]), 12)


class WeatherTests(unittest.TestCase):
    def test_everything_in_the_air_returns_to_where_it_began(self):
        fall = {"snow": lambda s: snow(s, 30), "rain": lambda s: rain(s, 20), "petals": lambda s: petals(s, 20),
                "embers": lambda s: embers(s, 24, 28, 12, reach=20), "wisp": lambda s: wisp(s, 24, 28, 18)}
        for name, paint in fall.items():
            seen = []
            for t in (0, 1.3, 4):
                scene = dark(clock=Clock(t, 4))
                paint(scene.layer("play"))
                seen.append(scene.layers[0].mask.copy())
            self.assertTrue(seen[0].any(), name)
            self.assertTrue((seen[0] == seen[2]).all(), name)
            self.assertFalse((seen[0] == seen[1]).all(), name)

    def test_nothing_falls_in_front_of_the_face(self):
        box = (18, 10, 30, 20)
        fall = {"snow": lambda s, **o: snow(s, 40, size=2, **o), "slow snow": lambda s, **o: snow(s, 41, falls=1 / 3, **o), "petals": lambda s, **o: petals(s, 31, falls=1 / 2, **o), "rain": lambda s, **o: rain(s, 60, **o)}
        for name, paint in fall.items():
            masks = {}
            for clear in ((), box, [box, (0, 0, 6, 6)]):
                masks[str(clear)] = []
                for t in np.linspace(0, 4, 41):
                    scene = dark(clock=Clock(t, 4))
                    paint(scene.layer("play"), clear=clear)
                    masks[str(clear)].append(scene.layers[0].mask.copy())
            free, kept, both = masks.values()
            self.assertTrue(any(m[10:20, 18:30].any() for m in free), name)
            self.assertFalse(any(m[10:20, 18:30].any() for m in kept + both), name)
            self.assertFalse(any(m[:6, :6].any() for m in both), name)
            self.assertTrue((kept[0] == kept[-1]).all(), name)
            self.assertGreater(np.mean([m.sum() for m in kept]), 0.7 * np.mean([m.sum() for m in free]), name)  # 사라지지 않고 비켜 간다

    def test_a_slow_fall_that_cannot_loop_is_refused(self):
        with self.assertRaises(ValueError):
            snow(dark().layer("play"), 3, falls=1.5)

    def test_a_rope_joins_its_ends_and_hangs_between(self):
        shape, at = rope((4, 5), (40, 9), 8)
        self.assertEqual((at[0], at[-1]), ((4, 5), (40, 9)))
        self.assertTrue(shape.mask.any(0).all())
        self.assertGreaterEqual(max(y for _, y in at), 14)


class StageTests(unittest.TestCase):
    SCENE = '''
from dotwright import *
from dotwright.stamp import still
LOOP = Loop(seconds=1, fps=4)
def build(clock):
    s = Scene(48, 32, Sky(stops=((0, "#304060"), (1, "#304060"))), clock=clock, light=Light(bloom=0))
    s.layer("play").paint(rect(0, 26, 48, 6), Material(ramp("#405040", steps=1), base=0))
    s.layer("front", depth=-10).paint(rect(0, 0, 20, 32), Material(ramp("#101820", steps=1), base=0, unlit=True))
    return s
def act(stage):
    stage.put(still("abab\\nbbbb\\nabab", {"a": "#e84a50", "b": "#7fc8ec"}), 20 + stage.clock.cycle() * 8, 26, light=1)
'''

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "stage_scene.py"
        self.path.write_text(self.SCENE, encoding="utf-8")

    def tearDown(self):
        self.folder.cleanup()

    def test_figures_keep_their_colours_and_go_behind_the_front(self):
        image, result = stage.moment(self.path, Clock(0, 1))
        self.assertEqual(tuple(image[23, 20]), tuple(bytes.fromhex("7fc8ec")))
        np.testing.assert_array_equal(image[:, :20], result.image[:, :20])

    NIGHT = """
from dotwright import *
from swordsman import figure
LOOP = Loop(seconds=1, fps=4)
def build(clock):
    s = Scene(80, 48, Sky(stops=((0, "#1c2450"), (1, "#1c2450"))), clock=clock, light=Light(key_intensity=0, bloom=0))
    s.layer("play").paint(rect(0, 40, 80, 8), Material(ramp("#405080", steps=1), base=0, unlit=True))
    snow(s.layer("front", depth=-10), 60, size=2, seed=1, clear=CLEAR)
    return s
def act(stage):
    stage.put(figure(), 40, 44, **PUT)
"""

    def night(self, clear="()", put="{}"):
        self.path.write_text(self.NIGHT.replace("CLEAR", clear).replace("PUT", put), encoding="utf-8")
        return stage.play(self.path)

    def test_a_figure_in_the_dark_turns_its_back_to_the_light(self):
        day, notes = self.night()
        self.assertTrue(any("낮처럼 밝습니다" in line for line in notes.notes))
        moon, notes = self.night(put='{"night": "#6078c0"}')
        self.assertFalse(any("낮처럼 밝습니다" in line for line in notes.notes))
        self.assertLess(moon[0][16:44, 28:52].mean(), day[0][16:44, 28:52].mean() - 8)
        near = {side: self.night(put='{"night": "#6078c0", "fire": (%d, 24), "reach": 90, "tones": ()}' % side)[0][0].astype(int).sum(-1) for side in (4, 76)}
        left, right = (near[4] - near[76])[20:44, 28:40].sum(), (near[4] - near[76])[20:44, 40:52].sum()
        self.assertGreater(left, right)  # 불이 왼쪽이면 왼쪽이 밝다

    def test_the_face_keeps_one_plane_at_night(self):
        from dotwright.look import faces
        from dotwright.mold import PLAIN, planes
        art = np.array([[(*bytes.fromhex(c[1:]), 255) if c else (0, 0, 0, 0) for c in row] for row in halmeoni.figure()], np.uint8)
        (x0, y0, x1, y1), = faces(art)
        calm = np.zeros(art.shape[:2], bool)
        calm[y0:y1, x0:x1] = True
        skin = (art[..., :3] == art[y1 - 3, (x0 + x1) // 2, :3]).all(-1) & calm
        level = planes(art, (1, -0.3), calm)
        self.assertGreater(skin.sum(), 60)
        self.assertTrue((level[skin] == PLAIN).all())
        self.assertTrue((level < PLAIN).any())

    def test_flakes_on_a_face_are_reported_with_a_place_to_clear(self):
        _, result = self.night()
        line = next(line for line in result.notes if "얼굴을 가립니다" in line)
        _, result = self.night(clear=line.split("clear=")[1].split("을 주면")[0])
        self.assertFalse(any("얼굴을 가립니다" in line for line in result.notes))

    def test_a_loop_moves_the_figure_and_can_be_filmed(self):
        frames, _ = stage.play(self.path)
        self.assertEqual(frames.shape, (4, 32, 48, 3))
        self.assertTrue((frames[0] != frames[2]).any())
        film.save(Path(self.folder.name) / "a.png", frames, 4, 2)
        if shutil.which("ffprobe"):
            for name in ("a.mp4", "a.gif"):
                out = Path(self.folder.name) / name
                film.save(out, frames, 4, 2)
                count = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=width,height,nb_read_frames", "-of", "csv=p=0", out], capture_output=True, text=True).stdout
                self.assertEqual(count.strip().rstrip(","), "96,64,4")


class StartTests(unittest.TestCase):
    def test_the_first_pages_run_as_they_are(self):
        starts = Path(__file__).resolve().parents[1] / "starts"
        with tempfile.TemporaryDirectory() as out:
            for args in (("sheet", starts / "figure.py"), ("draw", starts / "scene.py", "--time", "0")):
                subprocess.run([sys.executable, "-m", "dotwright", *map(str, args), "--out", out], check=True, capture_output=True, cwd=Path(__file__).resolve().parents[1])
            self.assertTrue({"figure.png", "figure.sheet.png", "scene.png"} <= {p.name for p in Path(out).iterdir()})

    def test_every_example_opens_with_a_command(self):
        """본보기를 열어 보는 것이 배우는 첫걸음이다. cast, draw, sheet 가운데 하나로 열려야 한다."""
        for path in sorted(WORKS.glob("*.py")):
            with self.subTest(path.name):
                module = runpy.run_path(str(path))
                if "CAST" in module or "build" in module:
                    continue
                self.assertIn("draw", module)
                self.assertEqual([p.name for p in inspect.signature(module["draw"]).parameters.values() if p.default is p.empty], [])
        for name in ("beasts", "campers", "effects", "moves", "swordsman"):
            with self.subTest(name):
                self.assertTrue(all(any(any(row) for row in canvas) for canvas in runpy.run_path(str(WORKS / f"{name}.py"))["draw"]()))
