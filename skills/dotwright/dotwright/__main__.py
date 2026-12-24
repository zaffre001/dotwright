"""그림을 파일로 만든다.

    python -m dotwright photo 사진.jpg            사진을 재서 큰 면, 튀는 곳, 비율을 알려 준다. 무엇을 남길지 고를 때 쓴다
    python -m dotwright sketch 스케치.jpg         스케치의 선을 글자 그림의 초안(.py)으로 옮긴다
    python -m dotwright match 화면.png            도트 그림이나 게임 화면에서 도트 크기, 색, 테두리를 읽는다. 그 화풍에 맞춰 새것을 그릴 때
    python -m dotwright clip 영상.mp4             영상이나 GIF에서 멈춤, 빠르기, 되풀이를 읽고 중요한 순간을 한 장에 늘어놓는다
    python -m dotwright sheet 그림.py             찍은 그림(draw()가 있는 파일)을 원래 크기, 확대, 실루엣으로 한 장에. 걸린 것도 알려 준다
    python -m dotwright style 이름                저장한 그림체의 지시서와 표본. --add 그림들이면 표본을 재서 그림체를 만들고, --ask "누구"면 새 캐릭터 지시서를 쓴다
    python -m dotwright cast 인물.py              부품으로 나눈 인물의 방향과 동작을 시트 한 장으로 묶고, 튀는 장을 찾는다
    python -m dotwright layouts 배치.py           장면의 배치 후보(LAYOUTS)를 상자로만 놓고 견준다. 방, 지도, 건물을 그리기 전에
    python -m dotwright draw 장면.py --time 1.5   장면(LOOP와 build(clock)이 있는 파일)의 1.5초 순간
    python -m dotwright draw 장면.py              한 바퀴 도는 APNG. --film mp4,gif로 영상
    python -m dotwright draw 장면.py --layers     Unity로 가져갈 조각 PNG와 배치 정보
"""
import argparse
import json
import os
import runpy
import sys
import time
from pathlib import Path

import numpy as np

from . import bundle, film, house, motion, plan, png, reference, sheets, stamp, style, twins
from . import sketch as sketches
from .clock import Clock
from .look import bare, compare, gaze, loose, look, spread
from .stage import moment, play


DRAFT = '''"""{name}의 초안. 선의 떨림까지 옮겨져 있다. 비율은 그대로 두고 윤곽을 다듬는다."""
from dotwright.brief import Brief
from dotwright.stamp import still

SKETCH = dict(path={path!r}, dots={dots}, close={close}, box={box})  # sheet가 스케치와 나란히 놓고 윤곽을 견준다
BRIEF = Brief(
    sentence="",  # 스케치를 보고 하게 될 말
    keep=(),      # 그린 사람이 크게, 진하게 그린 것
    drop={{}},      # 그리지 않은 것. 되살리지 않는다
    push="",      # 그린 사람이 이미 과장한 것
    size=({w}, {h}), colors=12,
)
COLORS = {colors}
ART = """
{art}
"""


def draw():
    return [still(ART, COLORS, bare="l")]
'''


def photo(args):
    image = reference.load(args.file, args.box)
    planes, who, lines = reference.study(image, args.dots)
    target = args.out / f"{args.file.stem}.study.png"
    png.write(target, reference.board([image, planes, who]))
    print("\n".join(lines))
    print(f"왼쪽부터 사진, 큰 면, 대상으로 본 자리입니다. 눈으로 확인하세요: {target}")
    print("면 그림을 그대로 옮기지 마세요. BRIEF부터 쓰고, 사진은 덮고 그립니다.")


