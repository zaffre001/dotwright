"""배치 후보의 첫 화면. 방, 지도, 건물을 그리기 전에 베껴서 고친다. 고른 후보의 시점과 자리를 장면 파일로 옮긴다.

    python -m dotwright layouts layouts.py --out out
"""
from dotwright import *
from dotwright.plan import Plan

SIZE = (240, 160)
NEAR = Perspective(cx=104, horizon=52, front=178, far=150)  # 눈높이가 낮아 사람이 크게 선다
HIGH = Perspective(cx=150, horizon=16, front=196, far=170)  # 내려다봐서 바닥이 넓다
SIDE = Perspective(cx=170, horizon=48, front=176, far=130)

# "국수 한 그릇을 둘이 나눠 먹는다." who는 화면의 폭과 키, things와 flat은 공간의 크기다
LAYOUTS = {
    "뒤창, 둘을 가까이": Plan(NEAR, SIZE, room=(-40, 250, 110, 226), who=((84, 56, 38, 66), (146, 56, 36, 62)), things=((92, 48, 0, 46, 24, 34), (176, 88, 0, 60, 22, 96), (-40, 70, 0, 34, 40, 120)),
                       flat=((upright(166, 110, 70, 40, 130), "#b8a088"),), windows=tuple(upright(60 + a * 38, 110, 35, 76, 78) for a in (0, 1)), toward=(0.2, -1, -1.4)),
    "내려다본 넓은 방": Plan(HIGH, SIZE, room=(-30, 320, 170, 250), who=((134, 96, 34, 60), (206, 90, 32, 56)), things=((146, 84, 0, 54, 34, 28), (110, 148, 0, 120, 22, 110), (250, 40, 0, 50, 60, 44)),
                      flat=((rug(100, 50, 150, 90), "#a87870"),), windows=tuple(((-30, y, 60), (-30, y + 34, 60), (-30, y + 34, 170), (-30, y, 170)) for y in (60, 100)), toward=(1.4, -0.2, -1)),
    "옆창, 하나는 등지고": Plan(SIDE, SIZE, room=(-10, 300, 120, 230), who=((150, 62, 38, 60), (104, 22, 44, 70)), things=((112, 40, 0, 62, 20, 36), (220, 30, 0, 60, 80, 60)),
                       flat=((upright(80, 120, 60, 70, 100), "#7c98b0"), (upright(170, 120, 40, 90, 70), "#b8a088")), windows=tuple(((-10, y, 64), (-10, y + 30, 64), (-10, y + 30, 160), (-10, y, 160)) for y in (40, 76)), toward=(1.6, -0.3, -1)),
}
