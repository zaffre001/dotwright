"""효과음과 음악을 계산해서 만든다. 녹음한 소리는 쓰지 않는다. numpy가 필요하다.

    python sounds.py [저장할 폴더]

그림처럼 소리도 줄인다. 발소리는 흙을 밟는 소리를 흉내 내지 않고 "톡" 한 번이다. 무엇이 일어났는지만 들리면 된다.
"""
import sys
import wave
from pathlib import Path

import numpy as np

RATE = 44100


def note(name):
    """'A4' 같은 음이름의 진동수."""
    step = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}[name[0]] + name.count("#")
    return 440.0 * 2 ** (step / 12 + int(name[-1]) - 4)


def tone(freq, seconds, wave="sine", fall=6.0, rise=0.004):
    """freq는 진동수, 또는 (처음, 끝). fall이 클수록 빨리 잦아든다."""
    t = np.arange(int(seconds * RATE)) / RATE
    first, last = freq if isinstance(freq, tuple) else (freq, freq)
    phase = np.cumsum(first * (last / first) ** (t / seconds)) / RATE
    shape = {"sine": lambda p: np.sin(2 * np.pi * p), "soft": lambda p: np.sin(2 * np.pi * p) + 0.3 * np.sin(4 * np.pi * p) + 0.1 * np.sin(6 * np.pi * p),
             "pulse": lambda p: np.tanh(4 * np.sin(2 * np.pi * p)), "bell": lambda p: np.sin(2 * np.pi * p) + 0.35 * np.sin(2 * np.pi * p * 4.0) * np.exp(-t * 18)}[wave]
    return shape(phase) * np.exp(-t * fall) * np.minimum(t / rise, 1) * np.minimum((seconds - t) / 0.01, 1)


def hiss(seconds, low, high, fall=8.0, rise=0.004, seed=0):
    """low에서 high 헤르츠 사이만 남긴 잡음."""
    n = int(seconds * RATE)
    spectrum = np.fft.rfft(np.random.default_rng(seed).normal(size=n))
    freq = np.fft.rfftfreq(n, 1 / RATE)
    spectrum *= np.exp(-np.maximum(low - freq, 0) / (low * 0.3)) * np.exp(-np.maximum(freq - high, 0) / (high * 0.3))
    out, t = np.fft.irfft(spectrum, n), np.arange(n) / RATE
    return out / np.abs(out).max() * np.exp(-t * fall) * np.minimum(t / rise, 1) * np.minimum((seconds - t) / 0.01, 1)


def mix(*parts):
    """(시작 초, 크기, 소리) 목록을 겹친다."""
    out = np.zeros(max(int(at * RATE) + len(s) for at, _, s in parts))
    for at, loud, s in parts:
        out[int(at * RATE):int(at * RATE) + len(s)] += loud * s
    return out


def whoosh():
    """칼바람. 높아졌다가 낮아지는 바람 한 줄기."""
    parts = [(0.012 * k, 1 - abs(k - 4) / 6, hiss(0.06, low, low * 1.9, fall=18, rise=0.02, seed=k)) for k, low in enumerate((500, 800, 1300, 2000, 2600, 2200, 1500, 900))]
    return mix(*parts)


