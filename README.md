# dotwright

이미지 모델 없이 어떤 주제든 도트 그림으로 그리게 하는 에이전트 스킬이다. 그리는 코드보다 **무엇을 남기고 버릴지 정하는 일**을 앞에 둔다.

![눈 오는 밤 골목의 포장마차](gallery/night_stall.anim.png)

| 해녀 | 양은냄비 라면 |
|---|---|
| ![해녀](gallery/haenyeo@8x.png) | ![라면](gallery/ramyeon@8x.png) |
| 숨비소리를 내쉬며 올라온 해녀가 전복을 번쩍 든다. | 한 젓가락 들었더니 면이 끝도 없이 올라온다. |

아래는 이 저장소의 스킬만 읽은 새 에이전트가 처음 받은 주제로 그린 것이다. "할머니가 볼을 잔뜩 부풀려 얼굴만 한 붕어빵을 호호 분다."

![붕어빵 할머니](gallery/halmeoni@8x.png)

손그림이나 사진에서 시작할 수도 있다. 스케치는 그린 사람의 비율과 과장을 그대로 지키고, 사진은 무엇을 남기고 키울지부터 고른다. 이 달팽이도 새 에이전트가 그렸다. 왼쪽 스케치는 시험하려고 코드로 만든 손그림 흉내다.

![스케치와 그림](gallery/snail.sketch.png)

방 안, 위에서 본 지도, 모서리에서 본 건물도 그린다. 자리를 (오른쪽, 안쪽, 위)로 적으면 시점이 도트로 옮긴다. 재질의 색만 정하면 창으로 든 볕과 등불, 그림자는 공간에서 계산해 몇 단계의 면으로 칠한다.

![위에서 본 마을](gallery/stream_home.anim.png)

"개울 하나만 건너면 집이다." 검사는 나무 뒤로 지나가 문으로 들어간다.

| 방 | 옥탑 |
|---|---|
| ![볕 드는 방](gallery/sunny_room.png) | ![옥탑방](gallery/rooftop.anim.png) |
| 볕 드는 자리는 고양이가 먼저 맡았다. | 방은 하나인데 빨래는 식구 수대로 널렸다. |

아래 두 장은 문장 하나와 이 저장소만 받은 새 에이전트가 그렸다. 그 뒤에 비슷한 색을 합치고, 그때 없어서 직접 만든 함수를 엔진의 것으로 바꾸고, 등대의 계단은 다시 그리고, 빵집의 빛은 엔진이 계산하게 고쳤다.

| 등대 | 빵집 |
|---|---|
| ![등대](gallery/lighthouse@3x.png) | ![빵집](gallery/bakery@3x.png) |
| 편지 한 통 때문에 이 절벽을 다 올라간다. | 새벽 네 시, 온 동네가 자는데 빵집만 먼저 일어나 빵을 굽는다. |

반복 그림은 한 장을 다 그린 뒤에 움직인다. 버티는 순간과 튀는 순간을 가르고, 때에 이름을 붙여 대와 찌와 물결의 박자를 맞춘다.

![부두에서 조는 낚시꾼](gallery/pier.anim.png)

"해 질 녘 부두 끝에서 낚시꾼이 꾸벅꾸벅 조는데, 하필 지금 찌가 움직인다."

![벤치에서 재채기하는 할아버지](gallery/snow_bench.anim.png)

"눈 오는 밤, 공원 벤치에 앉은 할아버지가 제 목도리를 눈사람에게 둘러 주고는 재채기를 한다."

낮에서 밤으로 도는 그림도 만든다. 볕과 등불, 물에 비친 것, 물이 되쏜 빛이 때마다 다시 계산된다.

![운하 옆 찻집의 하루](gallery/canal.anim.png)

"운하 옆 작은 찻집은 하루 종일 열려 있고, 사공은 다리 밑에서 손님을 기다린다."

인물 하나를 네 방향과 동작이 있는 시트로 묶는다. 부품은 손으로 찍고, 겹친 곳의 그늘과 걸음은 틀이 맡는다.

![헬멧이 너무 큰 신참 소방관](gallery/firefighter.cast.anim.png)

"신참 소방관이 눈까지 흘러내린 헬멧 밑으로 겨우 내다보며 제 몸만 한 호스를 메고 간다." 이 네 장도 새 에이전트가 문장을 받아 그렸다. 부두는 사람의 지적을 받아 낚시꾼의 앉은 자세와 비율, 가장자리의 어둠을 다시 그렸고, 벤치는 모자 밑의 민머리를 둥글게 고쳤고, 운하는 밤 벽의 얼룩을 지웠고, 소방관은 직접 만들어 쓴 함수를 엔진의 것으로 바꿨다.

도트 그림이나 게임 화면을 주면 그 그림의 도트 크기, 색, 테두리를 읽어 튀지 않는 새것을 그린다. 영상을 주면 언제 멈추고 무엇이 먼저 움직이는지를 읽는다.

화풍의 기준이 되는 그림:

![검사와 짐승 여덟](gallery/models@6x.png)

## 쓰는 법

`skills/dotwright`를 에이전트의 스킬 폴더에 둔다. Claude Code라면 이렇게 한다.

```bash
git clone https://github.com/zaffre001/dotwright.git
```

```bash
python -m pip install -r dotwright/skills/dotwright/requirements.txt
```

```bash
mkdir -p ~/.claude/skills && ln -s "$PWD/dotwright/skills/dotwright" ~/.claude/skills/dotwright
```

그다음부터는 "비 오는 정류장에서 우산을 나눠 쓰는 두 사람을 도트로 그려 줘"처럼 말하면 된다. 순서와 규칙은 [SKILL.md](skills/dotwright/SKILL.md)에 있다. 파이썬 3.12 이상과 numpy가 필요하고, JPEG 사진, MP4, GIF에는 ffmpeg도 쓴다.

명령을 직접 부를 수도 있다.

```bash
cd skills/dotwright
python -m dotwright sheet ../../works/haenyeo.py
```

```bash
python -m dotwright sketch ../../works/snail.sketch.jpg
```

```bash
python -m dotwright draw ../../works/night_stall.py
```

```bash
python -m dotwright cast ../../works/firefighter.py
```

```bash
python run_tests.py
```

## 폴더

| 폴더 | 내용 |
|---|---|
| `skills/dotwright/dotwright` | 엔진. 찍기, 시트, 면, 시점, 빛, 움직임, 날씨, 무대, 창, 소리, 영상 |
| `skills/dotwright/references` | 받은 그림 읽기, 인물, 움직임, 배경, 시점과 구도, 빛과 채색, 잡픽셀, 엔진 안내 |
| `skills/dotwright/starts` | 베껴서 시작하는 첫 화면 |
| `works` | 완성된 그림의 코드. 새로 그린 해녀, 라면, 할머니, 달팽이, 소방관, 포장마차, 부두, 벤치와 시점 장면 여섯에는 줄이기 계획(`BRIEF`)이 있다 |
| `docs/coverage.md` | pixelcore와 기능 대조. 아직 없는 것도 적었다 |

[pixelcore](https://github.com/xikhar/pixelcore)(MIT)의 생각을 참고했고 코드는 담지 않았다.

## 라이선스

[MIT](LICENSE)
