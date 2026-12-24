"""캐릭터 시트: 방향, 동작, 겹친 곳의 그늘."""
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from dotwright import png
from dotwright.color import rgb, to_oklab
from dotwright.look import spread
from dotwright.sheets import MOVES, Cast, Part, bare_head, compose, head_share, run, seated, walk
from dotwright.stamp import OUTLINE, pixels

ROOT = Path(__file__).resolve().parents[1]
CAST = runpy.run_path(str(ROOT / "starts" / "cast.py"))["CAST"]
BLOCK = {"a": "#e8b04c", "b": "#5080c0"}


class ShadeTests(unittest.TestCase):
    def test_what_lies_under_a_part_is_one_step_darker(self):
        canvas = compose((14, 14), [("body", "\n".join(["a" * 10] * 10), 2, 2), ("held", "\n".join(["b" * 6] * 3), 4, 4)], BLOCK)
        under, open_ = canvas[7][6], canvas[9][6]
        self.assertEqual((open_, canvas[7][2]), (BLOCK["a"], BLOCK["a"]))
        light = lambda c: to_oklab(rgb(c))[0]
        self.assertLess(light(under), light(open_) - 0.05)
        self.assertGreater(light(under), light(open_) - 0.2)

    def test_the_figures_own_shade_is_used_when_it_has_one(self):
        canvas = compose((14, 14), [("body", "\n".join(["a" * 10] * 10), 2, 2), ("held", "\n".join(["b" * 6] * 3), 4, 4)], {**BLOCK, "c": "#c4923a"})
        self.assertEqual(canvas[7][6], "#c4923a")

    def test_an_arm_of_the_same_color_gets_a_seam(self):
        canvas = compose((14, 14), [("body", "\n".join(["a" * 10] * 10), 2, 2), ("near_arm", "\n".join(["a" * 3] * 5), 8, 5)], BLOCK)
        self.assertNotEqual(canvas[6][7], BLOCK["a"])
        self.assertEqual(canvas[6][8], BLOCK["a"])

    def test_a_face_and_small_overlaps_stay_clean(self):
        canvas = compose((14, 14), [("head", "\n".join(["a" * 10] * 8), 2, 2), ("face", "b....b\nb....b", 4, 5), ("held", "bb", 9, 5)], BLOCK)
        self.assertEqual({c for row in canvas for c in row if c}, {BLOCK["a"], BLOCK["b"], OUTLINE})

    def test_leaving_the_canvas_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "벗어났습니다"):
            compose((8, 8), [("head", "aaaa", 6, 2)], BLOCK)


class SeatTests(unittest.TestCase):
    def setUp(self):
        self.module = runpy.run_path(str(ROOT / "starts/seated.py"))
        self.parts = {name: (art, x, y) for name, art, x, y in self.module["pose"]()}

    def found(self, **changed):
        return " ".join(seated([(name, *part) for name, part in {**self.parts, **changed}.items()]))

    def test_the_start_sits_well_in_every_pose(self):
        for nod in range(5):
            parts = self.module["pose"](nod)
            self.assertEqual(seated(parts), [])
            self.assertGreater(head_share(parts), 0.5)
        hips = {next(part[2:] for part in self.module["pose"](nod) if part[0] == "leg") for nod in range(5)}
        self.assertEqual(len(hips), 1)  # 졸아도 엉덩이는 그 자리다

    def test_what_people_disliked_is_caught(self):
        art, x, y = self.parts["body"]
        lines = art.strip("\n").split("\n")
        self.assertIn("등이 엉덩이보다", self.found(body=(art, x - 4, y)))
        hump = "\n".join(("yyy" if 4 <= k <= 6 else "...") + line for k, line in enumerate(lines))
        self.assertIn("튀어나오거나", self.found(body=(hump, x - 3, y)))
        chest = "\n".join(line.replace(".", "") + ("yyy" if k in (3, 4) else "") for k, line in enumerate(lines))
        self.assertIn("앞섶", self.found(body=(chest, x, y)))
        leg, lx, ly = self.parts["leg"]
        rows = leg.strip("\n").split("\n")
        self.assertIn("깁니다", self.found(leg=("\n".join(rows[:4] + rows[4:5] * 9 + rows[4:]), lx, ly)))
        self.assertIn("빠졌습니다", " ".join(seated([("head", art, 0, 0)])))

    def test_the_head_is_round_under_the_hat(self):
        head, x, y = self.parts["head"]
        self.assertEqual(bare_head(self.module["pose"](4)), [])
        cut = "\n".join(head.strip("\n").split("\n")[6:])  # 이마에서 자른 머리
        self.assertIn("납작합니다", self.found(head=(cut, x, y + 6)))
        lid = "\n".join((".....hhhhhhhhhh.....", "..hhhhhhhhhhhhhhhh..", cut))  # 모자의 아랫선에 맞춘 뚜껑
        self.assertIn("납작합니다", self.found(head=(lid, x, y + 4)))
        self.assertEqual(bare_head([("head", cut, x, y)]), [])  # 모자가 없으면 머리 모양은 자유다

    def test_brightness_is_read_from_rim_and_middle(self):
        image = np.full((90, 120, 3), 20, np.uint8)
        image[30:60, 30:90] = 240
        rim, middle, dark, bright = spread(image)
        self.assertGreater(middle - rim, 0.5)
        self.assertAlmostEqual(bright, 1 / 6, places=2)
        self.assertGreater(dark, 0.8)


