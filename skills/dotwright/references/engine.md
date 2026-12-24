# 엔진

도트 단위로만 계산한다. 회전하거나 줄인 그림을 쓰지 않는다. 화면의 왼쪽 위가 (0, 0)이다.

## 찍기 — `dotwright.stamp`

그림은 글자 줄이고 `.`은 빈 곳이다. 캔버스는 `[줄][칸]`마다 색 또는 `None`이다.

| 함수 | 하는 일 |
|---|---|
| `blank(w, h)` | 빈 캔버스 |
| `paint(canvas, art, x, y, colors)` | 글자 그림을 놓는다. 부품을 뒤에서 앞으로 겹친다 |
| `outline(canvas, holes=True)` | 다 놓은 뒤 둘레에 테두리. 물과 불은 그다음에 놓는다. 몸에 갇힌 좁은 틈도 검게 되므로, 발가락 사이처럼 비워 둘 틈이 있으면 `holes=False`. 색을 주면(`holes="#5c8c60"`) 갇힌 틈을 그 색으로 메운다 |
| `still(art, colors, bare="l", holes=True)` | 글자 그림 하나를 테두리까지. bare의 글자(가는 선)에는 두르지 않는다 |
| `stamp(canvas, other, x, y)` | 캔버스끼리 얹기 |
| `black(canvas)` | 실루엣 |
| `mat(canvas, back, ground, level)` | 뒤에 한두 면짜리 배경 |
| `save(path, canvas, scale)` | PNG로 저장. scale은 정수배 |
| `stroke(canvas, points, color, width, tip)` | 휘는 한 줄. 낚싯대, 활, 줄. `outline` 뒤에 놓으면 테두리가 없다 |
| `tilt(art, drop, flip=False)` | 글자 그림의 한쪽을 `drop` 도트 떨군다 |
| `sheets.compose(size, parts, colors)` | 부품 [(이름, 그림, x, y)]를 겹치고, 팔 밑과 턱 밑에 그늘을 넣고, 테두리를 두른다 |

부품끼리 떨어져 보여야 하면(머리와 든 팔) 사이를 세 칸 띄운다. 두 칸이면 테두리끼리 붙어 덩어리가 된다. 휘는 가닥은 줄마다 칸 번호를 적고, 칸이 바뀌는 줄에서 두 칸을 이어 준다(`works/ramyeon.py`).

## 면 — 장면 파일

`LOOP = Loop(seconds, fps)`와 `build(clock)`를 둔다. `from dotwright import *`로 다 들어온다. 하늘에 면을 더하는 레이어는 `"dusk"`처럼 부른다. `"sky"`는 엔진이 쓰는 이름이다.

```python
scene = Scene(폭, 높이, clock=clock, sky=Sky(stops=((0, "#34406c"), (1, "#34406c"))), light=Light(...))
layer = scene.layer("play", scroll=1, depth=0, fog=0)     # 먼저 만든 것이 뒤다. depth가 음수면 인물보다 앞
layer.paint(도형, 재질, z=0, plane=True)                    # z가 크면 앞으로 나와 있다. pool=색은 볕이 닿은 곳이 다가갈 색
```

