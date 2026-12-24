"""그림체를 저장해 두고, 그 뒤로 그리는 캐릭터가 모두 같은 그림체인지 잰다.

그림체 하나는 폴더 하나다. style.json에 말과 숫자가, samples에 표본 그림이 들어 있다.
말은 사람이 정한 것(무엇을 지키고 무엇을 하지 않는가)이고, 숫자는 표본에서 잰 것(키, 머리의 비율, 눈, 테두리, 색, 묘사의 밀도)이다.
"""
import json
import shutil
from pathlib import Path

import numpy as np

from . import png, reference, style
from .color import to_linear, to_oklab
from .look import _parts
from .mold import _eyes

BUILT_IN = Path(__file__).resolve().parent.parent / "styles"
WORDS = {"title": "그림체의 이름", "say": "그림체를 한 문장으로. 비율, 선, 얼굴이 들어간다", "do": "언제나 지키는 것들", "never": "절대 하지 않는 것들"}


def find(name, near=None):
    """그림체 폴더. 이름만 적으면 그림 파일 곁의 styles, 지금 폴더의 styles, 스킬에 든 styles의 차례로 찾는다."""
    given = Path(name)
    places = [given, *([Path(near) / given, Path(near) / "styles" / given] if near else []), Path("styles") / given, BUILT_IN / given]
    for place in places:
        if (place / "style.json").exists():
            return place
    raise SystemExit(f"그림체 {name}이 없습니다. 있는 것: {', '.join(names(near)) or '없음'}. 새로 만들려면 표본 그림을 주세요: python -m dotwright style {name} --add 표본.png")


def names(near=None):
    roots = [*([Path(near) / "styles"] if near else []), Path("styles"), BUILT_IN]
    return sorted({p.parent.name for root in roots for p in root.glob("*/style.json")})


# 재기 --------------------------------------------------------------------
def chin(index, eyes, dark):
    """눈 둘레의 살이 끝나는 줄. 옷깃이 넓거나 모자의 챙이 커도 얼굴은 살색으로 알 수 있다."""
    around = [index[y + j, x + i] for p in eyes for y, x in p for j, i in ((0, 1), (0, -1), (1, 0)) if 0 <= y + j < index.shape[0] and 0 <= x + i < index.shape[1]]
    skin = max({c for c in around if c not in (dark, -1)}, key=around.count, default=None)
    if skin is None:
        return None
    parts, _ = reference.label(index == skin)
    own = {parts[y + j, x + i] for p in eyes for y, x in p for j, i in ((0, 1), (0, -1), (1, 0)) if 0 <= y + j < index.shape[0] and 0 <= x + i < index.shape[1]} - {0}
    return int(np.nonzero(np.isin(parts, list(own)))[0].max()) + 1


def head(solid):
    """머리가 차지하는 줄 수. 머리에서 좁아졌다가 다시 넓어지는 줄을 목으로 본다. 목이 안 보이면 None. 얼굴이 없는 그림에 쓴다."""
    ys, xs = np.nonzero(solid)
    top, high = ys.min(), np.ptp(ys) + 1
    wide, at = [], None
    for y in range(top, top + high):  # 정수리에서 아래로 이어지는 덩이의 폭만 잰다. 치켜든 칼이나 팔은 세지 않는다
        line = np.flatnonzero(solid[y])
        runs = np.split(line, np.flatnonzero(np.diff(line) > 1) + 1)
        middle = runs[0].mean() if at is None else at
        run = min(runs, key=lambda r: abs(np.clip(middle, r[0], r[-1]) - middle)) if len(line) else np.array([0])
        at = run.mean() if at is None or y < top + high * 0.12 else at * 0.7 + run.mean() * 0.3
        wide.append(len(run))
    wide, best = np.array(wide), (0, 0)
    for y in range(3, int(high * 0.78)):
        above = wide[:y].max()
        pinch = min(above, wide[y + 1:y + 1 + max(int(high * 0.2), 4)].max()) - wide[y]
        if pinch >= above * 0.2 and wide[y] <= wide[y + 1]:  # 처음 만나는 뚜렷한 목. 허리가 목보다 잘록해도 머리는 목에서 끝난다
            return y
        best = max(best, (pinch, -y))  # 뚜렷하지 않으면 가장 잘록한 줄이다. 같은 폭이면 위의 것을 고른다
    return None if best[0] < 1 else -best[1]


