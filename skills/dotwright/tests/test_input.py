"""사진과 스케치 읽기."""
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from dotwright import png, reference, sketch
from dotwright.stamp import still

HERE = Path(__file__).resolve().parents[1]
FFMPEG = shutil.which("ffmpeg")


def paper(w=480, h=400, shade=0.0, light=235):
    xs = np.linspace(0, 1, w)
    return np.repeat((light * (1 - shade * xs))[None, :, None], h, 0).repeat(3, 2)


def stroke(a, points, r=3, color=30):
    ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        t = np.clip(((xs - x0) * (x1 - x0) + (ys - y0) * (y1 - y0)) / max((x1 - x0) ** 2 + (y1 - y0) ** 2, 1), 0, 1)
        a[np.hypot(xs - x0 - t * (x1 - x0), ys - y0 - t * (y1 - y0)) <= r] = color
    return a


def ring(cx, cy, rx, ry, gap=0.0):
    t = np.linspace(gap, 2 * np.pi, 60)
    return list(zip(cx + rx * np.cos(t), cy + ry * np.sin(t)))


def image(a):
    return np.dstack([np.clip(a, 0, 255), np.full(a.shape[:2], 255)]).astype(np.uint8)


class PngReadTests(unittest.TestCase):
    def test_what_is_written_is_read_back(self):
        a = np.random.default_rng(1).integers(0, 256, (13, 17, 4), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as folder:
            png.write(Path(folder) / "a.png", a)
            np.testing.assert_array_equal(png.read(Path(folder) / "a.png"), a)

    @unittest.skipUnless(FFMPEG, "ffmpeg가 없다")
    def test_every_common_kind_of_png_is_read_like_ffmpeg_reads_it(self):
        ys, xs = np.mgrid[0:37, 0:53]
        a = np.stack([xs * 4, ys * 6, (xs * ys) % 256], -1).astype(np.uint8)
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "a.png"
            png.write(source, a)
            for kind in ("rgb24", "rgba", "gray", "ya8", "pal8", "monob", "rgb48be"):
                for how in ("none", "sub", "up", "avg", "paeth"):
                    out = Path(folder) / f"{kind}-{how}.png"
                    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", source, "-pix_fmt", kind, "-pred", how, out], check=True)
                    raw = subprocess.run([FFMPEG, "-v", "error", "-i", out, "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True, check=True).stdout
                    want = np.frombuffer(raw, np.uint8).reshape(37, 53, 4)
                    np.testing.assert_allclose(png.read(out).astype(int), want, atol=1, err_msg=f"{kind} {how}")

    @unittest.skipUnless(FFMPEG, "ffmpeg가 없다")
    def test_a_phone_photo_lying_on_its_side_is_stood_up(self):
        a = np.full((40, 80, 3), 30, np.uint8)
        a[:, :20] = 230  # 왼쪽이 밝다. 시계 방향으로 돌리면 위쪽이 밝다
        with tempfile.TemporaryDirectory() as folder:
            png.write(Path(folder) / "a.png", a)
            photo = Path(folder) / "a.jpg"
            subprocess.run([FFMPEG, "-v", "error", "-i", Path(folder) / "a.png", "-q:v", "2", photo], check=True)
            data = photo.read_bytes()
            exif = b"Exif\0\0MM\0*\0\0\0\x08\0\x01" + struct.pack(">HHIHH", 0x0112, 3, 1, 6, 0) + b"\0\0\0\0"
            photo.write_bytes(data[:2] + b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif + data[2:])
            got = reference.load(photo)
            self.assertEqual(got.shape[:2], (80, 40))
            self.assertGreater(got[:15, :, 0].mean(), got[30:, :, 0].mean() + 100)

    def test_bad_files_say_what_is_wrong(self):
        with self.assertRaises(FileNotFoundError):
            reference.load("없는 사진.jpg")
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.png").write_bytes(b"hello")
            with self.assertRaises((ValueError, RuntimeError)):
                reference.load(Path(folder) / "a.png")
            png.write(Path(folder) / "b.png", np.zeros((10, 10, 3), np.uint8))
            with self.assertRaises(ValueError):
                reference.load(Path(folder) / "b.png", (0.5, 0, 0.4, 1))


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.face = paper(400, 400, shade=0.2)
        ys, xs = np.mgrid[0:400, 0:400]
        self.face[((xs - 200) / 120) ** 2 + ((ys - 200) / 150) ** 2 < 1] = (70, 50, 40)
        for x in (150, 250):
            self.face[np.hypot(xs - x, ys - 170) < 26] = (240, 190, 40)

    def test_resizing_keeps_the_average(self):
        a = np.random.default_rng(2).random((50, 70, 3))
        for w, h in ((13, 9), (70, 50), (33, 50)):
            self.assertAlmostEqual(reference.resize(a, w, h).mean(), a.mean(), places=6)
        self.assertEqual(reference.resize(a, 140, 100).shape, (100, 140, 3))

    def test_the_subject_and_its_eyes_are_found(self):
        _, who, lines = reference.study(image(self.face), dots=30)
        self.assertAlmostEqual(who.mean(), np.pi * 120 * 150 / 400 ** 2, delta=0.02)
        standing_out = lines[next(i for i, l in enumerate(lines) if l.startswith("작지만")) + 1]
        self.assertIn("한 쌍", standing_out)
        self.assertIn("5x5", standing_out)  # 지름 52 / 키 300 * 30도트

    def test_transparent_pictures_use_their_own_outline(self):
        a = image(self.face)
        a[..., 3] = 0
        a[100:300, 50:350, 3] = 255
        self.assertAlmostEqual(reference.study(a)[1].mean(), 200 * 300 / 400 ** 2, delta=0.02)

    def test_label_matches_a_plain_flood_fill(self):
        mask = np.random.default_rng(5).random((40, 50)) < 0.55
        names, count = reference.label(mask)
        seen = {}
        left = set(zip(*map(lambda v: v.tolist(), np.nonzero(mask))))
        while left:
            edge, name = [left.pop()], None
            part = list(edge)
            while edge:
                y, x = edge.pop()
                for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if q in left:
                        left.remove(q); edge.append(q); part.append(q)
            got = {int(names[q]) for q in part}
            self.assertEqual(len(got), 1)
            name = got.pop()
            self.assertNotIn(name, seen)
            seen[name] = True
        self.assertEqual(len(seen), count)


class SketchTests(unittest.TestCase):
    def body(self, a, gap=0.0):
        return stroke(a, ring(240, 200, 150, 120, gap))

    def art(self, a, **options):
        rows, colors, lines, _ = sketch.draft(image(a), 30, **options)
        return rows, colors, lines

    def test_a_drawn_ring_becomes_one_filled_place(self):
        rows, _, _ = self.art(self.body(paper()))
        self.assertEqual({c for r in rows for c in r}, {".", "A"})
        self.assertAlmostEqual(len(rows[0]) / len(rows), 150 / 120, delta=0.08)

    def test_shade_on_the_paper_and_dark_paper_change_nothing(self):
        plain, _, _ = self.art(self.body(paper()))
        for other in (self.body(paper(shade=0.45)), 255 - self.body(paper())):
            got, _, _ = self.art(other)
            self.assertGreater(sketch.match(still("\n".join(got), {"A": "#ffffff", "e": "#000000"}), plain), 0.95)

    def test_a_line_that_does_not_quite_meet_is_closed(self):
        rows, _, _ = self.art(self.body(paper(), gap=0.07))
        self.assertIn("A", "".join(rows))
        far, _, lines = self.art(self.body(paper(), gap=0.5))
        self.assertNotIn("A", "".join(far))
        self.assertIn("--close", " ".join(lines))

    def test_dots_inside_and_lines_outside_are_kept_apart(self):
        a = self.body(paper())
        stroke(a, [(190, 180), (191, 180)], r=9)
        stroke(a, [(290, 180), (291, 180)], r=9)
        stroke(a, [(388, 190), (450, 60)])
        rows, _, lines = self.art(a)
        middle = [r.find("e") for r in rows if "e" in r]
        self.assertTrue(middle)
        self.assertIn("l", "".join(rows))
        self.assertIn("진하게", " ".join(lines))

    def test_the_report_counts_places_the_way_the_drawing_does(self):
        import re
        a = self.body(paper())
        for x in (190, 290):
            stroke(a, [(x, 180), (x + 1, 180)], r=9)
        rows, _, lines = self.art(a)
        spots = re.findall(r"\((\d+), (\d+)\) (\d+)x(\d+)", next(l for l in lines if "진하게" in l))
        self.assertEqual(len(spots), 2)
        for x, y, w, h in (map(int, s) for s in spots):
            self.assertEqual({c for r in rows[y:y + h] for c in r[x:x + w]}, {"e"})
        x, y, w, h = map(int, re.search(r"\((\d+), (\d+)\)부터 (\d+)x(\d+)", next(l for l in lines if l.startswith("  A"))).groups())
        self.assertEqual((x, y, w, h), (0, 0, len(rows[0]), len(rows)))

    def test_thin_lines_can_go_without_an_outline(self):
        art = "aaa.l\naaa.l\naaa.l"
        colors = {"a": "#ffffff", "l": "#c8a070"}
        bare = still(art, colors, bare="l")
        self.assertEqual([row[5] for row in bare[1:4]], ["#c8a070"] * 3)
        self.assertEqual({row[6] for row in bare}, {None})
        self.assertIsNotNone(still(art, colors)[1][6])

    def test_the_smallest_eyes_survive(self):
        for r in (2, 4, 7, 10):
            a = self.body(paper())
            for x in (190, 290):
                stroke(a, [(x, 180), (x + 1, 180)], r=r)
            rows, _, _ = self.art(a)
            eyes, count = reference.label(np.array([[c == "e" for c in row] for row in rows]))
            self.assertEqual(count, 2, r)
            self.assertLessEqual((eyes > 0).sum(), 8)

    def test_faint_pencil_on_a_shaded_page_is_still_read(self):
        noise = np.random.default_rng(3).normal(0, 5, (400, 480, 1))
        plain, _, _ = self.art(self.body(paper()))
        for shade in (0, 0.3, 0.5):
            for color in (110, 150):
                got, colors, _ = self.art(stroke(paper(shade=shade), ring(240, 200, 150, 120), color=color * (1 - shade / 2)) + noise)
                self.assertGreater(sketch.match(still("\n".join(got), colors), plain), 0.9, (shade, color))

    def test_a_coloured_in_place_keeps_its_colour(self):
        a = paper()
        ys, xs = np.mgrid[0:400, 0:480]
        a[((xs - 240) / 150) ** 2 + ((ys - 200) / 120) ** 2 < 1] = (240, 120, 60)
        _, colors, _ = self.art(self.body(a))
        r, g, b = bytes.fromhex(colors["A"][1:])
        self.assertTrue(r > 220 and 100 < g < 140 and 40 < b < 80, colors["A"])

    def test_an_empty_page_is_refused(self):
        with self.assertRaises(ValueError):
            sketch.draft(image(paper()), 30)

    def test_changing_the_proportions_is_noticed(self):
        rows, colors, _ = self.art(self.body(paper()))
        self.assertGreater(sketch.match(still("\n".join(rows), colors), rows), 0.98)
        squashed = still("\n".join(rows[::2]), colors)
        self.assertLess(sketch.match(squashed, rows), 0.8)


class CommandTests(unittest.TestCase):
    def test_a_sketch_becomes_a_draft_that_waits_for_its_plan(self):
        run = lambda *args: subprocess.run([sys.executable, "-m", "dotwright", *map(str, args)], cwd=HERE, capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            png.write(folder / "공.png", stroke(paper(), ring(240, 200, 150, 120)).astype(np.uint8))
            self.assertEqual(run("photo", folder / "공.png", "--out", folder / "p").returncode, 0)
            done = run("sketch", folder / "공.png", "--out", folder / "out", "--dots", "30")
            self.assertEqual(done.returncode, 0, done.stderr)
            draft = folder / "out" / "공.py"
            self.assertNotEqual(run("sheet", draft, "--out", folder / "out").returncode, 0)  # 계획이 비어 있다
            text = draft.read_text(encoding="utf-8").replace('sentence=""', 'sentence="공이 눌렸다"').replace("keep=()", 'keep=("공",)').replace("drop={}", 'drop={"그림자": "없다", "무늬": "없다"}').replace('push=""', 'push="납작하게"')
            draft.write_text(text, encoding="utf-8")
            done = run("sheet", draft, "--out", folder / "out")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("100% 겹칩니다", done.stdout)
            self.assertNotEqual(run("sketch", folder / "공.png", "--out", folder / "out").returncode, 0)  # 다듬던 것을 덮어쓰지 않는다
