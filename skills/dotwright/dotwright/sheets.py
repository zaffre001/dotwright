"""캐릭터 시트. 부품은 손으로 찍고, 방향과 동작은 부품을 정수 도트로 옮겨 만든다.

    CAST = Cast(colors=COLORS, size=(32, 36), views={"front": dict(head=Part(HEAD, 8, 2), ...), "side": ..., "back": ...})

부품을 겹치면 위에 온 것이 아래에 그늘을 떨어뜨린다. 팔 밑, 턱 밑, 모자챙 밑이 저절로 한 단계 짙어진다.
오른쪽을 보는 옆모습 하나로 왼쪽까지 만든다. 회전하거나 줄이지 않는다.
"""
from dataclasses import dataclass, field, replace

import numpy as np

from .color import hexa, rgb, to_linear, to_oklab
from .look import look as look_at
from .mold import _dark, _way
from .stamp import OUTLINE, blank, outline, pixels, rows

ORDER = ("tail", "back", "far_arm", "far_leg", "near_leg", "body", "neck", "head", "face", "hat", "front", "held", "near_arm", "over")
HEAD = ("neck", "head", "face", "hat", "over")  # 머리와 함께 움직이는 부품
# 바로 밑에 그늘을 떨어뜨리는 부품과 그 두께(도트). 눈과 다리는 그늘을 만들지 않는다
SHADOW = {"head": 1, "near_arm": 1, "far_arm": 1, "body": 1, "front": 1, "held": 1, "hat": 1, "over": 1}
SEAM = ("near_arm", "far_arm", "held", "front", "head")  # 같은 색과 맞닿으면 옆에도 그늘을 두는 부품
FOUR = ("down", "right", "up", "left")
EIGHT = ("down", "downright", "right", "upright", "up", "upleft", "left", "downleft")
FROM = {"down": ("front", False), "right": ("side", False), "left": ("side", True), "up": ("back", False),
        "downright": ("front34", False), "downleft": ("front34", True), "upright": ("back34", False), "upleft": ("back34", True)}


@dataclass(frozen=True)
class Part:
    """부품 하나. art는 글자 그림, (x, y)는 캔버스에서 왼쪽 위의 자리다. poses는 {이름: 다른 글자 그림}. 다른 그림은 같은 왼쪽 위에 놓인다.
    든 팔처럼 길이가 달라지면 (글자 그림, dx, dy)로 적어 어깨가 맞는 자리를 함께 준다."""
    art: str
    x: int
    y: int
    poses: dict = field(default_factory=dict)


def _step(view, swing, lift, up, reach):
    """걸음 한 장의 부품 자리. swing 1이면 far 다리가 앞, -1이면 near 다리가 앞. lift는 든 다리."""
    legs = {name: (0, 0) for name in ("far_leg", "near_leg")}
    arms = {name: (0, 0) for name in ("far_arm", "near_arm")}
    if view.startswith("side") or view.endswith("34"):
        wide = reach + (swing < 0)  # 서 있을 때 먼 다리가 조금 앞에 있으므로, 반대로 디딜 때는 한 도트씩 더 벌려야 걸음의 폭이 같다
        legs = {"far_leg": (swing * wide, 0), "near_leg": (-swing * wide, 0)}
        arms = {"far_arm": (-swing * max(reach - 1, 1), up), "near_arm": (swing * max(reach - 1, 1), up)}
        if lift:
            legs[lift] = (1, -2)
    else:  # 앞뒤에서 보면 다리는 앞으로 나가는 대신 들린다. 든 다리의 반대쪽 팔이 따라 오른다
        if lift:
            legs[lift] = (0, -2)
            arms["near_arm" if lift == "far_leg" else "far_arm"] = (0, -1 + up)
            arms["far_arm" if lift == "far_leg" else "near_arm"] = (0, up)
        else:
            arms = {name: (0, up) for name in arms}
    return {**legs, **arms}


def walk(view, reach=3):
    """네 장. 딛고, 지나가고, 반대로 딛고, 지나간다. 딛을 때 몸이 한 도트 낮고 지나갈 때 높다. 앞뒤에서는 지나갈 때 다리가 들린다."""
    front = not (view.startswith("side") or view.endswith("34"))
    out = []
    for swing, lift, low in ((1, None, 1), (0, "near_leg", 0), (-1, None, 1), (0, "far_leg", 0)):
        move = _step(view, swing, lift, low, reach)
        out.append({**{name: (0, low) for name in ORDER if "leg" not in name}, **move})
    return out


