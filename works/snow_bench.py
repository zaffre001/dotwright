"""눈 오는 밤, 공원 벤치.   python -m dotwright draw snow_bench.py --out out --time 0"""
import numpy as np
from dotwright import *
from dotwright.noise import hash2
from dotwright.planes import lit_edge, spill, treetops
from dotwright.stamp import pixels
import bench_pair as fig

W, H = 240, 160
LOOP = Loop(seconds=5, fps=12)
BRIEF = Brief(
    sentence="눈 오는 밤, 벤치의 할아버지가 제 목도리를 눈사람에게 둘러 주고는 재채기를 한다.",
    keep=("눈사람 목의 붉은 목도리", "벤치에 앉은 할아버지", "가로등 하나의 노란 빛"),
    drop={"다른 사람과 건물": "둘만 남은 밤이다", "별과 달": "눈이 오는 하늘이다", "길의 난간": "벤치가 묻힌다"},
    push="붉은 목도리를 눈사람보다 길게",
    size=(W, H), colors=63,
    light="오른쪽 위 가로등의 빛이 벤치와 두 얼굴에만 떨어지고, 왼쪽 숲과 아래 모서리는 푸르게 어둡다.",
    things={"지팡이": ("도구", "할아버지가 걸어온 길"), "목도리": ("사연", "제 것을 벗어 주었다"), "솔가지": ("풀", "눈사람의 머리칼")},
)
F = 1 / 12                   # 한 장의 길이. 때는 모두 장의 수로 적는다
WRAP, INHALE, SNEEZE, WIPE, BACK, HOLD = 11 * F, 24 * F, 33 * F, 42 * F, 51 * F, 54 * F
APART = 2                    # 재채기에 뜬 모자
MOMENTS = (0.0, 1.0, 1.25, 1.7, 2.5, 2.834, 3.0, 3.75, 4.4)
SEAT, FLOOR = 116, 132      # 앉는 판의 윗줄, 벤치 다리가 닿는 줄
LAMP = 190, 30
GX = 66                     # 할아버지 캔버스의 왼쪽
FACES = [(116, 77, 138, 93), (84, 83, 118, 106)]  # 눈사람과 할아버지의 얼굴이 움직이는 자리. draw가 알려 준다
flat = lambda color: Material(ramp(color, steps=1), base=0, unlit=True)


DARK = 92                    # 할아버지의 몸이 가리는 자리. 여기서부터 왼쪽은 불빛을 등졌다


def plank(s, x0, x1, y, tall, tones, low=1):
    """널 하나. 윗모서리에 빛 한 줄, 아래에 그늘 한 줄."""
    s.paint(rect(x0, y, x1 - x0, tall), flat(tones[0]))
    s.paint(rect(x0, y, x1 - x0, 1), flat(tones[1]))
    s.paint(rect(x0, y + tall - low, x1 - x0, low), flat(tones[2]))


def bench(s):
    """살을 하나씩 놓은 공원 벤치. 쇠다리 둘이 등받이까지 이어져 받친다."""
    left, right = 58, 176
    for x in (68, 162):
        s.paint(polygon((x, 82), (x + 4, 82), (x + 5, SEAT), (x + 5, FLOOR + 3), (x, FLOOR + 3)), flat("#2c3450"))
    for k, y in enumerate((84, 93, 102)):
        plank(s, left + (k == 2), DARK, y, 6, ("#5c4058", "#785468", "#40304c"))
        plank(s, DARK, right + (k == 2), y, 6, ("#7c5058", "#a87064", "#54384c"))
    # 등받이 위에 쌓인 눈. 두께가 자리마다 다르다
    x = np.arange(right - left + 2)
    drift = 81 - 2.6 * value_noise(x / 15, 0, 4) - 1.4 * value_noise(x / 6, 0, 9)
    s.paint(below(drift, 85, left - 1), flat("#a8bce4"))
    s.paint(below(drift, 83, left - 1), flat("#dce6f8"))
    lit = below(drift, 83, left - 1)
    s.paint(lit & rect(118, 60, 60, 40), flat("#fff0d0"))


