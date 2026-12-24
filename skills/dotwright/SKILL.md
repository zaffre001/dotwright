---
name: dotwright
description: 어떤 주제든, 말이든 사진이든 손그림이든 게임 화면이든 받아 이미지 모델 없이 도트 그림으로 그린다. 인물, 생물, 사물, 풍경, 방, 탑다운 지도, 아이소메트릭 건물, 반복 애니메이션, 캐릭터 시트, 게임 창과 글자. 그리기 전에 무엇을 남기고 버릴지부터 정한다. "픽셀아트로 그려 줘", "이 사진을 도트로", "내 낙서를 도트로", "도트 캐릭터", "스프라이트", "내 게임에 어울리는", "움직이는 배경"에 쓴다. Draws pixel art of any subject without an image model, from words, a photo, a sketch or a game screenshot. Use for "pixel art", sprites, sprite sheets, animated loops, rooms, top-down maps, isometric buildings, game UI, or matching the style of an existing game.
---

# dotwright

도트 그림이 못생겨지는 까닭은 대개 솜씨가 아니라 **줄이지 않은 것**이다. 원과 네모를 조립해 실물을 흉내 내면 장난감 부품이 된다. 사람은 반대로 한다. 무엇으로 알아보는지를 고르고, 나머지를 버리고, 고른 것을 키운다. 이 스킬은 그 순서를 지키게 한다.

## 순서

0. **받은 것을 읽는다.** 말로만 받았으면 1로 간다. 그림을 받았으면 [references/input.md](references/input.md)를 먼저 읽는다. 사진은 아무것도 버리지 않은 그림이라 무엇을 버릴지 골라야 하고, 스케치는 사람이 이미 줄여 놓은 그림이라 그 선택을 지켜야 한다. 도트 그림이나 게임 화면은 그 그림의 규칙을 읽어 새것이 튀지 않게 한다.
   - 사진: `python -m dotwright photo 사진.jpg`
   - 스케치: `python -m dotwright sketch 스케치.jpg`
   - 도트 그림, 게임 화면: `python -m dotwright match 화면.png`
   - 영상, GIF: `python -m dotwright clip 영상.mp4`
   - 캐릭터를 여럿 만들거나 "이 그림체로 계속"이라는 말을 들었으면 [references/style.md](references/style.md)를 읽는다. 프로젝트에 `styles` 폴더가 있으면 이미 정한 그림체가 있는 것이다. `python -m dotwright style 이름 --ask "누구"`로 지시서를 뽑아 따른다.
1. **줄인다.** 코드보다 먼저 `Brief`를 쓴다. 못 채우는 칸이 있으면 아직 그릴 때가 아니다.
   - `sentence` 그림을 본 사람이 하게 될 말. 명사가 아니라 동작이나 상태다. "라면"이 아니라 "한 젓가락 들었더니 면이 끝도 없이 올라온다".
   - `keep` 지우면 못 알아보는 것. 셋까지.
   - `drop` 있지만 뺀 것과 이유. 둘 이상.
   - `push` 실제보다 키우거나 늘이거나 옮기는 것 하나.
   - `light` 빛의 한 문장. 어디서 들어와 어디에 닿고, 어디가 어둡게 남는가. 배경이 있는 그림에만 쓴다.
   - `size`, `colors` 도트와 색의 예산. 서 있는 사람 28도트에 16색, 짐승 15~22도트에 4~8색이 기준이다. 큰 물건을 들었거나 그 한 장이 전부인 그림은 50도트, 20색까지 쓴다. 방 안의 주인공은 화면 키의 35~45%까지 키우고, 한 장에 두 사람을 함께 찍으면 색은 28까지 쓴다. 후보마다 자세가 다르면 가장 큰 것에 맞춘다. 방이나 지도는 폭 160~256도트에 배경만 40~63색이고(빛이 재질마다 몇 단계를 만든다), 소품이 많은 방은 160색까지 쓴다. 인물은 제 색을 따로 들고 온다.
   - `things` 소품과 그 갈래. 사람이 일하거나 사는 자리에만 쓴다.