def sketch(args):
    image = reference.load(args.file, args.box)
    rows, colors, lines, crop = sketches.draft(image, args.dots, args.close)
    draft = args.out / f"{args.file.stem}.py"
    if draft.exists():
        sys.exit(f"{draft}가 이미 있습니다. 다듬던 그림을 덮어쓰지 않습니다. --out으로 다른 폴더를 주세요.")
    draft.write_text(DRAFT.format(name=args.file.name, path=os.path.relpath(args.file.resolve(), args.out.resolve()), dots=args.dots, close=args.close, box=args.box, w=len(rows[0]), h=len(rows),
                                  colors=repr(colors), art="\n".join(rows)), encoding="utf-8")
    seen = stamp.pixels(stamp.mat(stamp.still("\n".join(rows), colors, bare="l"), "#8fb4a8", pad=2))
    target = args.out / f"{args.file.stem}.study.png"
    png.write(target, reference.board([crop, seen]))
    print("\n".join(lines))
    print(f"왼쪽은 스케치, 오른쪽은 초안입니다. 눈으로 확인하세요: {target}")
    print(f"초안: {draft}  BRIEF가 비어 있어 아직 돌지 않습니다. 채운 뒤 색과 윤곽을 다듬으세요.")


def match(args):
    image = reference.load(args.file, None)
    small, scale, who, lines = style.study(image, args.box, args.scale)
    keep = args.out / f"{args.file.stem}.native.png"
    png.write(keep, small)
    grow = max(round(720 / max(small.shape[:2])), 1)
    panels = [np.repeat(np.repeat(small[..., :3], grow, 0), grow, 1)]
    high = panels[0].shape[0]
    if who is not None and who.any():
        ys, xs = np.nonzero(who)
        one = np.where(who[..., None], small[..., :3], 200)[max(ys.min() - 1, 0):ys.max() + 2, max(xs.min() - 1, 0):xs.max() + 2].astype(np.uint8)
        big = max(min(high // one.shape[0], 12), 1)
        one = np.repeat(np.repeat(one, big, 0), big, 1)
        panels.append(np.pad(one[:high], ((0, high - min(one.shape[0], high)), (0, 0), (0, 0)), constant_values=200))
    names, _, count = style._names(style._calm(small))
    panels.append(style.swatches(names, count, high))
    target = args.out / f"{args.file.stem}.study.png"
    png.write(target, np.concatenate([np.pad(p, ((8, 8), (8, 8), (0, 0)), constant_values=32) for p in panels], 1))
    print("\n".join(lines))
    print(f"화면, 고른 자리, 재질처럼 묶은 색입니다. 눈으로 확인하세요: {target}")
    print(f"원래 도트의 그림: {keep}")
    print(f"그림 파일에 MATCH = dict(path='{keep}'{f', box={args.box}' if args.box else ''}, at=(x, y))를 적으면(path는 그림 파일에서부터 센 경로) sheet가 규칙을 벗어난 곳을 알려 주고 화면에 놓아 봅니다. 장면이면 Scene(palette=style.colors(경로))입니다.")


def clip(args):
    frames, fps = motion.read(args.file)
    keys, lines = motion.study(frames, fps)
    target = args.out / f"{args.file.stem}.study.png"
    png.write(target, motion.strip(frames, max(480 // frames.shape[2], 1), 4, keys))
    print("\n".join(lines))
    print(f"늘어놓은 순간 (초): {', '.join(f'{k / fps:.2f}' for k in keys)}. 마지막 칸은 자주 바뀐 자리입니다: {target}")
    print("장면을 베끼지 마세요. 어디서 멈추고 어디서 빨라지는지, 무엇이 먼저 가고 무엇이 뒤따르는지만 가져옵니다.")


def cast(args):
    module = runpy.run_path(str(args.file))
    one, name = module["CAST"], args.file.stem
    image, table = one.sheet()
    png.write(args.out / f"{name}.cast.png", image)
    (args.out / f"{name}.cast.json").write_text(json.dumps(table, ensure_ascii=False, indent=1))
    png.write(args.out / f"{name}.cast@{args.scale}x.png", one.board(args.scale, only=args.move))
    film.save(args.out / f"{name}.cast.anim.png", one.parade(), 12, args.scale)
    for line in one.check():
        print("  걸림:", line)
    brief = module.get("BRIEF")
    for line in brief.check(one.pose("front")) if brief else ("BRIEF가 없습니다. 그리기 전에 무엇을 남길지 정하세요.",):
        print("  걸림: 계획.", line)
    w, h = one.size
    count = one.used()
    if brief and count > brief.colors:
        print(f"  걸림: 계획. 온 시트에 쓴 색이 {count}개로 BRIEF의 {brief.colors}개보다 많습니다. 겹친 곳의 그늘이 새 색을 만들었으면 Cast(closed=True)로 COLORS 안에서만 고르게 하세요.")
    print(f"{w}x{h} 칸, {len(one.ways)}방향, 동작 {', '.join(f'{k}({v[0]}장/초)' for k, v in one.moves.items())}, 온 시트의 색 {count}개, 키 {one.tall()}도트, 발밑 {table['foot']}")
    print(f"확대해서 보세요: {args.out / name}.cast@{args.scale}x.png")
    print(f"시트 {args.out / name}.cast.png, 자리 {args.out / name}.cast.json, 함께 움직인 그림 {args.out / name}.cast.anim.png")


def given(module, file):
    """그림 파일에 적힌 사진이나 스케치. 경로는 그림 파일에서부터 센다."""
    source = module.get("SKETCH") or module.get("PHOTO")
    if not source:
        return None, None
    source = dict(path=source) if isinstance(source, str) else source
    return source, reference.load(file.resolve().parent / source["path"], source.get("box"))


def guise(args):
    pictures = {}
    for path in args.add or ():
        if path.suffix == ".py":
            drawn = runpy.run_path(str(path))["draw"]()
            pictures.update({path.stem if len(drawn) == 1 else f"{path.stem}_{k}": house.cut(stamp.pixels(c)) for k, c in enumerate(drawn)})
        else:
            pictures[path.stem] = house.cut(reference.load(path), args.box)
    if pictures:
        known = house.names()
        folder = house.find(args.name) if args.name in known or (args.name / Path("style.json")).exists() else args.name if len(args.name.parts) > 1 else Path("styles") / args.name
        if (folder / "style.json").exists() and args.kind in house.load(folder)["kinds"]:  # 표본이 될 그림도 먼저 견준다
            for name, image in pictures.items():
                for line in house.check(image, house.load(folder), args.kind):
                    print(f"  벗어남: {name}. {line}")
        house.add(folder, pictures, args.kind)
    else:
        folder = house.find(args.name)
    data = house.load(folder)
    kind = args.kind if args.kind in data["kinds"] else next(iter(data["kinds"]))
    print(house.order(data, folder, args.ask, kind))
    for line in house.blanks(data):
        print(f"\n비어 있습니다: {folder / 'style.json'}의 {line}")
    target = args.out / f"{folder.name}.samples.png"
    png.write(target, house.row([image for *_, image in house.samples(folder)], args.scale))
    print(f"\n표본을 한 줄로 세운 그림입니다. 눈으로 확인하세요: {target}")


def sheet(args):
    module = runpy.run_path(str(args.file))
    canvases, brief = module["draw"](), module.get("BRIEF")
    source, image = given(module, args.file)
    picture = compare(canvases, args.scale)
    if source:
        picture = np.concatenate([reference.board([image], picture.shape[0] - 24), picture], 1)
    png.write(args.out / f"{args.file.stem}.sheet.png", picture)
    wanted = sketches.draft(image, source["dots"], source.get("close", 1.0))[0] if module.get("SKETCH") else None
    eyes = module.get("LOOKS", {})
    eyes = eyes if isinstance(eyes, dict) else {0: eyes}
    for k, canvas in enumerate(canvases):
        name = args.file.stem if len(canvases) == 1 else f"{args.file.stem}_{k}"
        stamp.save(args.out / f"{name}.png", canvas)
        stamp.save(args.out / f"{name}@{args.scale}x.png", canvas, args.scale)
        print(f"{args.out / name}.png  {len(canvas[0])}x{len(canvas)}")
        for line in (*(brief.check(canvas) if brief else ["BRIEF가 없습니다. 그리기 전에 줄이기 계획부터 쓰세요."]), *look(canvas, (*module.get("FACE", ()), *(style.rimless(canvas) if module.get("MATCH") else ())), apart=module.get("APART", 0))):
            print("  걸림:", line)
        for line in gaze(canvas, *eyes[k]) if k in eyes else ():
            print("  걸림: 눈길.", line)
        if wanted:
            share = sketches.match(canvas, wanted)
            print(f"  스케치 윤곽과 {share:.0%} 겹칩니다. 크게 벗어났는지만 보는 값입니다." + (" 그린 사람이 정한 비율에서 벗어났습니다. 까닭이 없으면 되돌리세요." if share < 0.8 else ""))
    want = module.get("MATCH")
    if want:
        path = args.file.resolve().parent / want["path"]
        for k, canvas in enumerate(canvases):
            for line in style.check(canvas, path, want.get("box")):
                print(f"  걸림: 화풍{f' {k}' if len(canvases) > 1 else ''}.", line)
        if "at" in want:
            placed = [style.place(canvas, path, *want["at"], want.get("front")) for canvas in canvases]
            png.write(args.out / f"{args.file.stem}.match.close.png", style.close_up(placed[-1], canvases[-1], *want["at"]))
            png.write(args.out / f"{args.file.stem}.match.png", np.concatenate(placed, 0), max(round(960 / placed[0].shape[1]), 1))
            print(f"참고 화면에 놓아 본 그림입니다. 새것만 튀면 화풍이 다른 것입니다: {args.out / args.file.stem}.match.png, 둘레를 키운 것은 .match.close.png")
    if module.get("STYLE"):
        folder, kind = house.find(module["STYLE"], args.file.resolve().parent), module.get("KIND", "사람")
        data, drawn = house.load(folder), [house.cut(stamp.pixels(canvas)) for canvas in canvases]
        for k, image in enumerate(drawn):
            for line in house.check(image, data, kind):
                print(f"  걸림: 그림체{f' {k}' if len(drawn) > 1 else ''}.", line)
        target = args.out / f"{args.file.stem}.style.png"
        png.write(target, house.row([*(image for *_, image in house.samples(folder, kind if kind in data["kinds"] else None)), *drawn], args.scale, mark=len(drawn)))
        print(f"표본 옆에 세워 본 그림입니다. 밑줄 친 새것만 튀면 그림체가 다른 것입니다: {target}")
    if "SEATED" in module:
        for line in sheets.seated(module["SEATED"]):
            print("  걸림: 앉은 몸.", line)
        print(f"머리가 키의 {sheets.head_share(module['SEATED']):.0%}입니다.")
    print(f"확대해서 보세요: {args.out / args.file.stem}.sheet.png")


def layouts(args):
    plans = runpy.run_path(str(args.file))["LAYOUTS"]
    if len(plans) < 3:
        sys.exit(f"후보가 {len(plans)}개입니다. 시점이나 사람의 자리가 서로 다른 것을 셋 이상 적으세요.")
    drawn = [p.draw() for p in plans.values()]
    target = args.out / f"{args.file.stem}.layouts.png"
    png.write(target, plan.board(drawn, args.scale))
    for (name, p), d in zip(plans.items(), drawn):
        print(name)
        for line in plan.measure(p, d):
            print("  " + line)
    names = list(plans)
    for i in range(len(names)):
        for j in range(i):
            if plan.alike(drawn[i], drawn[j]) > 0.6:
                print(f"걸림: '{names[j]}'와 '{names[i]}'가 거의 같습니다. 시점이나 사람의 자리를 크게 바꾸세요.")
    print(f"확대해서 보고 고르세요. 왼쪽부터 적은 차례이고, 아래는 눈을 가늘게 뜬 그림입니다: {target}")


def draw(args):
    start, name = time.perf_counter(), args.file.stem
    module = runpy.run_path(str(args.file))
    loop, brief = module["LOOP"], module.get("BRIEF")
    args.colors = args.colors or min(max(63, brief.colors if brief else 0), 200)
    if args.time is None:
        frames, result = play(args.file, args.colors)
        targets = [args.out / f"{name}.{kind}" for kind in args.film or ("anim.png",)]
        for target in targets:
            film.save(target, frames, loop.fps, args.scale)
        target = ", ".join(map(str, targets))
        summary = f"{len(frames)}프레임 {loop.fps}fps"
        png.write(args.out / f"{name}.strip.png", motion.strip(frames, 2 if frames.shape[2] <= 260 else 1, picks=sorted({*motion.moments(frames), *(int(t * loop.fps) % len(frames) for t in module.get("MOMENTS", ()))})))
        for line in motion.watch(frames, loop.fps):
            print("  걸림: 움직임.", line)
        print(f"여러 순간을 늘어놓은 그림입니다. 마지막 칸은 움직인 자리입니다. 눈으로 확인하세요: {args.out / name}.strip.png")
    else:
        image, result = moment(args.file, Clock(args.time, loop.seconds), args.colors, args.camera)
        target, summary = args.out / f"{name}@{args.scale}x.png", f"{args.time}초의 그림"
        png.write(args.out / f"{name}.png", image)
        png.write(target, image, args.scale)
        for view, picture in result.views.items() if args.views else ():
            png.write(args.out / f"{name}.{view}.png", picture, args.scale)
    if args.layers:
        folder = args.out / f"{name}-layers"
        summary += f"  조각 {bundle.write(folder, name, result.scene, result.layers, loop.fps)}장 → {folder}"
    print(f"{target}  {result.scene.view}x{result.scene.height}  {summary}  ({time.perf_counter() - start:.1f}초 만에 그림)")
    for line in brief.scene(result.image) if brief and args.time is not None else ():
        print("  걸림:", line)
    for line in getattr(result, "notes", ()):
        print(" ", line)
    for art, x, y in getattr(result, "cast", ()):
        apart = loose(art)
        if len(apart) > module.get("APART", 0):
            print(f"  걸림: ({x}, {y})에 세운 그림에 검은 테두리로만 닿은 덩어리가 있습니다. 그림 안의 자리 {', '.join(f'({a}, {b}) {c}x{d}' for a, b, c, d in apart[:3])}. 목이나 손이 끊겼는지 보고, 일부러 뗀 것이면 APART = 개수를 적으세요.")
    for wall, share, part, (x, y, w, h) in bare(result.scene, result.cast) if brief and brief.things and args.time is not None else ():
        if share > 0.03 and part > 0.2:
            print(f"  걸림: {wall}의 {part:.0%}가 비었습니다. ({x}, {y})에서 {w}x{h}입니다. 봉, 선반, 간판처럼 걸 것을 하나 두거나 문장이 비우라고 하는지 보세요.")
    solid = [layer for layer in result.scene.layers if layer.mask.any()]
    if not result.scene.rays and result.scene.view >= 150 and solid:  # 옆에서 본 풍경에 앞과 뒤가 있는가
        thin = (["맨 앞에 걸치는 것이 없습니다. 화면 구석에 짙은 가지, 갈대, 난간을 하나 두고 depth를 음수로 주세요"] if min(layer.depth for layer in solid) >= 0 else [])
        thin += ["먼 것이 없습니다. 수평선 위에 산이나 숲, 건물의 윤곽을 한두 겹 두세요"] if sum(layer.depth >= 60 for layer in solid) < 1 else []
        if thin:
            print(f"  볼 곳: 깊이. {'. '.join(thin)}. 문장이 텅 빈 곳을 말하는 그림이면 그대로 둡니다.")
    if args.time is not None:
        rim, middle, dark, bright = spread(image)
        print(f"  밝기: 가장자리 {rim:.2f}, 가운데 {middle:.2f}, 어두운 곳 {dark:.0%}, 밝은 곳 {bright:.0%}. 해 질 녘과 밤이면 가운데가 0.2 넘게 밝은 편이 낫습니다.")
    for line in twins.check(result.scene):
        print("닮은 모양:", line)


def main():
    parser = argparse.ArgumentParser(prog="dotwright", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    kinds = parser.add_subparsers(required=True)
    for run in (match, clip):
        sub = kinds.add_parser(run.__name__)
        sub.set_defaults(run=run)
        sub.add_argument("file", type=Path)
        sub.add_argument("--out", type=Path, default=Path("out"), help="저장할 폴더 (기본 out)")
        if run is match:
            sub.add_argument("--box", type=lambda v: tuple(map(float, v.split(","))), help="따로 잴 인물이나 물건 하나. 왼쪽,위,오른쪽,아래를 0~1로")
            sub.add_argument("--scale", type=float, help="도트 하나가 몇 칸인지 아는 경우. 배율을 잘못 읽었을 때 준다")
    for run, dots in ((photo, 40), (sketch, 40)):
        sub = kinds.add_parser(run.__name__)
        sub.set_defaults(run=run)
        sub.add_argument("file", type=Path)
        sub.add_argument("--out", type=Path, default=Path("out"), help="저장할 폴더 (기본 out)")
        sub.add_argument("--dots", type=int, default=dots, help="그림의 긴 변(도트)")
        sub.add_argument("--box", type=lambda v: tuple(map(float, v.split(","))), help="쓸 부분만. 왼쪽,위,오른쪽,아래를 0~1로")
        if run is sketch:
            sub.add_argument("--close", type=float, default=1.0, help="끊긴 선을 이어 줄 거리(도트)")
    sub = kinds.add_parser("style")
    sub.set_defaults(run=guise)
    sub.add_argument("name", type=Path, help="그림체의 이름이나 폴더")
    sub.add_argument("--add", type=Path, nargs="+", help="표본으로 더할 그림이나 그림 파일(.py)")
    sub.add_argument("--box", type=lambda v: tuple(map(float, v.split(","))), help="그림에서 인물 하나의 자리. 왼쪽,위,오른쪽,아래를 0~1로")
    sub.add_argument("--kind", default="사람", help="표본의 갈래. 사람, 짐승처럼 비율이 다른 것을 나눈다 (기본 사람)")
    sub.add_argument("--ask", default="", help="새로 그릴 캐릭터. 지시서의 제목에 들어간다")
    sub.add_argument("--scale", type=int, default=6, help="확대 배율")
    sub.add_argument("--out", type=Path, default=Path("out"), help="저장할 폴더 (기본 out)")
    for run, scale in ((cast, 4), (sheet, 8), (layouts, 2), (draw, 3)):
        sub = kinds.add_parser(run.__name__)
        sub.set_defaults(run=run)
        sub.add_argument("file", type=Path)
        sub.add_argument("--out", type=Path, default=Path("out"), help="저장할 폴더 (기본 out)")
        sub.add_argument("--scale", type=int, default=scale, help="확대 배율")
        if run is cast:
            sub.add_argument("--move", help="판에 볼 동작 하나의 이름. 시트에는 모두 들어간다")
    sub.add_argument("--colors", type=int, help="배경의 최대 색 수. 비우면 BRIEF의 colors이고 적어도 63이다")
    sub.add_argument("--time", type=float, help="이 순간(초)의 정지 그림만")
    sub.add_argument("--camera", type=int, default=0, help="화면 왼쪽 끝의 위치(도트)")
    sub.add_argument("--views", action="store_true", help="색, 노멀, 빛 같은 중간 결과도 (--time과 함께)")
    sub.add_argument("--layers", action="store_true", help="Unity용 조각 (--time 없이)")
    sub.add_argument("--film", type=lambda v: [one for one in v.split(",") if one in ("mp4", "gif")] or parser.error("--film은 mp4, gif, mp4,gif 가운데 하나입니다"), help="APNG 대신 만들 영상. mp4,gif로 둘 다")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if "file" in args:
        sys.path.insert(0, str(args.file.resolve().parent))
    args.run(args)


if __name__ == "__main__":
    main()
