// 규칙만으로 끝까지 풀리는지 본다: node games/check_clocking_out.js
const R = require("./clocking_out/rules.js");
const BOX = { pin: 4, pencils: 11 };
function look(s, early) {  // 눈앞의 것만 보고 누르는 손. early는 얼마나 일찍 누르는가(초)
  const speed = R.STAGES[s.stage].speed;
  const foe = R.near(s);
  if (foe) return foe.u - s.u < 30;
  return s.things.some(t => {
    if (t.gone || t.out) return false;
    if (BOX[t.kind]) { const d = t.u - s.u; return d > 0 && d < 30 - 8 + early * speed; }
    if (t.kind === "pit") { const d = t.u + t.a / 2 - s.u; return d > 0 && d < 29 + early * speed; }
    return false;
  });
}
function play(stage, early) {
  const s = R.begin(stage); let n = 0;
  while (s.state !== "clear" && s.state !== "gone" && n++ < 60 * 120) R.step(s, look(s, early));
  return s;
}
let bad = 0;
for (let stage = 0; stage < R.STAGES.length; stage++) {
  const spread = [-0.08, -0.05, 0, 0.05, 0.08].map(e => { const s = play(stage, e); return `${e >= 0 ? "+" : ""}${e}초 ${s.state} 다침 ${s.hits} 단추 ${s.drops}/${s.all}`; });
  const s = play(stage, 0), idle = R.begin(stage); let n = 0;
  while (idle.state === "run" || idle.state === "fall" || idle.state === "drop") { R.step(idle, false); if (n++ > 9999) break; }
  if (s.state !== "clear" || s.hits || idle.state !== "over") bad++;
  console.log(`판 ${stage + 1}: ${s.time.toFixed(1)}초, 가만히 있으면 ${idle.time.toFixed(1)}초에 ${idle.state}`); spread.forEach(x => console.log("   ", x));
}
process.exit(bad ? 1 : 0);