2. **후보를 찍는다.** 자세나 배치가 서로 다른 것을 둘 이상, 다듬지 않고 만든다. 스케치를 받았으면 자세 대신 색을 달리한다. `python -m dotwright sheet 그림.py`로 원래 크기, 확대, 실루엣을 한 장에 놓고 본다.
   - **방, 지도, 건물이면 배치 후보도 셋 넘게 놓는다.** [starts/layouts.py](starts/layouts.py)를 베껴 상자만 놓고 `python -m dotwright layouts 배치.py`로 견준다. 고른 배치의 시점과 자리를 그대로 옮겨 그린다. 이 단계를 건너뛰면 주인공이 작아지고 벽이 빈다.
3. **실루엣으로 고른다.** 검게 칠해도 무엇을 하는지 읽히는 것만 남긴다. 모두 안 읽히면 고치지 말고 자세를 바꾼다.
4. **다듬는다.** 고칠 때마다 확대한 그림을 직접 본다. `sheet`가 알려 주는 "걸림"은 볼 자리를 가리킬 뿐이다. 걸림이 없다고 예쁜 것은 아니다. `draw()`에는 배경 없는 그림을 돌려준다. 배경까지 넣으면 실루엣이 까만 네모가 된다.
5. **소리 내어 읽는다.** 그림만 보고 `sentence`가 나오는지 묻는다. 안 나오면 묘사를 더하지 말고 `push`를 더 민다.

## 무엇으로 그리나

| 그릴 것 | 방법 | 읽을 것 |
|---|---|---|
| 인물, 짐승, 물건 | **찍기**. 도트를 글자로 하나하나 놓는다. 원이나 네모를 그리는 함수를 쓰지 않는다 | [references/figures.md](references/figures.md) |
| 같은 그림체의 여러 인물 | **그림체**. 표본을 재서 저장하고, 새 인물마다 지시서를 뽑고 견준다 | [references/style.md](references/style.md) |
| 한 인물의 여러 방향과 동작 | **시트**. 부품을 찍고 틀이 옮긴다. 겹친 곳의 그늘도 틀이 넣는다 | figures.md의 "캐릭터 시트" |
| 폭발, 물보라, 불꽃, 낙엽, 검궤적, 트레일, 바람 | **파티클**. 조각은 나이 순서로 찍어 `Burst`로 흩고, 지나간 자리는 `Trail`로 쓴다. 게임에는 `frames(fps)`로 낱장을 뽑아 넣는다 | [references/motion.md](references/motion.md)의 "파티클" |
| 움직이는 그림 | 멈춘 한 장을 먼저 맺고, 주인공, 곁, 둘레 셋만 움직인다 | [references/motion.md](references/motion.md) |
| 옆에서 본 풍경과 건물 | **면**. 큰 면의 수를 먼저 정하고 뒤에서 앞으로 겹친다 | [references/backgrounds.md](references/backgrounds.md) |
| 방 안, 위에서 본 지도, 모서리에서 본 건물 | **시점**. 자리를 (오른쪽, 안쪽, 위)로 적으면 엔진이 도트로 옮긴다. 원근을 눈대중으로 맞추지 않는다 | [references/space.md](references/space.md) |
| 빛, 그늘, 채색 | **빛은 계산한다**. 재질의 색을 하나씩 정하고 `Rays` 하나를 둔다. 볕, 그림자, 사람의 명암이 함께 맞는다. 색을 고르기 전에 "채색은 네 겹이다"를 읽는다 | [references/light.md](references/light.md) |
| 둘 다 | 장면 파일의 `act(stage)`에서 찍은 그림을 배경에 세운다 | [references/engine.md](references/engine.md) |
| 튀는 점, 계단 | 세고 치운다 | [references/clean-pixels.md](references/clean-pixels.md) |