def _lined(light, on):
    """왼쪽과 오른쪽 가장자리가 모두 안쪽보다 짙은가. 한쪽만 짙으면 테두리가 아니라 그늘이다."""
    shares = []
    for flip in (1, -1):
        solid, tone = np.pad(on[:, ::flip], ((0, 0), (1, 3))), np.pad(light[:, ::flip], ((0, 0), (1, 3)))
        ys, xs = np.nonzero(solid[:, 1:-2] & ~solid[:, :-3])
        inner = np.maximum(*[np.where(solid[ys, xs + 1 + k], tone[ys, xs + 1 + k], 0) for k in (1, 2)])
        shares.append((inner - tone[ys, xs + 1] > 0.08).mean())
    return min(shares) > 0.5


def facts(image):
    """인물 하나의 숫자. image는 배경이 투명한 원래 크기의 (H, W, 4)."""
    on = image[..., 3] > 127
    ys, xs = np.nonzero(on)
    image, on = image[ys.min():ys.max() + 1, xs.min():xs.max() + 1], on[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    high = len(on)
    kind, line = style.border(np.pad(image, ((1, 1), (1, 1), (0, 0))), np.pad(on, 1))
    if kind == "재질의 짙은 색" and not _lined(to_oklab(to_linear(image[..., :3] / 255))[..., 0], on):
        kind, line = "없음", None
    used, index, _ = style._names(image)
    lab = to_oklab(to_linear(used / 255))
    inner = [(index[:, 1:], index[:, :-1]), (index[1:], index[:-1])]
    dark = -1 if line is None else int(np.argmin(np.abs(used.astype(int) - list(bytes.fromhex(line[1:]))).sum(1)))
    pairs = [(a != b)[(a >= 0) & (b >= 0) & (a != dark) & (b != dark)] for a, b in inner]
    eyes = []
    if line is not None:
        eyes = [p for p in _parts(_eyes(on & (index == dark), on), corners=True) if 1 < len(p) and p[:, 0].max() < high * 0.75]
    share = chin(index, eyes, dark) if eyes else head(on)
    apart = sorted((int(p[:, 1].min()), int(p[:, 1].max())) for p in eyes)
    return dict(high=high, wide=int(on.shape[1]), head=None if share is None else round(share / high, 3), body=None if share is None else high - share, colors=len(used),
                edge=kind, line=line,
                eyes=sorted({f"{int(np.ptp(p[:, 1])) + 1}x{int(np.ptp(p[:, 0])) + 1}" for p in eyes}),
                apart=apart[1][0] - apart[0][1] - 1 if len(apart) == 2 else None,
                gaze=round(high - 0.5 - float(np.mean([p[:, 0].mean() for p in eyes])), 1) if eyes else None,
                busy=round(float(np.concatenate(pairs).mean()), 3), palette=[style._hex(c) for c in used[np.argsort(lab[:, 0])]])


def cut(image, box=None):
    """그림 파일에서 인물 하나만 원래 크기로. 배경이 투명하면 그대로 쓰고, 화면이면 box로 잘라 테두리 안을 고른다."""
    clear = (image[..., 3] < 128).mean() > 0.05
    if box and clear:
        h, w = image.shape[:2]
        image = image[int(box[1] * h):int(box[3] * h), int(box[0] * w):int(box[2] * w)]
    if clear:
        flat = image.copy()
        flat[flat[..., 3] < 128] = (255, 0, 255, 255)
        _, scale, _ = style.native(flat)
        image = style.native(image, scale)[0] if scale > 1 else image
        who = image[..., 3] > 127
    else:
        image, _, who, _ = style.study(image, box or (0, 0, 1, 1))
        image = image.copy()
    parts, n = reference.label(who)
    if n > 1:  # 곁에 떠 있는 것은 두고 인물과 큰 조각만 남긴다
        size = np.bincount(parts.ravel())[1:]
        who = np.isin(parts, 1 + np.flatnonzero(size >= max(size.max() * 0.03, 4)))
    ys, xs = np.nonzero(who)
    image = np.where(who[..., None], image, 0).astype(np.uint8)
    image[..., 3] = who * 255
    return image[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# 저장하기 ----------------------------------------------------------------
def load(folder):
    return json.loads((folder / "style.json").read_text(encoding="utf-8"))


def samples(folder, kind=None):
    """[(이름, 갈래, 그림)]"""
    return [(name, one, png.read(folder / "samples" / f"{name}.png")) for one, own in load(folder)["kinds"].items() if kind in (None, one) for name in own["samples"]]


def span(found, key):
    values = [f[key] for f in found if f[key] is not None]
    return [min(values), max(values)] if len(values) * 2 >= len(found) and values else None  # 절반도 못 잰 것은 이 갈래에 없는 성질이다


def add(folder, pictures, kind="사람"):
    """표본을 더하고 숫자를 다시 잰다. pictures는 {이름: 그림}이다. 폴더가 없으면 만든다. 말은 건드리지 않는다."""
    (folder / "samples").mkdir(parents=True, exist_ok=True)
    data = load(folder) if (folder / "style.json").exists() else {"title": "", "say": "", "do": [], "never": [], "locked": None, "kinds": {}}
    own = data["kinds"].setdefault(kind, {"samples": []})
    for name, image in pictures.items():
        png.write(folder / "samples" / f"{name}.png", image)
        own["samples"] = [*[n for n in own["samples"] if n != name], name]
    found = [facts(png.read(folder / "samples" / f"{name}.png")) for name in own["samples"]]
    edges = [f["edge"] for f in found]
    own.update(high=span(found, "high"), wide=span(found, "wide"), head=span(found, "head"), body=span(found, "body"), gaze=span(found, "gaze"), apart=span(found, "apart"), colors=span(found, "colors"),
               busy=span(found, "busy"), eyes=sorted({e for f in found for e in f["eyes"]}), edge=max(set(edges), key=edges.count),
               line=next((f["line"] for f in found if f["edge"] == max(set(edges), key=edges.count)), None))
    shared = [c for c in dict.fromkeys(c for f in found for c in f["palette"]) if sum(c in f["palette"] for f in found) * 2 > len(found) and c != own["line"]]
    own["shared"] = shared  # 살과 볼처럼 누구에게나 있는 색
    worn = [set(facts(png.read(folder / "samples" / f"{name}.png"))["palette"]) for one in data["kinds"].values() for name in one["samples"]]
    every = sorted(set().union(*worn), key=lambda c: (sum(bytes.fromhex(c[1:])), c))
    few = len(worn) > 1 and len(every) <= 8 and all(sum(c in w for w in worn) * 2 > len(worn) for c in every)  # 표본마다 같은 몇 색을 나눠 쓴다. 색 수가 적기만 한 것은 고정이 아니다
    data["locked"] = every if few else data["locked"] if data["locked"] and set(every) <= set(data["locked"]) else None
    (folder / "style.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return data


def blanks(data):
    """아직 비어 있는 말. 숫자는 그림이 말해 주지만 뜻은 사람이 적는다."""
    return [f"{key}: {what}" for key, what in WORDS.items() if not data[key]]


# 견주기 ------------------------------------------------------------------
def check(image, data, kind="사람"):
    """새 그림이 그림체에서 벗어난 곳을 문장으로. 표본이 벌어진 만큼은 봐주고, 거기에 조금 더 봐준다."""
    if kind not in data["kinds"]:
        return [f"이 그림체에는 '{kind}' 표본이 없습니다. 있는 갈래: {', '.join(data['kinds'])}. 새 갈래면 먼저 한 장을 확인받고 표본에 더하세요."]
    own, new, found = data["kinds"][kind], facts(image), []
    low, high = own["high"]
    room = max(3, round(high * 0.1))  # 높은 모자가 특징인 사람도 있다
    if not low - room <= new["high"] <= high + room:
        found.append(f"키가 {new['high']}도트입니다. 표본은 {low}~{high}도트입니다.")
    if own["body"]:  # 발끝에서부터 잰다. 모자가 높아도 몸은 그대로다
        a, b = own["body"]
        if new["body"] is None:
            found.append(f"머리와 몸의 경계를 찾지 못해 비율을 재지 못했습니다. 표본은 턱에서 발끝까지 {a}~{b}도트입니다. 눈으로 보세요.")
        elif not a - max(1, a * 0.1) <= new["body"] <= b + max(1, b * 0.1):
            found.append(f"턱에서 발끝까지 {new['body']}도트로 재졌습니다. 표본은 {a}~{b}도트입니다. 모자의 띠나 쪽머리를 목으로 잘못 보았을 수 있으니 눈으로 먼저 확인하고, 정말 다르면 몸과 머리의 비율을 고치세요.")
    if new["edge"] != own["edge"]:
        found.append(f"테두리가 '{new['edge']}'입니다. 이 그림체는 '{own['edge']}'입니다.")
    elif own["edge"] == "한 색" and new["line"] != own["line"]:
        found.append(f"테두리 색이 {new['line']}입니다. 이 그림체는 {own['line']}입니다.")
    if data["locked"]:
        far = [c for c in new["palette"] if c not in data["locked"]]
        if far:
            found.append(f"정해진 색 {len(data['locked'])}개에 없는 색이 있습니다: {', '.join(far[:6])}. 쓸 수 있는 색은 {', '.join(data['locked'])}입니다.")
    elif new["colors"] > own["colors"][1] + 2:
        found.append(f"색이 {new['colors']}개입니다. 표본은 많아야 {own['colors'][1]}개입니다.")
    if own["eyes"] and not new["eyes"]:
        found.append(f"눈을 찾지 못했습니다. 표본의 눈은 {', '.join(own['eyes'])}도트이고 색은 {own['line']}입니다. 뒷모습이면 괜찮습니다.")
    elif new["eyes"] and not own["eyes"]:
        found.append("눈이 있습니다. 이 그림체는 얼굴을 비웁니다.")
    elif own["eyes"] and set(new["eyes"]).isdisjoint(own["eyes"]):
        found.append(f"눈이 {', '.join(new['eyes'])}도트입니다. 표본은 {', '.join(own['eyes'])}도트입니다.")
    if own.get("apart") and new["apart"] and not own["apart"][0] - 1 <= new["apart"] <= own["apart"][1] + 1:
        found.append(f"두 눈 사이가 {new['apart']}도트입니다. 표본은 {own['apart'][0]}~{own['apart'][1]}도트입니다.")
    if own["gaze"] and new["gaze"] and not own["gaze"][0] * 0.92 - 1 <= new["gaze"] <= own["gaze"][1] * 1.08 + 1:
        found.append(f"눈이 발끝에서 {new['gaze']:g}도트 위에 있습니다. 표본은 {own['gaze'][0]:g}~{own['gaze'][1]:g}도트입니다.")
    a, b = own["busy"]
    if not a * 0.6 - 0.02 <= new["busy"] <= b * 1.3 + 0.03:
        found.append(f"묘사가 표본보다 {'빽빽' if new['busy'] > b else '성글'}합니다(색이 바뀌는 곳 {new['busy']:.0%}, 표본 {a:.0%}~{b:.0%}). {'무늬와 명암을 덜어 내세요' if new['busy'] > b else '재질을 가르는 색이 모자란지 보세요'}.")
    return found


def row(pictures, scale=6, gap=4, back="#8cc0a8", mark=0):
    """표본들과 새 그림을 발을 맞춰 한 줄로. 마지막 mark장은 바닥에 줄을 그어 새것임을 알린다."""
    high, wide = max(len(p) for p in pictures) + 2 * gap + 2, sum(p.shape[1] + gap for p in pictures) + gap
    out = np.empty((high, wide, 3), np.uint8)
    out[:] = tuple(bytes.fromhex(back[1:]))
    x = gap
    for n, p in enumerate(pictures):
        h, w = p.shape[:2]
        spot, on = out[high - gap - 2 - h:high - gap - 2, x:x + w], p[..., 3] > 127
        spot[on] = p[on][:, :3]
        if n >= len(pictures) - mark:
            out[high - gap, x:x + w] = (255, 255, 255)
        x += w + gap
    return np.repeat(np.repeat(out, scale, 0), scale, 1)


def order(data, folder, subject="", kind="사람"):
    """새 캐릭터를 맡길 때 그대로 건네는 지시서. 그리는 사람이 달라도 같은 그림체가 나오게, 말과 숫자를 함께 적는다."""
    own, part = data["kinds"][kind], lambda v: f"{v[0]:.0%}~{v[1]:.0%}"
    pair = lambda v: f"{v[0]}~{v[1]}" if v[0] != v[1] else f"{v[0]}"
    lines = [f"# {data['title'] or folder.name} 그림체로 그리기" + (f": {subject}" if subject else ""), "", data["say"] or "(그림체를 한 문장으로 적지 않았습니다)", "",
             "## 숫자", f"- 키 {pair(own['high'])}도트, 폭 {pair(own['wide'])}도트(테두리, 모자, 든 물건 포함). 모자가 특징이면 세 도트까지 넘겨도 됩니다"]
    lines += [f"- 턱에서 발끝까지 {pair(own['body'])}도트. 머리는 키의 {part(own['head'])}"] if own["body"] else []
    lines += [f"- 눈 {', '.join(own['eyes'])}도트, 색 {own['line']}. 눈의 한가운데는 발끝에서 {pair(own['gaze'])}도트 위" + (f", 두 눈 사이는 {pair(own['apart'])}도트" if own.get("apart") else "")] if own["eyes"] else ["- 눈, 코, 입은 그리지 않습니다"]
    lines += [f"- 테두리: {own['edge']}" + (f" {own['line']}" if own["edge"] == "한 색" else ""),
              f"- 색: {', '.join(data['locked'])}만 씁니다" if data["locked"] else f"- 색 {pair(own['colors'])}개" + (f". 누구에게나 있는 색은 {', '.join(own['shared'])}" if own.get("shared") else ""),
              f"- 묘사: 이웃한 도트의 색이 바뀌는 곳이 {part(own['busy'])}(테두리는 빼고 셉니다)"]
    for title, key in (("지킵니다", "do"), ("하지 않습니다", "never")):
        lines += ["", f"## {title}", *[f"- {one}" for one in data[key]]] if data[key] else []
    lines += ["", "## 표본", *[f"- {folder / 'samples' / name}.png" for name in own["samples"]], "",
              "## 하는 차례", "1. 표본을 모두 확대해서 봅니다. 도트를 베끼지 말고 비율과 선을 봅니다.",
              f"2. 그림 파일 맨 위에 `STYLE = \"{folder.name}\"`" + (f", `KIND = \"{kind}\"`" if kind != "사람" else "") + "를 적고, `BRIEF`에 이 인물을 알아보게 하는 것 셋을 고릅니다. 여럿을 한 파일에 그리면 `BRIEF`는 하나이고 `keep`에 한 사람씩 적습니다. 그림체가 정한 것은 다시 정하지 않습니다.",
              "3. `python -m dotwright sheet 파일.py`를 돌립니다. \"걸림: 그림체\"가 없을 때까지 고칩니다.",
              "4. 표본과 나란히 선 `이름.style.png`를 확대해서 봅니다. 숫자는 그림체만 재고 흠은 못 봅니다. 손이 물건에 닿았는지, 팔이 표본보다 길지 않은지, 눈이 머리카락에 붙지 않았는지는 눈으로 봅니다. 새것만 튀면 걸림이 없어도 다시 그립니다."]
    return "\n".join(lines)
