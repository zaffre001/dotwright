// 규칙만으로 모든 판이 풀리는지, 적어 둔 최소 걸음 수가 맞는지 너비 우선 탐색으로 본다: node games/check_sheep.js
const R = require("./sheep/rules.js"), WAYS = Object.keys(R.WAYS), LETTER = { up: "↗", right: "↘", down: "↙", left: "↖" };

function solve(level) {
  const first = R.begin(level), seen = new Map([[R.key(first), null]]);
  let edge = [first], depth = 0;
  while (edge.length) {
    const next = []; depth++;
    for (const state of edge) for (const way of WAYS) {
      const s = R.copy(state);
      if (!R.step(s, way)) continue;
      const key = R.key(s);
      if (seen.has(key)) continue;
      seen.set(key, [R.key(state), way]);
      if (R.won(s)) { const path = []; for (let at = key; seen.get(at); at = seen.get(at)[0]) path.unshift(seen.get(at)[1]); return { steps: depth, path, seen: seen.size }; }
      next.push(s);
    }
    edge = next;
  }
  return { steps: 0, path: [], seen: seen.size };
}

function faults(level) {  // 그림이 성립하려면 지켜야 할 것
  const L = R.read(level), out = [];
  for (const c of Object.values(L.cells)) for (const [dx, dy] of [[1, 0], [0, -1]]) {
    const front = L.cells[`${c.x + dx},${c.y + dy}`];
    if (front && front.high > c.high) out.push(`(${front.x}, ${front.y})의 단이 뒤의 (${c.x}, ${c.y})를 가립니다`);
  }
  const pens = Object.values(L.cells).filter(c => c.kind === "p").length;
  if (pens < L.sheep.length) out.push(`우리가 ${pens}칸인데 양은 ${L.sheep.length}마리입니다`);
  return out;
}

let bad = 0;
R.LEVELS.forEach((L, k) => {
  const r = solve(k), wrong = faults(k);
  if (!r.steps) wrong.push("풀 수 없습니다"); else if (r.steps !== L.best) wrong.push(`적어 둔 최소 걸음은 ${L.best}입니다`);
  console.log(`${k + 1}판: 양 ${R.read(k).sheep.length}마리, 최소 ${r.steps}걸음 ${r.path.map(w => LETTER[w]).join("")} (살핀 상태 ${r.seen})`);
  for (const w of wrong) { console.log("  " + w); bad++; }
});
console.log(bad ? `잘못 ${bad}곳` : "모든 판이 풀립니다");
process.exit(bad ? 1 : 0);
