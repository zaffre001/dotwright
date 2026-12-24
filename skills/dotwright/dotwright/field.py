"""위에서 본 땅. 글자로 지도를 적으면 글자마다 한 면이 된다.

타일 그림을 되풀이해 깔지 않는다. 칸의 모서리를 녹이고 흔들어 풀밭, 길, 물이 저마다 다른 윤곽으로 만난다.
"""
import numpy as np

from .noise import hash2, value_noise
from .shape import Shape


def _slide(a, down):
    """down줄만큼 아래로 민다. 음수면 위로. 지도 밖에도 가장자리와 같은 땅이 이어진다고 본다."""
    return a[np.clip(np.arange(len(a)) - down, 0, len(a) - 1)]


def _broad(a, wide):
    """가로로 wide칸이 안 되는 조각을 뺀다. 가파른 기슭의 벽은 한두 도트로 부스러진다."""
    seat = np.lib.stride_tricks.sliding_window_view(np.pad(a, ((0, 0), (wide - 1, wide - 1))), wide, axis=1).all(-1)
    return np.lib.stride_tricks.sliding_window_view(seat, wide, axis=1).any(-1)


class Field:
    """plan은 글자 지도, cell은 한 칸의 도트 수. wobble은 경계가 흔들리는 폭(도트)이다. built에 든 글자는 사람이 만든 것이라 흔들지 않는다."""

    def __init__(self, plan, cell=16, wobble=3.0, built="", seed=0):
        lines = plan.strip("\n").split("\n")
        if len({len(line) for line in lines}) != 1:
            raise ValueError(f"지도의 줄마다 길이가 다릅니다: {[len(line) for line in lines]}")
        self.lines, self.cell = lines, cell
        self.names = sorted(set("".join(lines)))
        self.width, self.height = len(lines[0]) * cell, len(lines) * cell
        grid = np.array([[self.names.index(c) for c in line] for line in lines])
        ys, xs = np.mgrid[0:self.height, 0:self.width] + 0.5
        shake = lambda s: (0.7 * value_noise(xs / cell * 1.1, ys / cell * 1.1, seed + s) + 0.3 * value_noise(xs / cell * 2.7, ys / cell * 2.7, seed + s + 9) - 0.5) * 2 * wobble
        hard = np.isin(grid, [self.names.index(c) for c in built if c in self.names])
        near = lambda x, y: grid[np.clip(y, 0, grid.shape[0] - 1), np.clip(x, 0, grid.shape[1] - 1)]
        u, v = (xs + shake(1)) / cell, (ys + shake(2)) / cell
        iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
        # 한 칸 폭의 길은 제 폭을 지키고 꺾인 모서리만 둥글어지는 가중치다
        weigh = lambda f: (0.5 * (0.5 - f) ** 2, 0.75 - f ** 2, 0.5 * (0.5 + f) ** 2)
        across, along = weigh(u - iu - 0.5), weigh(v - iv - 0.5)
        votes = np.zeros((len(self.names), self.height, self.width))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                name = near(iu + dx, iv + dy)[None]
                np.put_along_axis(votes, name, np.take_along_axis(votes, name, 0) + (across[dx + 1] * along[dy + 1])[None], 0)
        self.index = votes.argmax(0)
        straight = near((xs / cell).astype(int), (ys / cell).astype(int))
        stone = np.isin(straight, [self.names.index(c) for c in built if c in self.names])
        spill = np.isin(self.index, [self.names.index(c) for c in built if c in self.names]) & ~stone
        if spill.any():  # 흔들려 넘어온 자리는 둘레의 땅에 돌려준다
            votes[[self.names.index(c) for c in built if c in self.names]] = -1
            self.index = np.where(spill, votes.argmax(0), self.index)
        self.index = np.where(stone, straight, self.index)

    def mask(self, letters):
        return np.isin(self.index, [self.names.index(c) for c in letters if c in self.names])

    def area(self, letters, high=0):
        """그 글자들의 땅. 솟은 땅 위의 길이면 그 땅의 높이를 high로 준다."""
        return Shape(0, 0, _slide(self.mask(letters), -high))

    def relief(self, heights):
        """땅의 높이 지도. {"hp": 28, "k": 80}처럼 글자마다 높이를 준다. Rays(relief=...)에 넣으면 솟은 땅이 그늘을 드리운다."""
        out = np.zeros((self.height, self.width))
        for letters, high in heights.items():
            out[self.mask(letters)] = high
        return out

    def rim(self, letters, thick, side="top", high=0):
        """땅의 위쪽(top)이나 아래쪽(bottom) 가장자리. 길이나 풀밭의 그늘에 쓴다. 사방을 두르려면 area(...).grown(r)을 먼저 칠한다."""
        m = _slide(self.mask(letters), -high)
        return Shape(0, 0, m & ~_slide(m, thick if side == "top" else -thick))

    def raised(self, letters, high, low=0):
        """솟은 땅. (윗면, 앞에 드러난 벽). 윗면은 high만큼 위로 올라가고, 그 아래로 벽이 선다.
        다른 단 위에 또 솟은 단이면 low에 아랫단의 높이를 준다. 벽은 low에서 끝난다. 아랫단부터 칠한다."""
        m = self.mask(letters)
        body = np.any([_slide(m, -k) for k in range(low, high + 1)], axis=0)
        top = _slide(m, -high)
        return Shape(0, 0, top), Shape(0, 0, body & ~top)

    def sunken(self, letters, deep):
        """꺼진 땅(물, 구덩이). (바닥, 위쪽 기슭에 드러난 벽)."""
        m = self.mask(letters)
        wall = _broad(m & ~_slide(m, deep), 5)
        return Shape(0, 0, m & ~wall), Shape(0, 0, wall)

    def spots(self, letters, count, gap, seed=0, margin=4):
        """그 땅 위에 물건을 놓을 자리들. gap보다 가깝지 않고, 줄을 맞추지 않는다. 자리가 모자라면 덜 준다. 위에서부터 차례로 준다."""
        m = self.mask(letters)
        inside = m.copy()
        for k in range(1, margin + 1):
            inside &= _slide(m, k) & _slide(m, -k) & np.pad(m, ((0, 0), (k, 0)))[:, :-k] & np.pad(m, ((0, 0), (0, k)))[:, k:]
        ys, xs = np.nonzero(inside)
        turn = np.argsort(hash2(xs, ys, seed))
        out = []
        for x, y in zip(xs[turn].tolist(), ys[turn].tolist()):
            if all((x - a) ** 2 + (y - b) ** 2 >= gap ** 2 for a, b in out):
                out.append((x, y))
                if len(out) == count:
                    break
        return sorted(out, key=lambda p: p[1])