시작은 [starts/figure.py](starts/figure.py), [starts/seated.py](starts/seated.py)(앉은 사람), [starts/cast.py](starts/cast.py)(캐릭터 시트), [starts/loop.py](starts/loop.py)(반복 그림), [starts/scene.py](starts/scene.py), [starts/room.py](starts/room.py), [starts/map.py](starts/map.py)(위에서 본 지도), [starts/shop.py](starts/shop.py)(속이 보이는 건물) 가운데 하나를 베껴서 한다. 완성된 예는 저장소의 `works/`에 있다. 잘 된 것은 `swordsman.py`, `beasts.py`, `haenyeo.py`, `halmeoni.py`(찍기), `night_stall.py`, `campfire.py`, `pier.py`, `snow_bench.py`(면과 움직임), `sunny_room.py`, `stream_home.py`, `rooftop.py`, `lighthouse.py`, `bakery.py`(시점), `canal.py`(하루가 도는 빛과 물), `firefighter.py`(캐릭터 시트)다.

## 늘 지키는 것

- 머리, 목, 어깨는 살과 옷으로 이어진다. 검은 테두리로만 닿으면 머리가 떠 보인다. 다른 것보다 먼저 확인한다.
- 무언가를 하는 사람은 눈을 뜨고 손끝을 본다. 눈의 자리가 얼굴 한가운데면 이쪽을 보는 것이다.
- 눈은 점이다. 눈빛, 코, 얼굴 그늘은 넣지 않는다. 입은 없어도 된다.
- 무늬와 디더로 채우지 않는다. 재질마다 한두 색, 많아야 세 색이다. 방과 지도에서 밝기의 단계와 사람의 명암은 빛이 만든다.
- 재질은 밝기보다 색상으로 가른다. 벽, 판자, 가구가 모두 한 빛깔이면 다시 고른다.
- 온 그림을 고르게 밝히지 않는다. 밝은 곳은 적게, 주인공 곁에 둔다.
- 테두리는 바깥 윤곽에만 한 도트. 물, 불, 김처럼 금세 사라지는 것에는 두르지 않는다.
- 매끈한 타원과 자로 접은 대칭을 그대로 두지 않는다. 한쪽을 누르고, 기울이고, 이를 빠뜨린다.
- 물결이나 가닥을 되풀이하지 않는다. 가닥의 수를 줄이고 저마다 다르게 휜다.
- 인공물은 무엇이 받치고 있는지, 자연물은 어떻게 자랐는지에 답할 수 있어야 한다.
- 장면에서 가장 중요한 색은 한 곳에만 쓴다.

## 실행

파이썬 3.12 이상과 numpy가 필요하다. JPEG나 HEIC 사진을 읽을 때와 영상(`--film mp4`)에는 ffmpeg도 쓴다.

```bash
export PYTHONPATH=<이 폴더>
python -m dotwright sheet 그림.py --out out
python -m dotwright layouts 배치.py --out out
python -m dotwright style 이름 --ask "누구" --out out
python -m dotwright cast 인물.py --out out
python -m dotwright draw 장면.py --out out --time 0
```

`sheet`는 원래 크기, 확대한 그림, 비교표를 함께 저장한다. `draw --time`은 원래 크기(`이름.png`)와 확대한 그림(`이름@3x.png`, 배율은 `--scale`)을 저장하고, 배경이 BRIEF의 크기나 색 수를 넘거나, 벽 하나가 비면 "걸림"으로 알려 준다. `--time`을 빼면 움직이는 그림(`이름.anim.png`)과 여러 순간을 늘어놓은 `이름.strip.png`가 나온다. 인물 뒤에 단순한 한두 면만 깔 때는 장면을 만들지 말고 `stamp.mat(canvas, 뒷색, 바닥색, 바닥 높이)`를 쓴다.