def run(view, reach=4):
    """네 장. 몸을 앞으로 기울이고 두 발이 다 뜬 때가 있다. 옆에서는 다리가 벌어지고, 앞뒤에서는 번갈아 크게 든다."""
    front = not (view.startswith("side") or view.endswith("34"))
    lean = 0 if front else 1
    top = lambda up: {name: (lean * (2 if name in HEAD else 1), up) for name in ORDER if "leg" not in name}
    out = []
    for swing in (1, -1):
        lead, rear = ("far_leg", "near_leg") if swing > 0 else ("near_leg", "far_leg")
        arm, other = ("near_arm", "far_arm") if swing > 0 else ("far_arm", "near_arm")
        if front:
            out.append({**top(-1), lead: (0, -3), rear: (0, -1), arm: (0, -3), other: (0, -1)})
            out.append({**top(1), lead: (0, 0), rear: (0, -1)})
        else:
            wide = reach + (swing < 0)
            out.append({**top(-2), lead: (wide, -2), rear: (-wide, -3), arm: (lean + 3, -3), other: (lean - 3, -2)})
            out.append({**top(1), lead: (1, 0), rear: (-2, -2)})
    return out


def idle(view):
    """네 장. 숨을 쉬느라 윗몸만 한 도트 내려갔다 온다. 머리가 한 박자 늦다."""
    top = [name for name in ORDER if "leg" not in name]
    return [{}, {name: (0, 1) for name in top if name not in HEAD}, {name: (0, 1) for name in top}, {name: (0, 1) for name in HEAD}]


# 이름: (초당 장수, 방향의 이름을 받아 장마다의 {부품: (dx, dy)나 (dx, dy, 그림 이름)}을 주는 함수)
MOVES = {"idle": (4, idle), "walk": (8, walk)}  # run(10장/초)은 뛰는 인물에만 moves로 더한다


def below(canvas, owner, colors, thick=1, least=3, closed=False):
    """부품이 겹친 곳의 그늘. owner[줄][칸]은 (순서, 부품 이름)이다. 위에 온 부품의 바로 밑에 드러난 아래 부품의 도트를 한 단계 짙게 한다.
    짙은 색은 이 그림이 이미 쓰는 색에서 먼저 고른다. 세 도트가 안 되는 그늘은 버린다.
    closed면 새 색을 만들지 않고 이미 있는 색에서만 고른다."""
    h, w = len(canvas), len(canvas[0])
    used = {c for row in canvas for c in row if c} | set(colors)
    lab = {c: to_oklab(rgb(c)) for c in used}
    tone, marks = {}, {}
    for y in range(1, h):
        for x in range(w):
            me = owner[y][x]
            if not me or canvas[y][x] == OUTLINE or me[1] == "face":
                continue
            for k in range(1, 3):
                up = owner[y - k][x] if y >= k else None
                if not up or up[1] == "face":
                    break
                if up[0] > me[0] and k <= SHADOW.get(up[1], 0) * thick and up[1] != me[1]:
                    marks[(x, y)] = canvas[y][x]
                    break
                if up[0] != me[0]:
                    break
            else:  # 같은 색의 팔이 몸에 묻히지 않게, 맞닿은 옆에도 그늘을 둔다
                for i in (-1, 1):
                    side = owner[y][x + i] if 0 <= x + i < w else None
                    if side and side[0] > me[0] and side[1] in SEAM and np.linalg.norm(lab[canvas[y][x + i]] - lab[canvas[y][x]]) < 0.02:
                        marks[(x, y)] = canvas[y][x]
    left = set(marks)
    while left:
        run = [left.pop()]
        for x, y in run:
            near = {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1), (x + 1, y + 1), (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1)} & left
            left -= near
            run += near
        if len(run) < least:
            continue
        for x, y in run:
            c = marks[(x, y)]
            if c not in tone:
                want = _shade(lab[c])
                near = min((o for o in used if o != OUTLINE and lab[o][0] < lab[c][0] - 0.03), key=lambda o: np.linalg.norm(lab[o] - want), default=None)
                tone[c] = near if near and np.linalg.norm(lab[near] - want) < (0.16 if closed else 0.06) else c if closed else hexa(want)
            canvas[y][x] = tone[c]
    return canvas


