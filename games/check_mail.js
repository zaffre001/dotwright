// 규칙만으로 끝까지 배달되는지, 모든 주민에게 걸어서 닿는지 본다: node games/check_mail.js [묶은 파일]
const fs = require("fs"), path = require("path"), R = require("./mail/rules.js");
const html = fs.readFileSync(process.argv[2] || path.join(__dirname, "mail.html"), "utf8");
const M = JSON.parse(html.match(/"data": ?(\{"w".*?"start": ?\[[^\]]*\]\})/s)[1]);
M.solid = Buffer.from(M.bits, "base64").reduce((out, byte) => { for (let b = 7; b >= 0; b--) out.push(byte >> b & 1); return out; }, []);
const s = R.begin(M), GRID = 4, still = { x: 0, y: 0 };
function route(goal) {  // 네 도트 칸으로 넓게 찾는다
  const key = (x, y) => x + "," + y, from = new Map([[key(0, 0), null]]), line = [[0, 0]], ox = s.x, oy = s.y;
  for (const [i, j] of line) {
    const x = ox + i * GRID, y = oy + j * GRID;
    if ([[0, 0], [2, 0], [-2, 0], [0, 2], [0, -2]].every(([a, b]) => R.near({ ...s, x: x + a, y: y + b })?.who === goal)) {  // 말을 걸 수 있는 거리에 넉넉히 든 자리
      const out = []; for (let k = key(i, j); k; k = from.get(k)) out.unshift(k.split(",").map(Number)); return out.map(([a, b]) => [ox + a * GRID, oy + b * GRID]); }
    for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const k = key(i + a, j + b); if (!from.has(k) && !R.blocked(s, x + a * GRID, y + b * GRID) && !R.blocked(s, x + a * 2, y + b * 2)) { from.set(k, key(i, j)); line.push([i + a, j + b]); } }
  }
  return null;
}
let bad = 0;
function visit(goal) {
  const path = route(goal);
  if (!path) { console.log(`${goal}: 닿을 수 없습니다`); bad++; return; }
  let stuck = null;
  for (const [x, y] of path) { let n = 0; while (Math.hypot(s.x - x, s.y - y) > 1.3 && n++ < 60) R.step(s, { x: Math.abs(x - s.x) > 0.7 ? Math.sign(x - s.x) : 0, y: Math.abs(y - s.y) > 0.7 ? Math.sign(y - s.y) : 0 }); if (n >= 60 && !stuck) stuck = [x, y, Math.round(s.x), Math.round(s.y)]; }
  if (stuck) console.log("  걸린 자리", stuck.join());
  R.step(s, still, true);
  for (let n = 0; (s.talk || s.giving > 0) && n < 600; n++) R.step(s, still, n % 5 === 0);
  console.log(`${goal}: ${path.length * GRID}도트, 받은 이 ${s.given.length}, 단계 ${s.phase}`);
}
const order = ["bear", "mossback", "cat", "deer", "capybara"];
visit("cat");  // 맞지 않는 편지를 먼저 내밀어 본다
if (s.given.length) bad++;
for (const who of order) { while (s.bag[s.pick] !== who) R.step(s, still, false, true); visit(who); }
visit("box"); visit("fox"); visit("box");
console.log(s.phase === 4 && !bad ? `끝까지 배달했습니다. ${s.time.toFixed(0)}초, ${Math.round(s.walked)}도트` : "막혔습니다");
process.exit(s.phase === 4 && !bad ? 0 : 1);
