# 직접 부르는 명령과 폴더

소개와 설치는 [README](../README.md)에, 그리는 순서와 규칙은 [SKILL.md](../skills/dotwright/SKILL.md)에 있다.

## 명령

에이전트 없이 명령을 직접 부를 수도 있다. 파이썬 3.12 이상과 numpy가 필요하고, JPEG 사진, MP4, GIF에는 ffmpeg도 쓴다.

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

그림체를 저장하고, 그 그림체로 새 인물을 그리는 지시서를 뽑는다.

```bash
python -m dotwright style little --ask "빵집 주인"
```

파티클 여덟 가지와, 검궤적, 트레일, 바람 같은 지나간 자리 여덟 가지를 그린다.

```bash
python -m dotwright draw ../../works/particles.py
```

```bash
python -m dotwright draw ../../works/trails.py
```

데모 게임은 `games` 폴더에서 다시 묶는다. 결과는 HTML 파일 하나다. `main`에 올리면 `.github/workflows/pages.yml`이 게임마다 끝까지 풀리는지 보고 [데모 페이지](https://zaffre001.github.io/dotwright/)에 올린다. 첫 페이지는 `games/index.html`이고 머리 그림은 `works/logo.py`, 링크를 공유할 때 뜨는 배너는 `works/banner.py`다.

```bash
python ../../games/clocking_out/build.py
```

전체 검사도 같은 `skills/dotwright` 폴더에서 돌린다.

```bash
python run_tests.py
```

## 폴더

| 폴더 | 내용 |
|---|---|
| `skills/dotwright/dotwright` | 엔진. 찍기, 시트, 면, 시점, 빛, 움직임, 날씨, 무대, 창, 소리, 영상 |
| `skills/dotwright/references` | 받은 그림 읽기, 인물, 움직임, 배경, 시점과 구도, 빛과 채색, 잡픽셀, 엔진 안내 |
| `skills/dotwright/starts` | 베껴서 시작하는 첫 화면 |
| `skills/dotwright/styles` | 처음부터 든 그림체 셋. 표본 그림과 잰 숫자, 지킬 것과 하지 않을 것 |
| `games` | 데모 게임 셋. `rules.js`가 규칙, `screen.js`가 화면, `build.py`가 그림을 묶는다. `play.js`와 `pack.py`는 함께 쓴다 |
| `docs/subagent-brief.ko.md` | 하위 에이전트에게 그림을 맡기는 지시서 |
| `works` | 완성된 그림의 코드. 새로 그린 해녀, 라면, 할머니, 달팽이, 소방관, 포장마차, 부두, 벤치와 시점 장면 여섯에는 줄이기 계획(`BRIEF`)이 있다 |
| `docs/coverage.md` | pixelcore와 기능 대조. 아직 없는 것도 적었다 |