def _shade(lab):
    """그늘의 색. 밝기를 한 단계 내리고 색마다 어두워지는 길로 색상을 돌린다."""
    return np.array(_dark(*lab, lab[0] * 0.86, _way("#8088d0")))


def compose(size, parts, colors, holes=True, bare="", shade=True, line=OUTLINE, closed=False):
    """부품을 뒤에서 앞으로 겹쳐 한 장으로. parts는 [(이름, 글자 그림, x, y)]이고 뒤에 적은 것이 앞에 온다. 겹친 곳에 그늘을 넣고 마지막에 테두리를 두른다.
    멈춘 그림 하나를 그릴 때도 쓴다. 꽃다발을 안은 팔, 목도리에 묻힌 턱이 떨어져 보인다."""
    w, h = size
    canvas, owner, late = blank(w, h), [[None] * w for _ in range(h)], []
    for k, (name, art, x, y) in enumerate(parts):
        for j, row in enumerate(rows(art)):
            for i, c in enumerate(row):
                if c == ".":
                    continue
                if not (0 <= y + j < h and 0 <= x + i < w):
                    raise ValueError(f"'{name}'이 캔버스({w}x{h})를 벗어났습니다: ({x + i}, {y + j}). size를 키우거나 자리를 옮기세요.")
                if c in bare:
                    late.append((x + i, y + j, colors[c]))
                    continue
                canvas[y + j][x + i], owner[y + j][x + i] = colors[c], (k, name)
    if shade:
        below(canvas, owner, colors.values(), closed=closed)
    if line:
        outline(canvas, line, holes=holes)
    for x, y, c in late:
        canvas[y][x] = c
    return canvas


def head_share(parts):
    """머리와 모자가 키에서 차지하는 비율. parts는 compose와 같다. 작은 화풍에서는 절반을 넘는다."""
    spans = {name: (y, y + len(rows(art))) for name, art, x, y in parts}
    high, low = min(a for a, b in spans.values()), max(b for a, b in spans.values())
    top = [spans[name] for name in ("head", "hat", "over") if name in spans and "head" in spans and spans[name][0] <= spans["head"][0]]
    return (max(b for a, b in top) - min(a for a, b in top)) / (low - high) if top else 0.0


def bare_head(parts):
    """모자(hat, over)를 벗겼을 때 머리(head와 dome)의 정수리가 둥근지. 납작하면 모자가 뜨는 순간 머리가 모자 모양으로 드러난다. parts는 compose와 같다."""
    if not {"hat", "over"} & {name for name, *_ in parts}:
        return []
    wide = {}
    for name, art, x, y in parts:
        if name in ("head", "dome"):
            for j, row in enumerate(rows(art)):
                wide.setdefault(y + j, set()).update(x + i for i, c in enumerate(row) if c != ".")
    across = [len(wide[y]) for y in sorted(wide) if wide[y]]
    if not across:
        return []
    most = max(across)
    rise = next(k for k, w in enumerate(across) if w >= 0.9 * most)  # 동그라미라면 폭의 4분의 1쯤 내려와야 이만큼 넓어진다
    if rise >= 0.16 * most and across[0] <= 0.6 * most:
        return []
    return [f"모자 밑의 머리가 납작합니다. 정수리에서 {rise}줄 만에 폭 {most}도트가 됩니다. 모자를 벗겨도 둥글게 머리를 끝까지 찍고, 모자는 그 위에 얹으세요."]


