"""위에서 본 게임 "주소가 없습니다"를 HTML 하나로 묶는다: python games/mail/build.py"""
import base64
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "skills" / "dotwright"), str(ROOT / "works"), str(HERE.parent), str(HERE)]
import village
from beasts import BEASTS, beast
from dotwright import OUTLINE, render, sound, ui
from dotwright.clock import Loop
from dotwright.color import from_oklab, to_linear, to_oklab, to_srgb
from dotwright.letters import HIGH, width, write
from dotwright.particles import Burst, Effect, Flip
from dotwright.stamp import blank, outline, paint, stamp, still
from pack import Pack
from particles import C, EFFECTS, FIRE, LOGS
from postman import CAST, LETTER, COLORS as SUIT

WHO = ("capybara", "mossback", "deer", "bear", "cat", "fox")
SPOT = {"capybara": (414, 106), "mossback": (242, 278), "deer": (170, 50), "bear": (204, 305), "cat": (214, 150), "fox": (488, 170)}
WORDS = {
    "press": {"ko": "눌러서 배달 시작", "en": "PRESS TO DELIVER"}, "lang": {"ko": "ENGLISH(L)", "en": "한국어(L)"},
    "start": {"ko": "편지는 다섯 통인데 주소가 없습니다.", "en": "FIVE LETTERS. NO ADDRESSES."}, "other": {"ko": "%통 (X: 다른 편지)", "en": "% LEFT (X: NEXT)"},
    "goback": {"ko": "우체통으로 돌아가기", "en": "BACK TO THE MAILBOX"},
    "to_capybara": {"ko": "늘 젖어 있는 분께", "en": "TO THE WET ONE"}, "to_mossback": {"ko": "돌인 척하는 분께", "en": "TO THE ONE PLAYING ROCK"}, "to_deer": {"ko": "머리에 나무가 난 분께", "en": "TO THE ONE WITH A TREE ON TOP"},
    "to_bear": {"ko": "잠깐만 잔다던 분께", "en": "TO THE ONE JUST RESTING"}, "to_cat": {"ko": "주인인 줄 아는 분께", "en": "TO THE ONE IN CHARGE"}, "to_fox": {"ko": "편지를 못 받은 분께", "en": "TO THE ONE WITH NO MAIL"},
    "name_capybara": {"ko": "카피바라", "en": "CAPYBARA"}, "name_mossback": {"ko": "돌(?)", "en": "ROCK(?)"}, "name_deer": {"ko": "사슴", "en": "DEER"}, "name_bear": {"ko": "곰", "en": "BEAR"}, "name_cat": {"ko": "고양이", "en": "CAT"}, "name_fox": {"ko": "여우", "en": "FOX"}, "name_box": {"ko": "우체통", "en": "MAILBOX"},
    "capybara_no": {"ko": "제 편지는 벌써 젖어 있을 겁니다. 그건 아닙니다.", "en": "MINE WOULD BE SOGGY BY NOW. NOT THAT ONE."}, "capybara_yes1": {"ko": "등에 잠깐 앉아도 될까요? - 새", "en": "MAY I SIT ON YOUR BACK? - BIRD"}, "capybara_yes2": {"ko": "됩니다. 늘 됩니다.", "en": "YES. ALWAYS YES."}, "capybara_after": {"ko": "물이 딱 좋습니다. 들어오세요.", "en": "THE WATER IS FINE. COME IN."},
    "mossback_no": {"ko": "(돌입니다. 돌은 편지를 받지 않습니다.)", "en": "(A ROCK. ROCKS DO NOT GET MAIL.)"}, "mossback_yes1": {"ko": "거기 계신 거 다 압니다. - 새", "en": "I KNOW YOU ARE IN THERE. - BIRD"}, "mossback_yes2": {"ko": "들켰습니다. 십 년 동안 잘해 왔는데요.", "en": "CAUGHT. TEN GOOD YEARS, TOO."}, "mossback_after": {"ko": "(다시 돌입니다.)", "en": "(A ROCK AGAIN.)"},
    "deer_no": {"ko": "여기 걸어 두라는 건가요? 제 것이 아닙니다.", "en": "SHOULD I HANG IT UP HERE? NOT MINE."}, "deer_yes1": {"ko": "뿔에 둥지를 지어도 될까요? - 새", "en": "MAY I NEST ON YOUR ANTLERS? - BIRD"}, "deer_yes2": {"ko": "이미 지었던데요. 어쩐지 무거웠습니다.", "en": "ALREADY DID. THAT EXPLAINS THE WEIGHT."}, "deer_after": {"ko": "고개를 숙일 수가 없습니다.", "en": "I CAN NO LONGER BOW."},
    "bear_no": {"ko": "...방금 누웠습니다. 제 것이 아닙니다.", "en": "...I JUST LAY DOWN. NOT MINE."}, "bear_yes1": {"ko": "봄입니다. 이제 일어나세요. - 봄", "en": "IT IS SPRING. GET UP. - SPRING"}, "bear_yes2": {"ko": "작년 편지네요. 다시 자겠습니다.", "en": "THIS IS FROM LAST YEAR. GOOD NIGHT."}, "bear_after": {"ko": "...", "en": "..."},
    "cat_no": {"ko": "그건 제 것이 아닙니다. 이 마을은 제 것입니다.", "en": "THAT IS NOT MINE. THE VILLAGE IS."}, "cat_yes1": {"ko": "방세가 석 달 밀렸습니다. - 집주인", "en": "RENT IS 3 MONTHS LATE. - LANDLORD"}, "cat_yes2": {"ko": "모르는 사람입니다.", "en": "NEVER HEARD OF THEM."}, "cat_after": {"ko": "방세라는 말은 처음 듣습니다.", "en": "WHAT IS A RENT?"},
    "fox_no": {"ko": "제 것은 없지요? 괜찮습니다. 늘 그렇습니다.", "en": "NOTHING FOR ME? FINE. THE USUAL."}, "fox_yes1": {"ko": "매일 기다리시는 것 봤습니다. - 우체부", "en": "I SEE YOU WAIT EVERY DAY. - THE MAIL"}, "fox_yes2": {"ko": "글씨가 엉망이네요. 평생 간직하겠습니다.", "en": "TERRIBLE HANDWRITING. I WILL KEEP IT FOREVER."}, "fox_after": {"ko": "저는 편지를 받은 여우입니다.", "en": "I AM A FOX WHO GETS MAIL."},
    "box0": {"ko": "비어 있습니다. 편지는 모두 가방에 있습니다.", "en": "EMPTY. ALL LETTERS ARE IN THE BAG."}, "boxf": {"ko": "아직 한 통이 남았습니다.", "en": "ONE LETTER TO GO."}, "box1": {"ko": "편지지가 한 장 남아 있습니다.", "en": "ONE SHEET OF PAPER IS LEFT."}, "box2": {"ko": "아무것도 못 받은 이가 생각나서 한 통 썼습니다.", "en": "SOMEONE GOT NOTHING. YOU WRITE ONE."}, "box3": {"ko": "모르는 편지가 들어 있습니다. 오늘 제일 많이 걸은 분께", "en": "A NEW LETTER. TO THE ONE WHO WALKED THE MOST"},
    "me1": {"ko": "저녁 드시고 가세요. - 모두", "en": "STAY FOR DINNER. - EVERYONE"}, "me2": {"ko": "...주소가 없어도 왔습니다.", "en": "...IT CAME WITHOUT AN ADDRESS."},
    "all1": {"ko": "다섯 통을 모두 전했습니다.", "en": "ALL FIVE DELIVERED."}, "all2": {"ko": "우체통에 깃발이 올라갔습니다.", "en": "THE MAILBOX FLAG IS UP."},
    "end1": {"ko": "주소가 없어도, 갈 데는 다 갑니다.", "en": "NO ADDRESS. STILL ARRIVED."}, "end2": {"ko": "오늘 배달 끝", "en": "END OF THE ROUTE"}, "steps": {"ko": "%걸음 걸었습니다", "en": "% STEPS TODAY"},
}
TITLE = {"ko": ("주소가 없습니다",), "en": ("NO ADDRESS",)}
BOX = """
..RRRRRRRR....
.RRooooooRR...
RRRRRRRRRRRR..
RRRRRRRRRRRR..
RRRkkkkkkRRR..
RRRWWWWWWRRR..
RRRRRRRRRRRR..
rrrrrrrrrrrr..
.rrrrrrrrrr...
.....TT.......
.....TT.......
.....TT.......
.....TT.......
....TTTT......
"""
FLAG = "YYYY\nYYYY\nY...\nY...\nY...\nY..."
PALETTE = {**SUIT, "T": "#7c5040", "k": "#5c2030"}