def seat(s):
    left, right = 54, 180
    for a, b, top, face in ((left, DARK, "#785468", "#4c3850"), (DARK, right, "#b87c68", "#6c4450")):
        s.paint(rect(a, SEAT, b - a, 4), flat(top))
        s.paint(rect(a, SEAT + 4, b - a, 3), flat(face))
        s.paint(rect(a, SEAT + 7, b - a, 1), flat("#3c2c40"))
    for x in (62, 166):
        s.paint(polygon((x, SEAT + 8), (x + 5, SEAT + 8), (x + 4, FLOOR + 6), (x - 1, FLOOR + 6)), flat("#2c3450"))
        s.paint(rect(x - 3, FLOOR + 5, 11, 2), flat("#2c3450"))
    for a, b, top, low, seed in ((left, 74, "#c4d2f0", "#8498cc", 3), (161, right, "#fff0d0", "#c8b4b8", 8)):   # 아무도 앉지 않은 두 끝에만 눈이 남았다
        x = np.arange(b - a)
        hump = SEAT - 5.5 * np.sin(np.pi * np.clip((x + 3) / (b - a + 5), 0, 1) ** (1.3 if a > 100 else 0.8)) ** 0.7 + 1.5 * value_noise(x / 5, 0, seed)
        s.paint(below(hump, SEAT + 2, a), flat(low))
        s.paint(below(hump, SEAT + 2, a).moved(1, 0) & below(hump, SEAT, a), flat(top))
    # 벤치 끝에 기대 둔 지팡이
    hook = (ellipse(53, 101, 5, 5) - ellipse(53, 101, 2.6, 2.6)) & rect(46, 94, 13, 8)
    s.paint(limb(56, 101, 50, 137, 1.2, 1.0) | hook, flat("#b07850"))


def lamp(s):
    x, y = LAMP
    iron, edge = "#2c3558", "#7c7488"
    s.paint(rect(x + 13, y + 6, 4, FLOOR - y - 14), flat(iron))
    s.paint(rect(x + 13, y + 6, 1, FLOOR - y - 14), flat(edge))
    s.paint(polygon((x + 10, FLOOR - 16), (x + 20, FLOOR - 16), (x + 22, FLOOR - 6), (x + 8, FLOOR - 6)), flat(iron))
    s.paint(rect(x + 12, y + 40, 6, 3), flat(iron))
    s.paint(limb(x + 15, y + 8, x + 11, y - 6, 1.6, 1.4) | limb(x + 11, y - 6, x + 1, y - 8, 1.4, 1.2), flat(iron))
    s.paint(polygon((x - 7, y - 2), (x - 3, y - 8), (x + 4, y - 8), (x + 8, y - 2)), flat(iron))
    s.paint(polygon((x - 5, y - 2), (x + 6, y - 2), (x + 4, y + 6), (x - 3, y + 6)), flat("#ffe9a8"), glow=1.0)
    s.paint(rect(x - 4, y + 6, 9, 1), flat(iron))
    s.paint(polygon((x - 6, y - 8), (x - 3, y - 11), (x + 3, y - 12), (x + 6, y - 8)), flat("#dce6f8"))   # 갓 위의 눈


# 입에서 시작해 넓어지고, 끊어져 흩어진다
PUFF = ("""
......AaaA..
...AaaaaaaA.
.AaaaaaaaaaA
aaaaaaaaaaaA
.AaaaaaaaaaA
...AAaaaaaA.
.....AAAAA..
""", """
...............AaaA...
..........AaaaaaaaaA..
......AaaaaaaaaaaaaaA.
...AaaaaaaaaaaaaaaaaaA
.aaaaaaaaaaaaaaaaaaaaA
..AAaaaaaaaaaaaaaaaaaA
.....AAaaaaaaaaaaaaaA.
........AAaaaaaaaAAA..
...........AAAAAA.....
""", """
.................AaaaA....
........AaaA...AaaaaaaaA..
.....AaaaaaaaaaaaaaaaaaaA.
....AaaaaaaaaaaaaaaaaaaaaA
......AaaaaaaaaaaaaaaaaaaA
........AAaaaaaaaaaaaaaaA.
...........AaaaaaAAaaaAA..
............AAAAA..AAA....
""", """
..................AaaA....
..........AaaA..AaaaaaaA..
.........AaaaaA.AaaaaaaaA.
..........AAAA...AAaaaAA..
.............AaaA..AAA....
............AaaaaA........
.............AAAA.........
""", """
....................AaA...
...........AaaA....AaaaA..
............AAA.....AAA...
..............AaaA........
...............AAA........
""")