SOUNDS = {
    "step": lambda: mix((0, 0.8, tone((190, 90), 0.07, fall=45)), (0, 0.25, hiss(0.04, 600, 1800, fall=70))),
    "jump": lambda: tone((280, 620), 0.16, "soft", fall=9),
    "land": lambda: mix((0, 0.9, tone((150, 60), 0.12, fall=28)), (0, 0.3, hiss(0.1, 300, 1200, fall=35, seed=2))),
    "slash": whoosh,
    "drop": lambda: mix((0, 0.8, tone((520, 180), 0.09, "soft", fall=25)), (0.13, 0.35, tone((420, 200), 0.06, "soft", fall=35))),
    "alert": lambda: mix((0, 0.6, tone(note("E5"), 0.09, "pulse", fall=8)), (0.08, 0.7, tone(note("B5"), 0.22, "pulse", fall=9))),
    "growl": lambda: mix(*[(0.09 * k, 0.8, tone((f, f * 0.7), 0.13, "pulse", fall=10, rise=0.03) * (1 + 0.6 * np.sin(2 * np.pi * 31 * np.arange(int(0.13 * RATE)) / RATE))) for k, f in enumerate((92, 110, 84, 98, 70))]),
    "munch": lambda: mix(*[(0.2 * k, 0.8, hiss(0.07, 700, 2600, fall=40, seed=10 + k)) for k in range(3)], *[(0.2 * k, 0.5, tone((240, 140), 0.06, fall=40)) for k in range(3)]),
    "heart": lambda: mix(*[(0.075 * k, 0.6, tone(note(n), 0.5, "bell", fall=7)) for k, n in enumerate(("C5", "E5", "G5", "C6"))]),
    "coin": lambda: mix((0, 0.6, tone(note("B5"), 0.08, "pulse", fall=6)), (0.07, 0.6, tone(note("E6"), 0.35, "pulse", fall=9))),
    "blip": lambda: tone(note("A5"), 0.03, "pulse", fall=30),
    "hurt": lambda: mix((0, 0.8, tone((520, 160), 0.2, "pulse", fall=10)), (0, 0.4, hiss(0.08, 500, 2500, fall=30, seed=4))),
}

# 음악. (음이름, 박) 목록이고 -는 쉼표다. 오르골 가락에 낮은 소리만 받친다.
TUNES = {
    "road": dict(beat=0.27, melody="""
G4 1 C5 1 E5 1 D5 1 C5 2 A4 2  G4 1 A4 1 C5 1 E5 1 D5 4
E5 1 G5 1 E5 1 D5 1 C5 2 A4 2  G4 1 C5 1 D5 1 E5 1 C5 4
""", bass="C3 E3 A2 C3 F2 A2 G2 B2 C3 E3 A2 C3 F2 G2 C3 G2"),
    "night": dict(beat=0.42, melody="""
E5 2 B4 1 C5 1 D5 2 A4 2  C5 2 G4 1 A4 1 B4 4
A4 2 E4 1 G4 1 A4 2 C5 2  B4 1 A4 1 G4 2 E4 4
""", bass="A2 E3 F2 C3 C3 G2 G2 D3 F2 C3 F2 A2 G2 D3 A2 E3"),
}


def tune(name):
    """끝과 처음이 이어지는 음악 한 바퀴. 넘친 울림은 앞에 더한다."""
    spec, parts, at = TUNES[name], [], 0.0
    beat, words = spec["beat"], spec["melody"].split()
    for pitch, long in zip(words[::2], words[1::2]):
        if pitch != "-":
            parts.append((at, 0.5, tone(note(pitch), beat * int(long) + 0.5, "bell", fall=3.2)))
        at += beat * int(long)
    bass = spec["bass"].split()
    for k, pitch in enumerate(bass):
        parts.append((k * at / len(bass), 0.42, tone(note(pitch), at / len(bass) + 0.3, "soft", fall=2.6, rise=0.02)))
    out, n = mix(*parts), int(round(at * RATE))
    out[:len(out) - n] += out[n:]
    return out[:n]


def level(sound, peak=0.7):
    return sound / np.abs(sound).max() * peak


def save(path, sound):
    """16비트 WAV. sound는 (표본 수,) 또는 (표본 수, 2)."""
    data = np.rint(np.clip(sound, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1 if data.ndim == 1 else 2)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data.tobytes())


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "out"
    out.mkdir(parents=True, exist_ok=True)
    for name, make in SOUNDS.items():
        save(out / f"{name}.wav", level(make()))
    for name in TUNES:
        save(out / f"music_{name}.wav", level(tune(name)))