KEEP, PULL = 0.58, 0.08  # 배경의 채도를 이만큼만 남기고, 밝기는 가운데로 조금 모은다


def calm(image):
    """배경만 차분하게. 풀과 길과 지붕이 인물만큼 진하면 누가 주인공인지 색으로 다툰다. 인물, 우체통, 창, 불은 부르지 않는다."""
    flat = image.reshape(-1, image.shape[-1])
    names, index = np.unique(flat[:, :3], axis=0, return_inverse=True)
    lab = to_oklab(to_linear(names / 255))
    lab[:, 1:] *= KEEP
    lab[:, 0] += (0.72 - lab[:, 0]) * PULL
    out = flat.copy()
    out[:, :3] = np.clip(np.round(to_srgb(from_oklab(lab)) * 255), 0, 255).astype(np.uint8)[index.ravel()]
    return out.reshape(image.shape)


def bundle(pack):
    scene = village.build(Loop(seconds=4, fps=4).at(0))
    shots = [render(village.build(Loop(seconds=4, fps=4).at(k)), 90) for k in range(4)]
    lit = render(village.build(Loop(seconds=4, fps=4).at(0), lit=True), 90)
    pack.art("ground", [calm(np.asarray(s.layers["ground"][0])) for s in shots])
    things = []
    for layer in scene.layers:
        if layer.name == "ground":
            continue
        name = layer.name.replace(" ", "_")
        pack.art(name, [calm(np.asarray(shots[0].layers[layer.name][0]))])
        if name.startswith("house"):
            on, off = np.asarray(lit.layers[layer.name][0]), np.asarray(shots[0].layers[layer.name][0])
            glass = np.where((on != off).any(-1, keepdims=True), on, 0)
            pack.art(name + "_lit", [glass])  # 저녁이 오면 켜진 창만 어둠 위에 다시 얹는다
        things.append([name, int(layer.base)])
    walls = village.solid(scene)[::2, ::2]
    return things, base64.b64encode(np.packbits(walls.reshape(-1))).decode()


