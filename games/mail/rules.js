// "주소가 없습니다"의 규칙. 위에서 본 마을을 걸어 다니며 편지의 임자를 찾는다. 화면은 모른다.
const Rules = (() => {
  const SPEED = 74, REACH = 30;
  // 편지: 누구 것인가. 앞의 다섯 통은 처음부터 가방에 있고, 여섯째는 우체부가 쓰고, 일곱째는 우체부에게 온다
  const LETTERS = ["capybara", "mossback", "deer", "bear", "cat", "fox", "me"];
  const FIRST = 5;
  function begin(map) {
    return { map, x: map.start[0], y: map.start[1], way: "down", go: false, walked: 0, bag: LETTERS.slice(0, FIRST), pick: 0, given: [], phase: 0, talk: null, giving: 0, time: 0, met: {}, events: [] };
  }
  const bit = (map, x, y) => x < 0 || y < 0 || x >= map.w || y >= map.h || (map.solid[(y >> 1) * (map.w >> 1) + (x >> 1)] === 1);
  function blocked(s, x, y) {
    for (const [dx, dy] of [[-5, 0], [5, 0], [-5, -4], [5, -4], [0, 0], [0, -4]]) if (bit(s.map, Math.round(x + dx), Math.round(y + dy))) return true;
    return s.map.folk.some(f => !f.wet && Math.abs(x - f.x) < 15 && Math.abs(y - f.y) < 6);
  }
  function near(s) {
    let best = null, far = REACH;
    for (const f of [...s.map.folk, { who: "box", ...s.map.box }]) { const d = Math.hypot(f.x - s.x, (f.y - s.y) * 1.25); if (d < far) { far = d; best = f; } }
    return best;
  }
  const say = (s, name, more) => s.events.push({ name, ...more });
  // way: {x, y} 방향, act: 말 걸기나 다음 말, next: 다른 편지 고르기
  function step(s, way, act, next, dt = 1 / 60) {
    s.events = []; s.time += dt;
    if (s.phase === 4) return s;
    if (s.giving > 0) { s.giving -= dt; s.go = false; if (s.giving <= 0) { s.talk = { ...s.gift, k: 0, at: s.time }; say(s, "read"); } return s; }
    if (s.talk) {
      s.go = false;
      if (act) { if (s.talk.typing) { s.talk.typing = false; s.talk.full = true; } else if (++s.talk.k >= s.talk.lines.length) { const done = s.talk.then; s.talk = null; if (done) done(s); say(s, "close"); } else { s.talk.at = s.time; s.talk.full = false; say(s, "page"); } }
      return s;
    }
    if (next && s.bag.length > 1) { s.pick = (s.pick + 1) % s.bag.length; say(s, "pick"); }
    const size = Math.hypot(way.x, way.y);
    s.go = size > 0;
    if (size) {
      s.way = Math.abs(way.x) >= Math.abs(way.y) && way.x ? (way.x > 0 ? "right" : "left") : way.y > 0 ? "down" : "up";
      const dx = way.x / size * SPEED * dt, dy = way.y / size * SPEED * dt, x = s.x, y = s.y;
      if (dx && !blocked(s, s.x + dx, s.y)) s.x += dx;
      if (dy && !blocked(s, s.x, s.y + dy)) s.y += dy;
      if (s.x === x && s.y === y) for (const n of [1, -1, 2, -2, 3, -3]) {  // 모서리에 걸리면 살짝 비켜 준다
        const [ax, ay] = dx && !dy ? [dx, n] : dy && !dx ? [n, dy] : [0, 0];
        if ((ax || ay) && !blocked(s, s.x + ax, s.y + ay)) { s.x += dx && !dy ? 0 : Math.sign(ax) * SPEED * dt; s.y += dx && !dy ? Math.sign(ay) * SPEED * dt : 0; break; }
      }
      const moved = Math.hypot(s.x - x, s.y - y); s.walked += moved;
      if (!moved) s.go = false;
      else if (Math.floor(s.walked / 15) !== Math.floor((s.walked - moved) / 15)) say(s, "step");
    }
    if (act) { const f = near(s); if (f) meet(s, f); }
    return s;
  }
  function look(s, f) { const dx = f.x - s.x, dy = f.y - s.y; s.way = Math.abs(dx) > Math.abs(dy) * 1.2 ? (dx > 0 ? "right" : "left") : dy > 0 ? "down" : "up"; }
  const open = (s, who, lines, then) => { s.talk = { who, lines, k: 0, at: s.time, then }; say(s, "open"); };
  function meet(s, f) {
    look(s, f);
    if (f.who === "box") {
      if (s.phase === 1) return open(s, "box", ["box1", "box2"], s => { s.phase = 2; s.bag = ["fox"]; s.pick = 0; say(s, "new"); });
      if (s.phase === 3) return open(s, "box", ["box3", "me1", "me2"], s => { s.phase = 4; s.end = s.time; s.given.push("me"); say(s, "end"); });
      return open(s, "box", [s.phase === 0 ? "box0" : "boxf"]);
    }
    const now = s.bag[s.pick];
    s.met[f.who] = true;
    if (now === f.who) {
      s.bag.splice(s.pick, 1); s.pick = s.bag.length ? s.pick % s.bag.length : 0; s.given.push(now); s.giving = 0.55;
      s.gift = { who: f.who, lines: [f.who + "_yes1", f.who + "_yes2"], then: s => { if (s.phase === 0 && !s.bag.length) { s.phase = 1; say(s, "all"); } else if (s.phase === 2) { s.phase = 3; say(s, "all"); } } };
      say(s, "give"); return;
    }
    open(s, f.who, [f.who + (s.given.includes(f.who) ? "_after" : "_no")]);
  }
  return { LETTERS, FIRST, begin, step, near, blocked, SPEED };
})();
if (typeof module !== "undefined") module.exports = Rules;