class CastTests(unittest.TestCase):
    def test_the_start_has_nothing_to_report(self):
        self.assertEqual(CAST.check(), [])

    def test_eyes_that_can_close_blink_once_while_standing(self):
        one = CAST
        steps = one.steps("idle", "front")
        self.assertEqual(sum(len(s.get("face", ())) > 2 for s in steps), 1)
        self.assertEqual(len(steps), len(one.steps("idle", "back")))

    def test_a_longer_arm_brings_its_own_place(self):
        arm = Part("ss\nss", 10, 10, {"up": ("s\ns\ns\ns", 1, -2)})
        body = Part("ssss\nssss", 8, 12)
        one = Cast({"s": "#ffdcc0"}, (24, 24), {v: dict(body=body, near_arm=arm) for v in ("front", "side", "back")})
        on = lambda c: {(x, y) for y, row in enumerate(c) for x, v in enumerate(row) if v and v != OUTLINE}
        self.assertIn((11, 8), on(one.pose("front", {"near_arm": (0, 0, "up")})))
        self.assertNotIn((11, 8), on(one.pose("front")))

    def test_front_walk_is_low_when_both_feet_are_down(self):
        for step in walk("front"):
            lifted = any(step[leg][1] < 0 for leg in ("far_leg", "near_leg"))
            self.assertEqual(step["body"][1], 0 if lifted else 1)

    def test_closed_shade_makes_no_new_color(self):
        one = replace(CAST, closed=True)
        used = {c for way in ("down", "right", "up") for canvas in one.frames("walk", way) for row in canvas for c in row if c}
        self.assertLessEqual(used, {*one.colors.values(), OUTLINE})

    def test_the_firefighter_is_one_person_from_every_side(self):
        one = runpy.run_path(str(ROOT.parents[1] / "works" / "firefighter.py"))
        self.assertEqual(one["CAST"].check(), [])
        self.assertLessEqual(one["CAST"].used(), one["BRIEF"].colors)

    def test_left_is_right_turned_over(self):
        for move in CAST.moves:
            for a, b in zip(CAST.frames(move, "right"), CAST.frames(move, "left")):
                np.testing.assert_array_equal(pixels(a)[:, ::-1], pixels(b))

    def test_feet_stay_on_one_line(self):
        for way in CAST.ways:
            for move in ("idle", "walk"):
                lows = {int(np.nonzero(pixels(c)[..., 3].any(1))[0].max()) for c in CAST.frames(move, way)}
                self.assertEqual(lows, {CAST.foot()[1]})

    def test_the_sheet_is_one_row_per_move_and_way(self):
        image, table = CAST.sheet()
        w, h = CAST.size
        self.assertEqual(image.shape, (h * 12, w * 8, 4))
        self.assertEqual([r["row"] for r in table["rows"]], list(range(12)))
        row = next(r for r in table["rows"] if (r["move"], r["way"]) == ("walk", "up"))
        np.testing.assert_array_equal(image[row["row"] * h:(row["row"] + 1) * h, w:2 * w], pixels(CAST.frames("walk", "up")[1]))

    def test_mistakes_are_named(self):
        side = CAST.views["side"]
        low = {name: replace(p, y=p.y + 1 if "leg" in name else p.y) for name, p in side.items()}
        self.assertIn("발밑의 줄이 다릅니다", "\n".join(replace(CAST, size=(28, 35), views={**CAST.views, "side": low}).check()))
        self.assertIn("모든 장이 같습니다", "\n".join(replace(CAST, moves={"idle": (4, lambda view: [{}, {}])}).check()))
        with self.assertRaisesRegex(ValueError, "빠진 것"):
            replace(CAST, views={"front": CAST.views["front"]})
        with self.assertRaisesRegex(ValueError, "모르는 부품"):
            replace(CAST, views={**CAST.views, "back": {"cape": Part("a", 0, 0)}})

    def test_eight_ways_when_the_diagonals_are_drawn(self):
        eight = replace(CAST, views={**CAST.views, "front34": CAST.views["side"], "back34": CAST.views["side"]})
        self.assertEqual(len(eight.ways), 8)
        self.assertEqual(eight.sheet()[0].shape[0], CAST.size[1] * 24)

    def test_the_parade_closes(self):
        frames = CAST.parade()
        whole = [len(f(None or "front")) / fps for fps, f in CAST.moves.values()]
        self.assertTrue(all(abs(len(frames) / 12 / s - round(len(frames) / 12 / s)) < 1e-6 for s in whole))

    def test_walk_reach_can_be_shortened(self):
        self.assertEqual(walk("side", 2)[0]["far_leg"], (2, 0))
        self.assertEqual(MOVES["walk"][1]("side")[0]["far_leg"], (3, 0))

    def test_a_run_leaves_the_ground_and_both_steps_are_as_wide(self):
        views = {v: {k: replace(p, x=p.x + 2, y=p.y + 2) for k, p in parts.items()} for v, parts in CAST.views.items()}
        runner = replace(CAST, size=(32, 36), views=views, moves={"run": (10, run), **MOVES})
        self.assertEqual(runner.check(), [])
        lows = [int(np.nonzero(pixels(c)[..., 3].any(1))[0].max()) for c in runner.frames("run", "right")]
        self.assertEqual((lows[0] < lows[1], lows[2] < lows[3]), (True, True))
        at = {n: CAST.views["side"][n].x for n in ("far_leg", "near_leg")}
        gaps = [abs(at["far_leg"] + s["far_leg"][0] - at["near_leg"] - s["near_leg"][0]) for s in walk("side")[::2]]
        self.assertLessEqual(abs(gaps[0] - gaps[1]), 2)

    def test_the_command_saves_the_sheet(self):
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, "-m", "dotwright", "cast", str(ROOT / "starts" / "cast.py"), "--out", folder], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertNotIn("걸림", done.stdout)
            table = json.loads((Path(folder) / "cast.cast.json").read_text())
            self.assertEqual(png.read(Path(folder) / "cast.cast.png").shape[1], table["cell"][0] * 8)