| 갈래 | 이름 |
|---|---|
| 도형 | `rect` `ellipse` `polygon` `limb` `below`(땅) `spill`(고인 빛) `flat`(한 면으로), `\|` `&` `-`로 합친다. 없는 모양은 `Shape(왼쪽, 위, 참거짓 배열)`로 만든다 |
| 하늘 | `Sky(stops=((높이 비율, 색), ...), sun=(x, y, 반지름, 색), halo=(색, 세기), reach=, rings=, stars=)`. `reach`는 빛무리가 해의 몇 배까지 퍼지는가다. 노을에서는 2~2.5로 둔다. 4가 넘으면 원판으로 보인다. 옆으로 누운 구름은 `cloud(...)` |
| 세운 사람의 불빛 | `stage.put(..., fire=(x, y), reach=닿는 거리, tones=((1.0, 색),))`. 테두리에 불빛이 들고 발밑 그늘도 반대로 눕는다. 옷이나 모자가 불빛과 같은 노랑이면 테두리가 사라지므로 `tones`를 붉은 쪽으로 준다 |
| 밤에 세운 사람 | `stage.put(..., night="#6078c0")`. `Rays`가 없는 밤에 준다. 낮처럼 밝게 찍은 몸이 밤빛에 잠기고, 등진 면이 짙어지고, 검은 테두리가 재질의 짙은 색이 된다. `fire`를 함께 주면 불에서 `reach`의 절반까지는 제 색이고 멀수록 잠긴다. 없으면 `Light`의 `azimuth`에 뜬 달이 비춘다. 얼굴에는 면을 나누지 않는다. 불꽃, 등, 글자에는 주지 않는다 |
| 색 | `hues(색, 3)`(밝기는 같고 색상만 다른 이웃), `lift(색, 0.09, 볕의 색)`(밝기와 색상을 함께 옮긴 색) |
| 재질 | `Material(ramp(색들, steps=3), 무늬, base=0~1, gloss=, through=, unlit=)` |
| 빛 | `Light`(하늘과 해), `scene.lamps.append(Lamp(x, y, 색, radius, intensity, z))`, `scene.beams.append(Beam(도형, 색, 0.05, "레이어 이름"))`. 그 레이어 바로 앞에 뜬다 |
| 시점 | `Perspective` `Topdown` `Iso` `Field` `boards` `gable` `steps` `ring` `cast`. [space.md](space.md)에 있다 |
| 자연물 | `tree` `crown`(위에서 본 나무) `conifer` `bush` `grass` `rock` `boulder` `crag` `treetops` `ridge` |
| 날씨 | `snow` `rain` `petals` `embers` `wisp`(김, 연기). 천천히 내리는 눈은 `falls=1/2`나 `1/3`이다. 인물보다 앞에 내리는 `snow` `rain` `petals`에는 `clear=[(왼쪽, 위, 오른쪽, 아래), ...]`로 얼굴이 움직이는 자리를 준다. 송이가 그 앞을 지나지 않는다. 자리는 `draw`가 재서 알려 준다 |
| 매단 것 | `rope(a, b, sag)` → (도형, 점들), `banner(...)` → (도형, 주름) |
| 움직임 | `clock.cycle(번)` `clock.wave(번)` `clock.noise(...)` `clock.wind` `clock.beat(...)` `clock.blend(...)`. 정수 번이라야 끝과 처음이 이어진다. 새 떼, 흔들리는 등, 물결은 [motion.md](motion.md) |
| 물 | `layer.set_mirror(도형, 물가의 줄)`(옆에서 본 풍경), `layer.set_water(도형)`(`Rays`가 있는 공간) |
| 정해진 색 | `Scene(palette=style.colors("그림.png"))`면 그 색만 쓴다. 파일에 `SHADES = 120`을 적으면 배경의 색 수가 는다 |

- 나중에 칠한 것이 앞에 온다. `z`는 울퉁불퉁한 정도라 그림자와 빛에만 쓰인다.
- `Scene(rays=Rays(...))`를 주면 시점으로 그린 면이 공간의 빛을 받는다. 이때는 `matte(색)`로 칠한다. [light.md](light.md)를 본다.
- `paper(색)`은 빛을 따지지 않고 그 색 그대로 나오는 재질이다. 손으로 색을 정하는 밤 풍경과, 스스로 빛나는 창이나 불에 쓴다.
- `unlit=True`면 고른 색이 그대로 나온다. 면의 색을 손으로 정하는 밤 장면은 이쪽이 빠르다.
- `through`는 뒤에 있는 등불이 비치는 정도다. 등불의 `z`보다 앞에 있는 천에 준다. 비친 사람은 같은 재질에 `through`만 낮춰 천 바로 앞에 놓는다(`works/night_stall.py`).
- `face=`에 면 번호를 주면 면마다 빛을 고르게 받는다. 번호가 없으면 등불 둘레로 띠가 생긴다.

## 배경에 세우기 — `act(stage)`

장면 파일에 `act(stage)`를 두면 프레임마다 부른다. `stage.put(캔버스, 발밑x, 발밑y, flip=, order=, shadow=, fire=, water=)`. `water`에 물가의 줄을 주면 물에 거꾸로 비친다. 인물의 색은 배경 팔레트에 섞이지 않는다. `Rays`가 있는 장면에서는 `stage.stand(캔버스, x, y, z)`로 공간의 자리에 세운다. 캔버스의 아랫변 한가운데가 그 자리다. 맞닿은 두 사람은 `stage.together`로 함께 세운다([light.md](light.md)). 거울에 비친 모습은 `stage.reflect(거울, 뒷모습, x, y, z)`로 놓는다([space.md](space.md)). 팔을 한쪽으로 뻗은 인물은 발이 한가운데에서 벗어난 만큼 x를 옮겨 준다. 그림자와 가려짐이 저절로 맞는다. `scene.layer(이름, base=줄)`에 그린 집과 나무는 그 줄보다 위에 선 인물을 가린다.

## 창, 글자, 소리

`dotwright.ui`(창, 대화, 하트, 가방), `dotwright.letters`(한글을 도트로. `letters.write(canvas, "국수", x, y, "#5c3434")`, x와 y는 왼쪽 위), `dotwright.sound`(효과음과 음악을 계산으로), `dotwright.film`(MP4, GIF, APNG).
