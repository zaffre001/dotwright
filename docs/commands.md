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
| `works` | 완성된 그림의 코드. 새로 그린 해녀, 라면, 할머니, 달팽이, 소방관, 포장마차, 부두, 벤치와 시점 장면 여섯에는 줄이기 계획(`BRIEF`)이 있다 |
| `docs/coverage.md` | pixelcore와 기능 대조. 아직 없는 것도 적었다 |