def bough(s, points, seed, dark="#0e1434", needle="#1c3450", snow_color="#8ea2d8"):
    """눈 얹힌 솔가지 하나. 가지를 따라 바늘 다발이 아래로 처지고, 눈은 가지 위에만 드문드문 앉는다."""
    (ax, ay), (bx, by) = points
    n = int(abs(bx - ax) / 5)
    at = lambda t: (ax + (bx - ax) * t, ay + (by - ay) * t + 5 * np.sin(np.pi * t))
    for tone, shift in ((dark, 0), (needle, 1)):
        for k in range(n + 1):
            t, luck = k / n, float(hash2(k, shift, seed))
            px, py = at(t)
            long = (15 - 7 * t) * (0.7 + 0.5 * luck) - 3 * shift
            side = np.sign(bx - ax)
            s.paint(limb(px, py, px + side * (5 + 4 * luck), py + long, 2.6 - 0.6 * shift, 0.7), flat(tone))
    s.paint(limb(ax, ay, *at(0.5), 2.2, 1.5) | limb(*at(0.5), bx, by, 1.5, 0.8), flat("#2a2440"))
    for t, rx, ry in ((0.12, 9, 4.2), (0.42, 11, 4.4), (0.74, 8, 3.2)):
        px, py = at(t)
        s.paint(ellipse(px, py - 2, rx, ry).rough(1.2, 5, seed + int(t * 50)), flat("#6478b4"))
        s.paint(ellipse(px + 1, py - 3, rx - 1.5, ry - 1.2).rough(1.2, 5, seed + int(t * 50)), flat(snow_color))