def lying(name):
    """다리를 접고 엎드려 자는 모습. 숨을 쉬느라 등이 한 도트 오르내린다."""
    colors, art = BEASTS[name]
    rows = art.strip("\n").split("\n")
    wide = max(map(len, rows))
    rows = [r.ljust(wide, ".") for r in rows][:-2]
    eyes = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "e"]
    low = max(y for _, y in eyes)
    skin = next(c for x, y in eyes for c in (rows[y][x + 2:x + 3] or ".") if c not in ".e")
    grid = [list(r) for r in rows]
    for x, y in eyes:
        grid[y][x] = "e" if y == low else skin
        if y == low:
            grid[y][x + 1] = "e"
    out = []
    for squash in (0, 1):
        canvas = blank(wide + 2, len(grid) + 2)
        body = grid if not squash else grid[:len(grid) // 2] + grid[len(grid) // 2 + 1:]
        paint(canvas, "\n".join("".join(r) for r in body), 1, 1 + squash, {**colors, "e": OUTLINE})
        outline(canvas)
        out.append(canvas)
    return out


def waist(canvas, deep):
    """물에 잠긴 만큼 아래를 자른다."""
    return [row if y < len(canvas) - deep else [None] * len(row) for y, row in enumerate(canvas)]


def face(canvas):
    """대화 창에 들어갈 18x18 얼굴. 머리가 있는 오른쪽 위를 자른다."""
    top = next(y for y, row in enumerate(canvas) if any(row[-14:]))
    out = blank(18, 18)
    for y in range(18):
        for x in range(18):
            j, i = top + y, len(canvas[0]) - 18 + x
            if 0 <= j < len(canvas) and 0 <= i:
                out[y][x] = canvas[j][i]
    return out


def heading(lines, colors, scale=2):
    cells = blank(max(map(width, lines)) + 2, len(lines) * (HIGH + 2) + 2)
    n = 0
    for j, line in enumerate(lines):
        x = 1 + (len(cells[0]) - 2 - width(line)) // 2
        for char in line:
            x, _ = write(cells, char, x, 1 + j * (HIGH + 2), colors[n % len(colors)])
            n += char != " "
    big = [[c for c in row for _ in range(scale)] for row in cells for _ in range(scale)]
    out = blank(len(big[0]) + 8, len(big) + 8)
    for color, reach in ((OUTLINE, 3), ("#fffaec", 2)):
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


def main(out):
    pack = Pack("주소가 없습니다 · No Address", 240, 176)
    things, bits = bundle(pack)
    foot = CAST.foot()
    for move in ("idle", "walk", "give"):
        for way in ("down", "right", "up"):
            pack.art(f"me_{move}_{way}", CAST.frames(move, way), at=(foot[0], foot[1] + 1))
    from moves import trot
    for who in WHO:
        body = lying(who) if who == "bear" else [waist(beast(who), 6)] * 2 if who == "capybara" else [f for f in trot(who)]
        pack.art("folk_" + who, body, at=(len(body[0][0]) // 2, len(body[0]) - (6 if who == "capybara" else 0)))
        if who in ("bear", "capybara"):
            pack.art("up_" + who, trot(who)[:1], at=(12, len(trot(who)[0])))
        pack.art("face_" + who, [face(beast(who))])
    box = [still(BOX, PALETTE), still(BOX, PALETTE), still(BOX, PALETTE)]
    for k in (1, 2):
        flag = still(FLAG, PALETTE)
        tall = blank(len(box[k][0]) + 4, len(box[k]) + 6)
        stamp(tall, box[k], 0, 6)
        stamp(tall, flag, 12, 1 if k == 1 else 2)
        box[k] = tall
    pack.art("box", [[[None] * len(box[1][0])] * 6 + [row + [None] * 4 for row in box[0]], box[1], box[2]], at=(7, len(box[1])))
    pack.art("face_box", [[row[:18] + [None] * (18 - len(row)) for row in still("\n".join(BOX.strip("\n").split("\n")[:10]), PALETTE)]], at=(-1, -3))
    pack.art("envelope", [still(LETTER.replace("v", "V"), {"W": "#ffffff", "V": "#b8b0b8", "R": "#d8503c"})], at=(-3, -4))
    pack.art("more", [still("RRRRR\n.RRR.\n..R..", {"R": "#c93a44"}, edge=False)])
    pack.art("shadow", [[["#6c8864" if ((x - 7.5) / 8) ** 2 + ((y - 2) / 2.6) ** 2 < 1 else None for x in range(16)] for y in range(5)]], at=(8, 3))
    for name, tone in (("paper", ui.PAPER), ("night", ui.NIGHT), ("wood", ui.WOOD)):
        pack.art(name, [ui.panel(24, 24, tone)])
    pack.art("talk", [[*([[None] * 11] * k), *still(".WWWWWWW.\nWWWWWWWWW\nWWeWeWeWW\nWWWWWWWWW\n.WWWWWWW.\n...WW....\n...W.....", {"W": "#ffffff", "e": OUTLINE})] for k in (0, 1)], at=(5, 9))
    pack.art("zzz", [still(art, {"W": "#ffffff"}) for art in ("WWW\n..W\n.W.\nWWW", "...WWW\n.....W\n....W.\n...WWW\n......\nWW....\n.W....\nWW....", "....WWWW\n......W.\n.....W..\n....WWWW\n........\nWWW.....\n.W......\nWWW.....")], at=(0, 9))
    water = {"b": "#9cc0cc", "w": "#d4e6ea", "d": "#5c8298"}
    ring = ("......bbbbbbbbbbbbbbbbbb......\n..bbbb..................bbbb..\nbb..........................bb\nbb..........................bb\n..bbbb..................bbbb..\n......bbbbbbbbbbbbbbbbbb......",
            "....bbbbbbbbbbbbbbbbbbbbbb....\nbbbb......................bbbb\nb............................b\nb............................b\nbbbb......................bbbb\n....bbbbbbbbbbbbbbbbbbbbbb....")
    pack.art("ripple", [still(a, water, edge=False) for a in ring], at=(15, 4))
    pack.art("wave", [still(a, water, edge=False) for a in ("wwww..wwwwwwwww..wwwww\n..wwww.......www......", "..wwwwww..wwwwwwww..ww\nwww.....www......www..")], at=(11, 1))
    title = [heading(TITLE["ko"], ("#d8503c", "#3c5ca0")), heading(TITLE["en"], ("#d8503c", "#3c5ca0"), 3)]
    pack.art("title", title)
    for frame, big in zip(pack.sheets["title"]["frames"], pack.images[-2:]):
        frame[1] -= big.shape[1] // 2
    pack.art("logs", [still(LOGS, {**C, "W": "#a06c44", "V": "#744830"})], at=(10, 9))
    fire, spot = EFFECTS["fire"].frames(12)
    pack.art("flame", fire, at=spot)
    for name in ("step", "blip", "coin", "heart"):
        pack.sound(name, sound.SOUNDS[name]())
    pack.sound("page", sound.hiss(0.16, 900, 5000, fall=16))
    pack.sound("road", sound.tune("road"), peak=0.5, loop=True)
    pack.sound("night", sound.tune("night"), peak=0.5, loop=True)
    fire_at = (150, 163)
    folk = [dict(who=w, x=SPOT[w][0], y=SPOT[w][1], wet=w == "capybara", still=w in ("bear", "capybara"), flip=w in ("fox", "cat")) for w in WHO]
    ring_of = {"fox": (35, 10, True), "deer": (29, -10, True), "cat": (3, -21, True), "bear": (-29, -11, False), "mossback": (-20, 31, False), "capybara": (15, 30, True)}
    party = [dict(who=w, x=fire_at[0] + dx, y=fire_at[1] + dy, flip=f, still=True) for w, (dx, dy, f) in ring_of.items()]
    data = dict(w=village.W, h=village.H, bits=bits, things=things, folk=folk, party=party, fire=fire_at, box=dict(x=124, y=252), start=(110, 268))
    size = pack.save(out, "mail/rules.js", "mail/screen.js", words=WORDS, data=data)
    print(f"{out}  {size // 1024}KB")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "mail.html")
