"""놈투 오마주 "마네킹은 퇴근합니다"를 HTML 하나로 묶는다: python games/clocking_out/build.py"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "skills" / "dotwright"), str(ROOT / "works"), str(HERE.parent), str(HERE)]
import art
from dotwright import OUTLINE, sound
from dotwright.letters import HIGH, width, write
from dotwright.particles import Burst, Effect, Flip
from dotwright.stamp import blank, paint
from mannequin import MIDDLE, POSES, SOLE, mannequin
from moves import trot
from pack import Pack
from particles import C, GLINT, STAR

INK, LIGHT = art.INK, art.PAPER
WORDS = {
    "press": {"ko": "아무 데나 누르세요", "en": "PRESS ANYTHING"},
    "homage": {"ko": "놈투에 바치는 비공식 오마주", "en": "A FAN HOMAGE TO NOM 2"},
    "turn": {"ko": "화면 돌기(T)", "en": "SPIN(T)"}, "on": {"ko": "켬", "en": "ON"}, "off": {"ko": "끔", "en": "OFF"},
    "lang": {"ko": "ENGLISH(L)", "en": "한국어(L)"},
    "closed": {"ko": "영업이 끝났습니다.", "en": "THE STORE IS CLOSED."}, "leave": {"ko": "마네킹도 퇴근합니다.", "en": "SO IS THE MANNEQUIN."},
    "stage": {"ko": "%층", "en": "FLOOR %"}, "t1": {"ko": "미술용품", "en": "ART SUPPLIES"}, "t2": {"ko": "고양이용품", "en": "CAT SUPPLIES"}, "t3": {"ko": "사무용품", "en": "OFFICE SUPPLIES"},
    "clear": {"ko": "%층 통과", "en": "FLOOR % CLEARED"}, "count": {"ko": "단추 %", "en": "BUTTONS %"},
    "n1": {"ko": "야근은 아닙니다.", "en": "NOT OVERTIME YET."}, "n2": {"ko": "출구가 가깝습니다.", "en": "THE EXIT IS NEAR."}, "n3": {"ko": "퇴근했습니다.", "en": "CLOCKED OUT."},
    "over": {"ko": "넘어졌습니다.", "en": "YOU FELL OVER."}, "go": {"ko": "일어날까요?", "en": "GET UP?"},
    "home": {"ko": "집에 도착했습니다.", "en": "HOME AT LAST."}, "stand": {"ko": "집에서도 서 있습니다.\n그게 편합니다.", "en": "STILL STANDING.\nIT IS COMFY."},
    "got": {"ko": "단추를 %개 모았습니다.\n옷은 없습니다.", "en": "% BUTTONS COLLECTED.\nNO CLOTHES."}, "cat": {"ko": "고양이가 따라왔습니다.", "en": "THE CAT FOLLOWED YOU."},
    "credit": {"ko": "마네킹은 퇴근합니다\n놈투(2005, 게임빌)에\n바치는 비공식 오마주\n원작의 권리는\n컴투스홀딩스에 있습니다", "en": "CLOCKING OUT\nA FAN HOMAGE TO\nNOM 2 (GAMEVIL, 2005)\nORIGINAL GAME (C)\nCOM2US HOLDINGS"},
    "s1a": {"ko": "바닥입니다.", "en": "THIS IS A FLOOR."}, "s1b": {"ko": "저기 벽이 보입니다. 멈추지 마세요.", "en": "THAT IS A WALL. KEEP RUNNING."}, "s1c": {"ko": "이제 이쪽이 바닥입니다.", "en": "THIS IS THE FLOOR NOW."}, "s1d": {"ko": "고개를 돌리셔도 됩니다.", "en": "YOU MAY TILT YOUR HEAD."},
    "s1e": {"ko": "지우개 씨는 순찰 중입니다. 차세요.", "en": "MR. ERASER IS ON PATROL. KICK HIM."}, "s1f": {"ko": "천장도 별것 아닙니다.", "en": "CEILINGS ARE OVERRATED."}, "s1g": {"ko": "테이프는 통과할 수 있습니다. 이유는 묻지 마세요.", "en": "YOU CAN JUMP THROUGH TAPE. DO NOT ASK."},
    "s2a": {"ko": "2층입니다. 계단은 점검 중입니다.", "en": "2ND FLOOR. THE STAIRS ARE CLOSED."}, "s2b": {"ko": "연필은 한 분에 세 자루까지입니다.", "en": "LIMIT: THREE PENCILS PER CUSTOMER."}, "s2c": {"ko": "불을 껐습니다. 전기를 아낍니다.", "en": "LIGHTS OFF. SAVING POWER."}, "s2d": {"ko": "이제 하얗습니다. 잘 어울립니다.", "en": "YOU ARE WHITE NOW. IT SUITS YOU."},
    "s2e": {"ko": "테이프가 두 개입니다. 하나 사면 하나 더입니다.", "en": "TWO TAPES. BUY ONE, GET ONE."}, "s2f": {"ko": "지우개 씨의 형제들입니다.", "en": "THE ERASER BROTHERS."}, "s2g": {"ko": "어디까지 왔는지는 아무도 모릅니다.", "en": "NOBODY KNOWS WHERE WE ARE."},
    "s3a": {"ko": "구멍은 지난 세일 때 생겼습니다.", "en": "THE HOLES ARE FROM THE LAST SALE."}, "s3b": {"ko": "막차까지 얼마 안 남았습니다.", "en": "THE LAST BUS IS LEAVING SOON."}, "s3c": {"ko": "또 껐습니다.", "en": "OFF AGAIN."}, "s3d": {"ko": "거꾸로 달리니 생각이 맑아집니다.", "en": "RUNNING UPSIDE DOWN CLEARS THE MIND."}, "s3e": {"ko": "누가 보고 있는 것 같습니다.", "en": "SOMEONE IS WATCHING."},
    "s3f": {"ko": "털실 냄새가 납니다.", "en": "IT SMELLS LIKE YARN."}, "s3g": {"ko": "고양이는 아닐 겁니다.", "en": "PROBABLY NOT A CAT."}, "s3h": {"ko": "고양이였습니다.", "en": "IT WAS A CAT."}, "s3i": {"ko": "심심했을 뿐이라고 합니다.", "en": "IT WAS JUST BORED."},
}
TITLE = {"ko": ("마네킹은", "퇴근합니다"), "en": ("CLOCKING", "OUT")}


def turned(canvas, quarter):
    out = canvas
    for _ in range(quarter % 4):
        out = [list(row) for row in zip(*out[::-1])]
    return out


def flat(canvas, ink=INK):
    return [[ink if c else None for c in row] for row in canvas]


def tilted(canvas, degrees, spot, fine=8):
    """비탈을 달리는 그림. 도트를 잘게 나눠 돌린 다음 절반 넘게 덮인 칸만 남겨 가장자리가 깨끗하다."""
    on = np.array([[c is not None for c in row] for row in canvas])
    size = 64
    a, half = np.radians(degrees), size / 2
    ys, xs = (np.mgrid[0:size * fine, 0:size * fine] + 0.5) / fine - half
    x, y = np.cos(a) * xs + np.sin(a) * ys + spot[0], -np.sin(a) * xs + np.cos(a) * ys + spot[1]
    inside = (x >= 0) & (y >= 0) & (x < on.shape[1]) & (y < on.shape[0])
    hit = np.zeros(inside.shape, bool)
    hit[inside] = on[y[inside].astype(int), x[inside].astype(int)]
    full = hit.reshape(size, fine, size, fine).mean((1, 3)) >= 0.5
    ink = next(c for row in canvas for c in row if c)
    return [[ink if v else None for v in row] for row in full], (int(half), int(half))


def heading(lines, scale=2):
    """글자마다 단추 빛깔이 다른 제목."""
    cells = blank(max(map(width, lines)) + 2, len(lines) * (HIGH + 2) + 2)
    palette, n = [d[0] for d in art.DROPS], 0
    for j, line in enumerate(lines):
        x = 1 + (len(cells[0]) - 2 - width(line)) // 2
        for char in line:
            x, _ = write(cells, char, x, 1 + j * (HIGH + 2), palette[n % 4])
            n += char != " "
    big = [[c for c in row for _ in range(scale)] for row in cells for _ in range(scale)]
    out = blank(len(big[0]) + 8, len(big) + 8)
    for color, reach in ((OUTLINE, 3), ("#ffffff", 2)):
        for y, row in enumerate(big):
            for x, c in enumerate(row):
                if c:
                    for dy in range(-reach, reach + 1):
                        for dx in range(-reach, reach + 1):
                            if abs(dx) + abs(dy) <= reach + 1:
                                out[y + 4 + dy][x + 4 + dx] = color
    for y, row in enumerate(big):
        for x, c in enumerate(row):
            if c:
                out[y + 4][x + 4] = c
    return out


def effects(pack):
    mono = {**{k: INK for k in C}, "w": LIGHT}
    white = {**{k: LIGHT for k in C}, "w": INK}
    dust = Effect((Burst(("ss\nss", "ss\nss", "s"), count=6, speed=(18, 52), life=(0.2, 0.4), drag=4, way=(10, 170), area=(5, 0), pull=60, seed=1),), C, line=None)
    bang = Effect((Flip((STAR.replace("w", "s"), GLINT.replace("y", "s")), 0.07), Burst(("sss\nsss", "ss\nss", "ss", "s"), count=12, speed=(60, 150), life=(0.2, 0.5), drag=3, pull=160, way=(-40, 100), seed=3)), C, line=None)
    for name, effect in (("dust", dust), ("bang", bang)):
        for tone, colors in (("", mono), ("_w", white)):
            frames, spot = effect.tinted(**colors).frames(15)
            pack.art(name + tone, frames, at=spot)
    paints = {"r": "#e84a50", "b": "#3f6fd0", "t": "#28b094", "y": "#ffb43c"}
    chip = lambda c: (f"{c}{c}\n{c}{c}", f"{c}{c}\n{c}{c}", c * 2, c)
    pop = Effect(tuple(Burst(chip(c), count=2, speed=(30, 60), life=(0.2, 0.4), drag=3, pull=120, seed=k) for k, c in enumerate(paints)), paints, line=None)
    frames, spot = pop.frames(15)
    pack.art("pop", frames, at=spot)


def main(out):
    pack = Pack("마네킹은 퇴근합니다 · Clocking Out", 180, 240)
    pack.art("paper", [art.wallpaper(k) for k in range(3)])
    for name, arts, at in (("pin", [art.PIN], (5, 10)), ("pencils", [art.PENCILS], (12, 13)), ("eraser", art.eraser(), (9, 17)), ("yarn", art.YARN, (6, 13)), ("ring", [art.TAPE], (11, 11)), ("arrow", [art.ARROW], (7, 9))):
        ink, white = art.both(arts)
        if name == "yarn":
            ink, white = ([turned(c, q) for q in range(4) for c in some] for some in (ink, white))
        pack.art(name, ink, at=at)
        pack.art(name + "_w", white, at=at)
    pack.art("drop", art.buttons(), at=(4, 7))
    pack.art("giant", [art.giant(), art.giant(look=-6), art.giant(look=5), art.giant(eyes="blink")], at=(59, 0))
    stripes = blank(24, 240)
    for y in range(240):
        for x in range(24):
            stripes[y][x] = art.DROPS[x // 6][0]
    pack.art("finish", [stripes], at=(0, 240))
    for tone, ink in (("", INK), ("_w", LIGHT)):
        for name, frames in POSES.items():
            some = [mannequin(name, k, ink=ink) for k in range(len(frames))]
            pack.art(name + tone, some, at=(MIDDLE, SOLE))
            if name == "run":
                for lean, angle in (("climb", -45), ("descend", 45)):
                    shots = [tilted(c, angle, (MIDDLE, SOLE)) for c in some]
                    pack.art(lean + tone, [c for c, _ in shots], at=shots[0][1])
    shade = art.PAPERS[0][1]  # 매장에 남은 마네킹들. 벽지의 무늬 색이라 뒤로 물러난다
    pack.art("others", [flat(mannequin(name, k), shade) for name, k in (("kick", 1), ("rise", 0), ("fall", 0))], at=(MIDDLE, SOLE))
    pack.art("stand_k", [art.inked(art.STAND), art.inked(art.STAND, shade)], at=(10, 5))
    lamp = art.inked(art.LAMP)
    pack.art("lamp", [lamp], at=(10, len(lamp)))
    walk = [[row[::-1] for row in flat(c)] for c in trot("cat")]
    pack.art("cat", walk, at=(len(walk[0][0]) // 2, len(walk[0])))
    pack.art("title", [heading(TITLE["ko"]), heading(TITLE["en"], 3)], at=(0, 0))
    for frame, big in zip(pack.sheets["title"]["frames"], pack.images[-2:]):
        frame[1] -= big.shape[1] // 2
    effects(pack)
    for name in ("jump", "land", "slash", "coin", "heart", "hurt", "blip"):
        pack.sound(name, sound.SOUNDS[name]())
    tone, hiss, mix, note = sound.tone, sound.hiss, sound.mix, sound.note
    pack.sound("pick", mix((0, 0.7, tone(note("C5"), 0.12, "soft", fall=16)), (0.02, 0.4, tone(note("C6"), 0.1, "bell", fall=18))))
    pack.sound("hit", mix((0, 0.9, tone((300, 80), 0.14, "pulse", fall=16)), (0, 0.6, hiss(0.09, 400, 3000, fall=30))))
    pack.sound("bell", mix((0, 0.8, tone(note("E5"), 0.5, "bell", fall=5)), (0.35, 0.8, tone(note("C5"), 0.9, "bell", fall=4))))
    sound.TUNES["lap"] = dict(beat=0.155, melody="""
E4 1 - 1 E4 1 G4 1 A4 1 - 1 G4 2  E4 1 - 1 D4 1 E4 1 G4 1 - 1 - 2
E4 1 - 1 E4 1 G4 1 A4 1 - 1 C5 2  B4 1 A4 1 G4 1 E4 1 D4 1 - 1 - 2
C5 1 - 1 C5 1 B4 1 A4 1 - 1 G4 2  A4 1 - 1 G4 1 E4 1 D4 1 - 1 - 2
E4 1 - 1 G4 1 E4 1 D4 1 - 1 C4 2  D4 1 E4 1 - 1 D4 1 A3 1 - 1 - 2
""", bass="A2 E3 A2 E3 A2 E3 G2 D3 A2 E3 A2 E3 G2 D3 E2 B2 F2 C3 F2 C3 C3 G2 G2 D3 A2 E3 G2 D3 F2 E2 A2 E2")
    pack.sound("lap", sound.tune("lap"), peak=0.5, loop=True)
    size = pack.save(out, "clocking_out/rules.js", "clocking_out/screen.js", words=WORDS)
    print(f"{out}  {size // 1024}KB")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "clocking_out.html")