def build(clock):
    scene = Scene(W, H, clock=clock, sky=Sky(stops=((0, "#1a1f48"), (1, "#1a1f48"))), light=Light(key_intensity=0, occlusion=0, bloom=0.3, azimuth=55))
    x = np.arange(W)
    far = scene.layer("far", depth=300)
    # 눈구름의 밑면 두 겹. 자로 그은 띠 대신 노이즈로 부푼 선이다
    far.paint(below(27 + 13 * value_noise(x / 44, 0, 2) + 3 * value_noise(x / 11, 0, 5), H), flat("#222959"))
    far.paint(below(50 + 11 * value_noise(x / 52, 0, 8) + 3 * value_noise(x / 12, 0, 6), H), flat("#2b356b"))
    far.paint(below(treetops(W, 88, (52, 16), 15, 3), H), flat("#3a4882"))
    snow(far, 80, "#7484b8", falls=1/2, drift=4, seed=11)
    mid = scene.layer("mid", depth=120)
    fir = Material(ramp("#1a2450", "#26336a", "#3c4c88", "#8a9cd0", steps=4), base=0, unlit=True)
    dim = Material(ramp("#222c5e", "#2c3870", "#3c4a86", "#5c6cac", steps=4), base=0, unlit=True)
    mid.paint(below(92 + 5 * value_noise(x / 21, 0, 4), H), flat("#26306a"))
    for at, foot, tall, wide, kind, seed in ((56, 100, 40, 24, dim, 21), (78, 101, 34, 20, dim, 5), (222, 102, 62, 32, dim, 9), (14, 106, 74, 40, fir, 2), (205, 104, 46, 28, fir, 14), (236, 108, 88, 46, fir, 7)):
        conifer(mid, at, foot, tall, wide, kind, cuts=(0.42, 0.74, 1.02), seed=seed)
    for lx, ly in ((40, 88),):                                                              # 멀리 켜진 등 하나
        mid.paint(rect(lx, ly + 3, 1, 14), flat("#1a2148"))
        mid.paint(rect(lx - 1, ly, 3, 3), flat("#ffcf80"), glow=1.0, keep=True)
    ground = scene.layer("ground", depth=60)
    back = below(101 - 5 * smoothstep(120, 20, x) - 3 * smoothstep(170, 240, x) + 2.4 * value_noise(x / 30, 0, 5), H)
    ground.paint(back, flat("#3e4e8c"))
    front = rect(0, 0, W, H) & below(121 + 3 * value_noise(x / 34, 0, 9) - 3 * smoothstep(90, 0, x), H)
    ground.paint(front, flat("#4e62a2"))
    ground.paint(spill((W, H), (132, 139, 88, 17), (176, 136, 58, 14), within=front, seed=5), flat("#8490c4"))
    ground.paint(spill((W, H), (142, 138, 60, 11), (180, 135, 34, 9), within=front, seed=7), flat("#f0d8b8"))
    ground.paint(spill((W, H), (112, FLOOR + 5, 56, 3.2), within=front, seed=9), flat("#5c6aa4"))   # 벤치 밑의 그늘
    for k, (fx, fy) in enumerate(((3, 153), (13, 156), (22, 149), (32, 152), (41, 145), (50, 148), (58, 141), (66, 144))):   # 혼자 걸어온 발자국
        ground.paint(rect(fx, fy, 5, 2) | rect(fx + 1, fy + 2, 3, 1), flat("#3e4e8a" if fx < 54 else "#6070ac"), keep=True)
    s = scene.layer("play")
    bench(s)
    lamp(s)
    # 불빛의 원뿔 두 겹. 공기에 뜬 눈이 받는 만큼만
    x0, y0 = LAMP
    scene.beams.append(Beam(polygon((x0 - 5, y0 + 6), (x0 + 5, y0 + 6), (x0 + 34, FLOOR + 6), (x0 - 122, FLOOR + 6)), "#ffd890", 0.05, "play"))
    scene.beams.append(Beam(polygon((x0 - 4, y0 + 6), (x0 + 4, y0 + 6), (x0 + 12, FLOOR + 6), (x0 - 88, FLOOR + 6)), "#ffd890", 0.05, "play"))
    seat(s)
    for k in range(38):                                                                     # 불빛의 원뿔에 든 눈만 노랗게 빛난다
        a, b, c = (float(hash2(k, n, 17)) for n in range(3))
        px, py = (a * W + 7 * clock.wave(1, c)) % W, clock.cycle(1, b) * (H + 4) - 2
        deep = (py - LAMP[1] - 6) / (FLOOR - LAMP[1])
        lit = 0 < deep and LAMP[0] - 5 - 117 * deep < px < LAMP[0] + 5 + 29 * deep
        s.paint(rect(px, py, 1 + (lit and k % 2), 1), flat("#ffeec0" if lit else "#a8b8e4"), keep=True, plane=True)
    near = scene.layer("near", depth=-40)
    bough(near, ((-4, 20), (46, 24)), 5)
    bough(near, ((-4, 2), (78, 8)), 3)
    young = Material(ramp("#0e1434", "#182448", "#2c4068", "#98acdc", steps=4), base=0, unlit=True)
    conifer(near, 233, 176, 52, 44, young, cuts=(0.4, 0.74, 1.0), seed=6)
    snow(near, 14, "#f4f6ff", size=2, falls=1, drift=5, seed=21, clear=FACES)
    t = clock.within(SNEEZE, SNEEZE + 9 * F)
    if t is not None:                                                                       # 모자에서 털려 나간 눈
        for k in range(10):
            vx, vy = -26 + 7 * k + 5 * float(hash2(k, 1, 6)), 4 + 30 * ((k * 7) % 10) / 10 + 4 * float(hash2(k, 2, 6))
            px, py = GX + 30 + vx * t, (66 if t < 0.1 else 53) - vy * 2.4 * t + 62 * t * t
            size = 3 if k % 3 == 0 and t < 0.6 else 2
            near.paint(rect(px, py, size, 2), flat("#f4f6ff"), keep=True, plane=True)
    return scene


