"""테스트를 넷씩 묶어 함께 돌린다. 준비를 함께 쓰는 클래스는 통째로 돌린다. python run_tests.py"""
import ast
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOW = "SceneTests", "PlanTests", "WorkTests"  # 하나가 오래 걸리는 묶음. 하나씩 나눠 먼저 돌린다


def names():
    for path in sorted((HERE / "tests").glob("test_*.py")):
        for group in ast.parse(path.read_text(encoding="utf-8")).body:
            methods = [f.name for f in getattr(group, "body", ()) if isinstance(group, ast.ClassDef) and isinstance(f, ast.FunctionDef)]
            if not isinstance(group, ast.ClassDef):
                continue
            tests = [""] if "setUpClass" in methods else ["." + m for m in methods if m.startswith("test")]
            tests = [f"tests.{path.stem}.{group.name}{test}" for test in tests]
            parts = len(tests) if getattr(group, "name", "") in SLOW else (len(tests) + 3) // 4
            yield from (tests[k::parts] for k in range(parts))


def run(some):
    return " ".join(some), subprocess.run([sys.executable, "-m", "unittest", *some], cwd=HERE, capture_output=True, text=True)


if __name__ == "__main__":
    count, failed = 0, 0
    with ThreadPoolExecutor(max((os.cpu_count() or 4) - 2, 2)) as pool:
        for name, done in pool.map(run, sorted(names(), key=len)):
            count += int(re.search(r"Ran (\d+)", done.stderr)[1])
            if done.returncode:
                failed += sum(map(int, re.findall(r"(?:failures|errors)=(\d+)", done.stderr))) or 1
                print(name, done.stderr, sep="\n")
    print(f"테스트 {count}개, 실패 {failed}개")
    sys.exit(bool(failed))