def seated(parts):
    """걸터앉은 옆모습(오른쪽을 본다)이 늘어지지 않았는지. 머리의 비율, 등의 줄, 가슴, 다리의 길이를 잰다. body, leg, head는 꼭 있어야 한다."""
    found, spot = [], {name: (rows(art), x, y) for name, art, x, y in parts}
    missing = {"head", "body", "leg"} - set(spot)
    if missing:
        return [f"부품 이름이 빠졌습니다: {', '.join(sorted(missing))}"]
    share = head_share(parts)
    if share < 0.5:
        found.append(f"머리가 키의 {share:.0%}입니다. 절반을 넘게 하세요. 머리를 키우지 말고 몸통, 허벅지, 정강이를 줄입니다.")
    chin = spot["head"][2] + len(spot["head"][0])
    ends = lambda name: {y0 + j: (x0 + min(cols), x0 + max(cols)) for art, x0, y0 in (spot[name],) for j, row in enumerate(art) for cols in ([i for i, c in enumerate(row) if c != "."],) if cols}
    body, leg = ends("body"), ends("leg")
    back = [(y, a) for y, (a, b) in sorted(body.items()) if y >= max(chin - 2, min(body) + 2)][:-1]
    if len(back) > 3:
        (y0, a0), (y1, a1) = back[0], back[-1]
        off = max(abs(a - (a0 + (a1 - a0) * (y - y0) / (y1 - y0))) for y, a in back)
        if off > 1:
            found.append(f"등이 {off:.0f}도트 튀어나오거나 들어갔습니다. 어깨에서 골반까지 한 줄로 펴세요. 불룩한 등은 혹이나 흘러내린 자루로 보입니다.")
    hip = min(a for a, b in leg.values())
    if back and hip - back[-1][1] > 1:
        found.append(f"등이 엉덩이보다 {hip - back[-1][1]}도트 뒤로 나왔습니다. 몸이 자리에서 흘러내려 보입니다.")
    thick = [b - a for y, (a, b) in sorted(body.items())][2:]  # 숙이면 앞섶도 앞으로 가므로 자리가 아니라 두께를 견준다
    if len(thick) > 5 and max(thick[:len(thick) // 2]) > max(thick[-3:]):
        found.append("앞섶이 가슴에서 가장 나왔습니다. 배와 같은 줄이거나 배가 더 나오게 하세요.")
    found += bare_head(parts)
    hang = max(leg) + 1 - (max(body) + 1)
    if hang > (max(body) + 1 - min(body)):
        found.append(f"몸통 밑의 다리가 {hang}도트로 몸통({max(body) + 1 - min(body)}도트)보다 깁니다. 무릎에서 바로 신이 매달리게 줄이세요.")
    return found


@dataclass(frozen=True)
class Cast:
    """한 인물. views는 {"front": {부품 이름: Part}, "side": ..., "back": ...}이고 옆모습은 오른쪽을 본다. front34와 back34를 더하면 여덟 방향이 된다.
    부품 이름은 ORDER에 있는 것만 쓴다. 앞뒤 모습에서 far는 화면 왼쪽, near는 화면 오른쪽이다.
    moves: {이름: (초당 장수, 함수)}. MOVES에 더하거나 바꾼다. order: {방향: 부품 순서}로 겹치는 차례를 바꾼다.
    face 부품에 poses={"blink": 감은 눈}이 있으면 기본 서기(idle)에 눈 깜빡임이 들어간다. closed면 겹친 곳의 그늘도 colors 안에서만 고른다."""
    colors: dict
    size: tuple
    views: dict
    moves: dict = field(default_factory=lambda: dict(MOVES))
    order: dict = field(default_factory=dict)
    holes: object = True
    bare: str = ""
    small: str = "e"  # 작아도 되는 색의 글자(눈, 볼, 머리카락 한 올)
    line: str = OUTLINE
    closed: bool = False

    def __post_init__(self):
        if not {"front", "side", "back"} <= set(self.views):
            raise ValueError(f"front, side, back 세 모습이 있어야 합니다. 빠진 것: {sorted({'front', 'side', 'back'} - set(self.views))}")
        for view, parts in self.views.items():
            wrong = set(parts) - set(ORDER)
            if wrong:
                raise ValueError(f"{view}에 모르는 부품이 있습니다: {sorted(wrong)}. 쓸 수 있는 이름: {', '.join(ORDER)}")

    @property
    def ways(self):
        return EIGHT if {"front34", "back34"} <= set(self.views) else FOUR

    def pose(self, view, move=None):
        """한 장. move는 {부품: (dx, dy)나 (dx, dy, 그림 이름)}이다."""
        move, parts = move or {}, []
        for name in self.order.get(view, ORDER):
            part = self.views[view].get(name)
            if not part:
                continue
            dx, dy, *other = move.get(name, (0, 0))
            art = part.poses.get(other[0], part.art) if other else part.art
            if not isinstance(art, str):
                art, dx, dy = art[0], dx + art[1], dy + art[2]
            parts.append((name, art, part.x + dx, part.y + dy))
        return compose(self.size, parts, self.colors, self.holes, self.bare, line=self.line, closed=self.closed)

    def steps(self, move, view):
        """동작 하나의 장마다의 부품 자리. 눈을 감은 그림이 있으면 두 번 숨 쉬는 동안 한 번 깜빡인다."""
        steps = self.moves[move][1](view)
        blink = [v for v, parts in self.views.items() if "face" in parts and "blink" in parts["face"].poses]
        if self.moves[move][1] is not idle or not blink:
            return steps
        steps = [dict(s) for s in steps * 2]
        if view in blink:
            steps[5]["face"] = (*steps[5].get("face", (0, 0))[:2], "blink")
        return steps

    def tall(self):
        """발끝에서 머리 꼭대기까지의 도트 수."""
        return int(np.ptp(np.nonzero(pixels(self.pose("front"))[..., 3].any(1))[0])) + 1

    def used(self):
        """온 시트에 쓴 색의 수. 겹친 곳의 그늘까지 센다."""
        return len({c for name in self.moves for way in self.ways if "left" not in way for canvas in self.frames(name, way) for row in canvas for c in row if c})

    def frames(self, move, way):
        """동작 하나를 한 방향에서 본 장들. 왼쪽은 옆모습을 뒤집는다."""
        view, flip = FROM[way]
        steps = self.steps(move, view)
        out = [self.pose(view, step) for step in steps]
        return [[row[::-1] for row in canvas] for canvas in out] if flip else out

    def foot(self):
        """캔버스에서 발밑 한가운데 (x, y). 모든 장이 같은 자리다."""
        solid = pixels(self.pose("front"))[..., 3] > 0
        low = np.nonzero(solid.any(1))[0].max()
        cols = np.nonzero(solid[low - 1])[0]
        return int(round((cols.min() + cols.max()) / 2)), int(low)

    def check(self):
        """방향과 동작이 한 인물로 읽히는지 자로 볼 수 있는 것만."""
        found, still = [], {view: pixels(self.pose(view)) for view in self.views}
        tall = {view: np.ptp(np.nonzero(a[..., 3].any(1))[0]) + 1 for view, a in still.items()}
        if max(tall.values()) - min(tall.values()) > 1:
            found.append(f"방향마다 키가 다릅니다: {', '.join(f'{v} {t}' for v, t in tall.items())}. 머리 꼭대기와 발밑의 줄을 맞추세요.")
        low = {view: np.nonzero(a[..., 3].any(1))[0].max() for view, a in still.items()}
        share = head_share([(name, part.art, part.x, part.y) for name, part in self.views["front"].items() if name in ("head", "hat", "over", "body", "far_leg", "near_leg")])
        if 0 < share < 0.45:
            found.append(f"머리가 키의 {share:.0%}입니다. 작은 화풍에서는 절반을 넘게 합니다. 몸통과 다리를 줄이세요.")
        if len(set(low.values())) > 1:
            found.append(f"방향마다 발밑의 줄이 다릅니다: {low}. 돌아설 때 튑니다.")
        head = {view: max(max(map(len, rows(p[name].art))) for name in ("head", "hat", "over") if name in p) for view, p in self.views.items() if "head" in p}
        if head and max(head.values()) - min(head.values()) > (4 if any("hat" in p or "over" in p for p in self.views.values()) else 3):
            found.append(f"머리의 폭이 방향마다 다릅니다: {', '.join(f'{v} {w}' for v, w in head.items())}")
        for view, p in self.views.items():  # 모자가 머리와 따로 움직이면 정수리가 드러난다
            loose = [move for move in self.moves for step in self.steps(move, view) for name in ("hat", "over")
                     if name in p and (step.get(name, (0, 0))[1] < step.get("head", (0, 0))[1] or abs(step.get(name, (0, 0))[0] - step.get("head", (0, 0))[0]) > 1)]
            if loose:
                found += [f"{view} {loose[0]}: {line}" for line in bare_head([(name, part.art, part.x, part.y) for name, part in p.items()])]
        legs = self.views["side"]
        if {"far_leg", "near_leg"} <= set(legs) and abs(legs["far_leg"].x - legs["near_leg"].x) > 1:
            found.append(f"옆모습의 두 다리가 서 있을 때 {abs(legs['far_leg'].x - legs['near_leg'].x)}도트 벌어져 있습니다. 걸음의 폭이 짝짝이가 됩니다. 한 도트만 벌리고 나머지는 걷기에 맡기세요.")
        front, back = still["front"], still["back"]
        ink = lambda a: (a[..., :3] == np.array(list(bytes.fromhex(OUTLINE[1:])))).all(-1) & (a[..., 3] > 0)
        if "face" in self.views["back"]:
            found.append("뒷모습에 얼굴이 있습니다.")
        if (front[..., 3] > 0).sum() and np.array_equal(front, back):
            found.append("앞모습과 뒷모습이 같습니다.")
        for name in self.moves:
            for way in ("down", "right", "up"):
                shots = [pixels(c) for c in self.frames(name, way)]
                if len(shots) > 1 and all(np.array_equal(shots[0], s) for s in shots[1:]):
                    found.append(f"{name} {way}: 모든 장이 같습니다.")
                feet = [np.nonzero(s[..., 3].any(1))[0].max() for s in shots]
                if name in ("idle", "walk") and len(set(feet)) > 1:
                    found.append(f"{name} {way}: 발밑의 줄이 장마다 다릅니다({feet}). 바닥에서 떠오릅니다.")
                gone = [k for k, s in enumerate(shots) if (s[0, :, 3] > 0).any() or (s[:, 0, 3] > 0).any() or (s[:, -1, 3] > 0).any()]
                if gone:
                    found.append(f"{name} {way}: {gone}번째 장이 캔버스 끝에 닿았습니다. size를 키우세요.")
        for view in self.views:
            found += [f"{view}: {line}" for line in look_at(self.pose(view), [self.colors[c] for c in self.small])]
        return found

    def sheet(self):
        """(그림 (H, W, 4) uint8, 자리). 줄은 동작과 방향, 칸은 장이다. 한 칸의 크기는 모두 같다."""
        w, h = self.size
        lines = [(name, way, self.frames(name, way)) for name in self.moves for way in self.ways]
        wide = max(len(f) for _, _, f in lines)
        out = np.zeros((h * len(lines), w * wide, 4), np.uint8)
        table = {"cell": [w, h], "foot": list(self.foot()), "rows": []}
        for r, (name, way, frames) in enumerate(lines):
            for k, canvas in enumerate(frames):
                out[r * h:(r + 1) * h, k * w:(k + 1) * w] = pixels(canvas)
            table["rows"].append({"move": name, "way": way, "row": r, "frames": len(frames), "fps": self.moves[name][0]})
        return out, table

    def board(self, scale=4, ground="#8a9a78", gap=8, only=None, widest=1600):
        """눈으로 볼 판 (H, W, 3). 줄은 동작이고, 한 줄에 네 방향의 장들이 나란히 놓인다. 너무 넓으면 방향마다 줄을 바꾼다. only는 볼 동작의 이름."""
        w, h = self.size
        lines = [[self.frames(name, way) for way in self.ways if "left" not in way] for name in self.moves if only in (None, name)]
        if max(sum(len(f) * w + gap for f in line) for line in lines) * scale > widest:
            lines = [[f] for line in lines for f in line]
        wide = max(sum(len(f) * w + gap for f in line) for line in lines)
        out = np.tile(np.array(list(bytes.fromhex(ground[1:])), np.uint8), (len(lines) * (h + 2), wide, 1))
        for r, line in enumerate(lines):
            x = 0
            for frames in line:
                for canvas in frames:
                    a = pixels(canvas)
                    m = a[..., 3] > 0
                    out[r * (h + 2) + 1:r * (h + 2) + 1 + h, x:x + w][m] = a[m][:, :3]
                    x += w
                x += gap
        return np.repeat(np.repeat(out, scale, 0), scale, 1)

    def parade(self, fps=12, ground="#8a9a78"):
        """모든 방향과 동작을 한 화면에서 함께 움직인 (N, H, W, 3). 걸음이 살아 있는지 본다."""
        w, h = self.size
        names, ways = list(self.moves), self.ways
        span = [len(self.steps(n, "front")) / self.moves[n][0] for n in names]
        total = max(int(np.ceil(max(span) * fps)), 1)
        while not all(abs(total / fps / s - round(total / fps / s)) < 1e-6 for s in span) and total < fps * 12:
            total += 1
        back = np.array(list(bytes.fromhex(ground[1:])), np.uint8)
        out = np.tile(back, (total, h * len(names), w * len(ways), 1))
        for r, name in enumerate(names):
            for c, way in enumerate(ways):
                shots = [pixels(s) for s in self.frames(name, way)]
                for t in range(total):
                    s = shots[int(t / fps * self.moves[name][0] + 1e-6) % len(shots)]
                    m = s[..., 3] > 0
                    out[t, r * h:(r + 1) * h, c * w:(c + 1) * w][m] = s[m][:, :3]
        return out
