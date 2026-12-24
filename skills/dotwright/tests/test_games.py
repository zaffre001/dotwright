"""데모 게임의 규칙을 처음부터 끝까지 풀어 보고, 저장된 그림체로 그린 사람들을 표본과 견준다."""
import importlib
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from dotwright import house
from dotwright.stamp import pixels

ROOT = Path(__file__).resolve().parents[3]
CHECKS = sorted((ROOT / "games").glob("check_*.js"))


@unittest.skipUnless(shutil.which("node"), "node가 없다")
class GameTests(unittest.TestCase):
    def test_every_game_can_be_finished(self):
        self.assertTrue(CHECKS)
        for check in CHECKS:
            with self.subTest(check.stem):
                done = subprocess.run(["node", str(check)], capture_output=True, text=True, timeout=60)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_a_game_is_one_whole_file(self):
        for check in CHECKS:
            page = (ROOT / "games" / f"{check.stem.removeprefix('check_')}.html").read_text(encoding="utf-8")
            self.assertNotIn("{{", page)
            self.assertIsNone(re.search(r"""(?:src|href)=["']?(?:https?:)?//""", page), check.stem)  # 밖에서 불러오는 것이 없다
            json.loads(re.search(r'<script id="game" type="application/json">(.*?)</script>', page, re.S)[1])


class PeopleTests(unittest.TestCase):
    def test_people_drawn_later_keep_their_style(self):
        sys.path.insert(0, str(ROOT / "works"))
        for name in ("little", "tall", "pocket"):
            people = importlib.import_module(f"{name}_people")
            self.assertEqual(people.STYLE, name)
            for k, canvas in enumerate(people.draw()):
                self.assertEqual(house.check(house.cut(pixels(canvas)), house.load(house.find(name))), [], (name, k))


if __name__ == "__main__":
    unittest.main()
