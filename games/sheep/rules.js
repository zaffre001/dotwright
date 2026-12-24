// "양이 말을 안 듣습니다"의 규칙. 화면도 소리도 모른다.
// 목동이 옆 칸에 서면, 양은 반대쪽으로 한 칸 달아난다. 막혀 있으면 꼼짝하지 않는다. 이것이 전부다.
// 자리는 (x, y)다. x는 화면의 오른쪽 아래로, y는 오른쪽 위로 간다. 글자 지도의 맨 윗줄이 y가 가장 큰 줄이다.
const Rules = (() => {
  const WAYS = { up: [0, 1], right: [1, 0], down: [0, -1], left: [-1, 0] };
  const BACK = { up: "down", right: "left", down: "up", left: "right" };
  // . 풀밭  p 우리  T 나무  P 침엽수  R 바위  w 물  = 다리  i 얼음  c 토끼풀  @ 목동  s 양  S 토끼풀 위의 양  빈칸은 섬 밖
  // high는 땅의 높이. gates는 우리의 열린 변, fence는 따로 세운 울타리다. 둘 다 [x, y, 쪽]
  const LEVELS = /* 판 */[
    { "time": "spring", "face": "right", "shift": [0, 8], "best": 4,
      "map": ["  .....T",
              " T....pp",
              "...s..pp",
              ".@.....R",
              "  ....  "], "gates": [[6, 3, "left"], [6, 2, "left"]] },
    { "time": "noon", "face": "right", "best": 9,
      "map": [" T.....  ",
              " .....R. ",
              "T..s..pp ",
              "...s..pp ",
              " ...R..  ",
              "  ..@    "], "gates": [[6, 3, "left"], [6, 2, "left"]] },
    { "time": "stream", "face": "right", "shift": [0, 7], "best": 15,
      "map": [" T..w... ",
              " ..Rw....",
              "@..s=..pp",
              "....w..pp",
              " ..ww.sR.",
              "  .w.... "], "gates": [[7, 3, "left"]] },
    { "time": "autumn", "face": "right", "shift": [0, 4], "best": 19,
      "map":  [" ......T",
               ".@..... ",
               "...s... ",
               ".R...pp ",
               ".s..spp ",
               " .....  "],
      "high": [" 2222211",
               "2222111 ",
               "1111111 ",
               "1110000 ",
               "1100000 ",
               " 00000  "], "gates": [[5, 2, "left"], [5, 1, "left"]] },
    { "time": "night", "face": "left", "best": 18,
      "map": ["  ..c..T",
              "T....s..",
              "ppc.c.s.",
              "pp......",
              " R.....@",
              "  ..R.. "], "gates": [[1, 3, "right"], [1, 2, "right"]] },
    { "time": "snow", "face": "down", "best": 22,
      "map": ["  ..P@. ",
              " .P..Rs.",
              "ppsiiii.",
              "pp.iiii.",
              " R..iis.",
              "  ..... "], "gates": [[1, 3, "right"], [1, 2, "right"]] }
  ]/* 끝 */;

  function read(k) {  // 글자 지도를 칸으로
    const L = LEVELS[k];
    if (L.cells) return L;
    const h = L.map.length, w = Math.max(...L.map.map(r => r.length));
    L.w = w; L.h = h; L.cells = {}; L.sheep = []; L.clover = []; L.walls = new Set();
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const c = L.map[h - 1 - y][x] || " ", at = x + "," + y;
      if (c === " ") continue;
      if (c === "@") L.start = { x, y };
      if (c === "s" || c === "S") L.sheep.push({ x, y });
      if (c === "c" || c === "S") L.clover.push(at);
      L.cells[at] = { x, y, kind: "@sScP".includes(c) ? { "@": ".", s: ".", S: ".", c: ".", P: "T" }[c] : c, high: L.high ? +(L.high[h - 1 - y][x] || 0) : 0 };
    }
    const wall = (x, y, way) => { const [dx, dy] = WAYS[way]; L.walls.add(`${x},${y},${way}`); L.walls.add(`${x + dx},${y + dy},${BACK[way]}`); };
    for (const c of Object.values(L.cells)) if (c.kind === "p") for (const way in WAYS) {
      const [dx, dy] = WAYS[way], next = L.cells[(c.x + dx) + "," + (c.y + dy)];
      if (!(next && next.kind === "p") && !(L.gates || []).some(g => g[0] === c.x && g[1] === c.y && g[2] === way)) wall(c.x, c.y, way);
    }
    for (const [x, y, way] of L.fence || []) wall(x, y, way);
    return L;
  }
  const cell = (s, x, y) => read(s.level).cells[x + "," + y];
  const SOLID = "TRw";
  function open(s, x, y, way) {  // (x, y)에서 way로 나갈 수 있는 땅이면 그 칸
    const [dx, dy] = WAYS[way], next = cell(s, x + dx, y + dy);
    return next && !SOLID.includes(next.kind) && !read(s.level).walls.has(`${x},${y},${way}`) ? next : null;
  }
  const sheepAt = (s, x, y) => s.sheep.findIndex(a => a.x === x && a.y === y);

  function begin(level) {
    const L = read(level);
    return { level, x: L.start.x, y: L.start.y, face: L.face || "right", steps: 0, sheep: L.sheep.map(a => ({ ...a })), clover: [...L.clover], events: [] };
  }
  const won = s => s.sheep.every(a => cell(s, a.x, a.y).kind === "p");

  function flee(s, k, way) {  // 양 k가 way 쪽으로 달아난다
    const a = s.sheep[k], here = a.x + "," + a.y, path = [{ x: a.x, y: a.y }];
    if (s.clover.includes(here)) { s.clover = s.clover.filter(c => c !== here); return { name: "graze", k, way }; }
    for (;;) {
      const from = cell(s, a.x, a.y), next = open(s, a.x, a.y, way);
      if (!next || next.high > from.high || sheepAt(s, next.x, next.y) >= 0) break;
      a.x = next.x; a.y = next.y; path.push({ x: a.x, y: a.y });
      if (next.kind !== "i") break;  // 얼음 위에서는 멈추지 못한다
    }
    return path.length > 1 ? { name: "flee", k, way, path } : { name: "stuck", k, way };
  }
  // 목동이 한 칸 움직인다. 움직였으면 true
  function step(s, way) {
    s.events = []; s.face = way;
    const next = open(s, s.x, s.y, way), k = next ? sheepAt(s, next.x, next.y) : -1;
    if (!next || k >= 0) { s.events.push({ name: "bump", k }); return false; }
    s.x = next.x; s.y = next.y; s.steps++;
    for (const side in WAYS) {
      const [dx, dy] = WAYS[side], near = sheepAt(s, s.x + dx, s.y + dy);
      if (near >= 0) s.events.push(flee(s, near, side));
    }
    if (won(s)) s.events.push({ name: "won" });
    return true;
  }
  const copy = s => ({ ...s, sheep: s.sheep.map(a => ({ ...a })), clover: [...s.clover], events: [] });
  const key = s => `${s.x},${s.y}|${s.sheep.map(a => a.x + "," + a.y).sort().join(" ")}|${s.clover.join(" ")}`;
  return { WAYS, BACK, LEVELS, read, cell, begin, step, copy, key, won, open };
})();
if (typeof module !== "undefined") module.exports = Rules;