def grampa(clock):
    """둘러 준다 → 들이마신다 → 재채기 → 소매로 훔친다 → 흐트러진 목도리를 다시 여민다."""
    now = clock.time % clock.length
    pick = clock.pick
    now += 1e-6                                                                             # 장의 시작에 걸치지 않게
    if now < WRAP or now >= HOLD:                                                            # 목도리 끝을 쥐고 당긴다
        return dict(face=fig.FOND, arm="hold", tug=pick((0, 0), (4 * F, -1), (8 * F, 0)), powder=2)
    if now < INHALE:                                                                        # 한 바퀴 둘러 넘기고 두 번 다독인다
        tug = pick((WRAP, 1), (15 * F, 0), (17 * F, 1), (19 * F, 0), (21 * F, 1), (23 * F, 0))
        return dict(face=fig.SHUT if 16.5 * F < now < 18.5 * F else fig.FOND if now < 21.5 * F else fig.OPEN, arm="reach", nod=1 if now < 14.5 * F else 0, tug=tug, powder=2)
    if now < SNEEZE:
        return dict(face=fig.SHUT, arm="lap", gape=now > INHALE + 1.5 * F, rear=pick((INHALE, 0), (INHALE + 2 * F, 1), (INHALE + 5 * F, 2)), powder=2)
    if now < WIPE:
        d = now - SNEEZE + 1e-6
        frame = int(d * 12)
        return dict(face=fig.TIGHT, arm="lap", nod=(3, 4, 4, 4, 4, 3, 3, 2, 2)[frame], hop=(4, 12, 15, 15, 13, 8, 3, 0, 0)[frame], kick=frame < 6, powder=0)
    if now < BACK - 2.5 * F:
        return dict(face=fig.SHUT, arm="wipe", nod=1, tug=pick((WIPE, 0), (WIPE + 2 * F, 1), (WIPE + 4 * F, 0), (WIPE + 6 * F, 1)), powder=0 if now < 46.5 * F else 1)
    if now < BACK:
        return dict(face=fig.OPEN, arm="lap", powder=1)
    return dict(face=fig.OPEN, arm="reach", nod=1, powder=1)


def snowman(clock):
    tail = clock.pick((0, None), (WRAP + 2 * F, "lift"), (15 * F, "drop"), (17 * F, "down"), (SNEEZE + F, "lift"), (SNEEZE + 2 * F, "fly"), (SNEEZE + 4 * F, "wave"), (SNEEZE + 6 * F, "fly"), (SNEEZE + 8 * F, "wave"),
                      (SNEEZE + 10 * F, "lift"), (SNEEZE + 12 * F, "drop"), (HOLD, None))
    sway = clock.pick((0, 0), (SNEEZE + F, 2), (SNEEZE + 6 * F, 1), (SNEEZE + 9 * F, 0))
    snug = clock.pick((0, 0), (17 * F, 1), (19 * F, 0))
    return dict(tail=tail, sway=sway, snug=snug)


def act(stage):
    clock, rim = stage.clock, dict(light=1, fire=(LAMP[0], LAMP[1] + 4), reach=150)
    boy = sheets.compose(fig.SNOWMAN, fig.snowman(**snowman(clock)), fig.C)
    old = sheets.compose(fig.GRAMPA, fig.grampa(**grampa(clock)), fig.C)
    top = SEAT + 3 - 55
    stage.put(boy, GX + fig.PAIR + fig.SNOWMAN[0] // 2, top + fig.SNOWMAN[1], order=1, **rim)
    stage.put(old, GX + fig.GRAMPA[0] // 2, top - fig.PAD + fig.GRAMPA[1], order=2, night="#6078c0", **rim)
    t = clock.within(SNEEZE + F, SNEEZE + 9 * F)
    if t is not None:
        art = PUFF[min(int(t * 5), 4)]
        puff = blank(28, 11)
        paint(puff, art, 1, 1, {"a": "#d8e6ff", "A": "#86a0e4"})
        stage.put(puff, 127 + int(9 * t), 108 - int(7 * t), order=3, light=1)
