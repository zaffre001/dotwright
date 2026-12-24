// "양이 말을 안 듣습니다"의 화면. 규칙(rules.js)이 돌려준 일을 그림과 소리로 옮긴다.
if (Play) {
  const P = Play, R = Rules, { C, high: HIGH, levels: VIEWS, cover: COVER } = P.data, W = P.w, H = P.h, LAST = R.LEVELS.length - 1;
  const WAYS = Object.keys(R.WAYS), NAMES = ["up", "right", "down", "left"];
  const luck = n => { const v = Math.sin(n * 127.1 + 11.7) * 43758.5453; return v - Math.floor(v); };
  const pick = (keys, n) => keys[Math.floor(luck(n) * keys.length)];

  let tick = 0, mode = "title", level = 0, s = null, past = [], total = 0, since = 0;
  let man = null, flock = [], eaten = new Set(), say = null, chips = [], veil = null, line = null, lifted = false;
  let want = null, holding = null, held = 0;
  let saved = 0;
  try { saved = Math.min(LAST, +localStorage.getItem("dotwright.sheep") || 0); } catch (e) { /* 저장소를 못 쓰는 곳 */ }
  const save = k => { saved = k; try { localStorage.setItem("dotwright.sheep", k); } catch (e) { /* 저장소를 못 쓰는 곳 */ } };

  // 자리 ------------------------------------------------------------------
  const view = () => mode === "title" ? COVER : VIEWS[level], tag = () => mode === "title" ? "T" : level;
  const place = a => { const [x0, y0] = view().at, gx = (a.x + 0.5) * C, gy = (a.y + 0.5) * C; return [x0 + gx + gy, y0 + 0.5 + (gx - gy) / 2 - a.z * HIGH]; };
  const ground = (x, y) => { const c = s && R.cell(s, x, y); return c ? c.high : 0; };

  // 움직임 ----------------------------------------------------------------
  // 규칙은 한 번에 끝나고, 화면은 그 길을 따라간다. line은 앞으로 걸을 마디의 줄이다
  const actor = (x, y, way) => ({ x, y, z: ground(x, y), way, line: [], still: 0, stride: 0, shake: 0, chew: 0, lift: 0 });
  const end = a => a.line.length ? a.line[a.line.length - 1].to : a;
  function go(a, x, y, long, more = {}) { const from = end(a); a.line.push({ from: { x: from.x, y: from.y, z: from.z }, to: { x, y, z: ground(x, y) }, t: -(more.wait || 0), long, ...more }); }
  function walk(a, quick) {
    const m = a.line[0];
    a.lift = 0;
    if (!m) { a.still++; return; }
    if (m.t < 0) { m.t++; a.still++; return; }
    if (m.t === 0) { if (m.way) a.way = m.way; if (m.start) m.start(); }
    a.still = 0; m.t += quick ? 2 : 1; a.stride++;
    const u = Math.min(1, m.t / m.long), fall = m.from.z - m.to.z;
    a.x = m.from.x + (m.to.x - m.from.x) * u; a.y = m.from.y + (m.to.y - m.from.y) * u;
    if (fall > 0) a.z = u < 0.45 ? m.from.z : m.from.z - fall * ((u - 0.45) / 0.55) ** 2;  // 단의 끝을 넘은 다음에 떨어진다
    else a.z = m.from.z - fall * Math.min(1, u / 0.5);
    if (m.hop) a.lift = Math.sin(Math.PI * u) * m.hop;
    if (u >= 1) { a.x = m.to.x; a.y = m.to.y; a.z = m.to.z; a.lift = 0; a.line.shift(); if (m.done) m.done(); }
  }
  const busy = a => a.line.length > 0;
  function dust(a, n, name = "chip") { const [x, y] = place(a); for (let k = 0; k < n; k++) chips.push({ name, k, x: x + (k - (n - 1) / 2) * 6, y: y + 2, vx: (k - (n - 1) / 2) * 0.35, vy: -0.7 - 0.3 * luck(tick + k), t: 0 }); }

  // 판 ----------------------------------------------------------------------
  function open(k) {
    mode = "play"; level = k; s = R.begin(k); past = []; since = tick; line = null; lifted = false; if (k > saved) save(k);
    settle(); P.tune(VIEWS[k].time === "night" ? "night" : "hill");
  }
  function settle() { man = actor(s.x, s.y, s.face); flock = s.sheep.map((a, k) => actor(a.x, a.y, k % 2 ? "down" : "right")); eaten = new Set(R.read(level).clover.filter(c => !s.clover.includes(c))); say = null; chips = []; }
  function cover() {  // 첫 화면. 양들은 등을 돌리고 있다
    mode = "title"; s = null; since = tick; say = null; chips = []; line = null;
    man = actor(2, 2, "right"); flock = [[3, 4, "up"], [5, 4, "left"], [4, 2, "up"]].map(([x, y, way]) => actor(x, y, way)); P.tune("hill");
  }
  function pass(next) { if (!veil) { veil = { t: 0, next }; P.play("veil"); } }

  function move(way) {
    const before = R.copy(s), from = { x: s.x, y: s.y }, ok = R.step(s, way);
    man.way = way;
    if (!ok) {
      const [dx, dy] = R.WAYS[way]; man.nudge = { dx, dy, t: 0 }; P.play("bump");
      const k = s.events[0].k; if (k >= 0) { flock[k].shake = 12; think(k, "push"); }
      return;
    }
    past.push(before);
    go(man, s.x, s.y, 11, { way, hop: Math.abs(ground(s.x, s.y) - ground(from.x, from.y)) ? 5 : 0, done: () => P.play("step", 0.9 + 0.2 * luck(tick), 0.6) });
    for (const e of s.events) {
      const a = flock[e.k];
      if (e.name === "flee") {
        const slide = e.path.length > 2, dive = ground(e.path[0].x, e.path[0].y) > ground(e.path[1].x, e.path[1].y), last = e.path[e.path.length - 1], home = R.cell(s, last.x, last.y).kind === "p", was = R.cell(s, e.path[0].x, e.path[0].y).kind === "p";
        const seed = s.steps * 7 + e.k;
        e.path.slice(1).forEach((p, i, all) => go(a, p.x, p.y, i ? 6 : dive ? 15 : 11, {
          way: e.way, wait: i ? 0 : 5, hop: i ? 0 : dive ? 7 : 4, slide: i > 0,
          start: i ? null : () => { P.play("bleat", 0.92 + 0.22 * luck(seed)); if (slide) P.play("slip"); },
          done: i < all.length - 1 ? null : () => {
            P.play("land", 1.3, 0.5); dust(a, dive ? 5 : 3, ({ snow: "snow", autumn: "dust" })[VIEWS[level].time] || "chip");
            if (home && !was) { P.play("home"); think(e.k, pick(["in0", "in1", "in2"], seed)); }
            else if (slide) think(e.k, "slip"); else if (dive) think(e.k, "dive");
          } }));
      } else if (e.name === "stuck") { a.shake = 22; a.soon = () => { P.play("huff", 0.95 + 0.15 * luck(tick)); think(e.k, pick(["no0", "no0", "no1", "no2", "no3"], s.steps + e.k * 3)); }; }
      else if (e.name === "graze") { a.chew = 66; const at = `${s.sheep[e.k].x},${s.sheep[e.k].y}`; a.soon = () => { P.play("munch"); think(e.k, "eat"); }; a.gone = () => eaten.add(at); }
      else if (e.name === "won") { mode = "won"; since = tick; total += s.steps; }
    }
  }
  const think = (k, key) => { say = { k, key, t: 0 }; };
  function undo() {
    if (!past.length) return;
    s = past.pop(); P.play("undo"); say = null;
    const back = (a, x, y) => { Object.assign(a, { line: [], shake: 0, chew: 0, soon: null, gone: null, nudge: null }); if (Math.abs(a.x - x) + Math.abs(a.y - y) > 0.01) go(a, x, y, 7); };
    back(man, s.x, s.y); man.way = s.face; s.sheep.forEach((a, k) => back(flock[k], a.x, a.y));
    eaten = new Set(R.read(level).clover.filter(c => !s.clover.includes(c)));
  }
  function again() { if (!s.steps) return; past.push(R.copy(s)); s = R.begin(level); settle(); P.play("undo", 0.8); }  // 다시 하기도 되돌릴 수 있다

  // 마지막 판이 끝나면 양들이 열린 문으로 도로 나온다
  function wander() {
    const taken = new Set([`${s.x},${s.y}`]), goals = [[3, 4], [4, 1], [2, 5]], order = flock.map((a, k) => k).sort((a, b) => flock[b].x - flock[a].x);
    order.forEach((k, n) => {
      const a = flock[k], from = new Map([[`${a.x},${a.y}`, null]]), row = [[a.x, a.y]], goal = goals[n].join();
      for (const [x, y] of row) for (const way of WAYS) {
        const c = R.open(s, x, y, way), key = c && `${c.x},${c.y}`;
        if (c && !from.has(key) && !taken.has(key)) { from.set(key, [`${x},${y}`, way]); row.push([c.x, c.y]); }
      }
      const path = []; for (let at = goal; from.get(at); at = from.get(at)[0]) path.unshift([at, from.get(at)[1]]);
      path.forEach(([at, way], i) => { const [x, y] = at.split(",").map(Number); go(a, x, y, 16, { way, hop: 2, wait: i ? 0 : 20 + n * 46, start: i ? null : () => { P.play("bleat", 0.9 + 0.1 * n); if (!n) think(k, "bye"); } }); });
    });
  }

  // 손 ------------------------------------------------------------------------
  // 손가락은 끄는 쪽으로 간다. 화면의 네 대각선이 네 방향이고, 똑바로 위로 끌면 위 화살표와 같다
  let drag = null;
  const root = document.getElementById("screen").parentNode;
  root.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, way: null }; });
  addEventListener("pointermove", e => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y, far = Math.hypot(dx, dy);
    if (far < 22) return;
    const angle = (Math.atan2(-dy, dx) * 180 / Math.PI + 350) % 360;  // 10도 돌려 놓으면 가로와 세로로 끈 것도 한쪽으로 정해진다
    drag.way = ["up", "left", "down", "right"][Math.floor(angle / 90)]; drag.moved = true;
    if (far > 34) { drag.x = e.clientX - dx / far * 34; drag.y = e.clientY - dy / far * 34; }  // 손가락을 따라가서 돌아서기 쉽다
  });
  for (const name of ["pointerup", "pointercancel"]) addEventListener(name, () => { if (drag && drag.way && !drag.used) want = drag.way; drag = null; });
  function hands(hand) {  // 이번 걸음에 가고 싶은 쪽
    const touching = hand.held("touch") || hand.hit("touch") || drag;
    let now = null;
    if (touching) { if (drag && drag.way) { now = drag.way; if (now !== drag.used) { drag.used = now; want = now; } } }
    else { for (const way of WAYS) if (hand.hit(way)) want = now = way; if (!now) now = holding && hand.held(holding) ? holding : WAYS.find(way => hand.held(way)) || null; }
    held = now && now === holding ? held + 1 : 0; holding = now;
  }

  const inside = (box, p) => box && p && p.x >= box[0] && p.y >= box[1] && p.x < box[2] && p.y < box[3];
  const boxes = {};
  function step(hand) {
    tick++;
    hands(hand);
    const tapped = hand.hit("tap") && !(drag && drag.moved), touch = name => tapped && inside(boxes[name], hand.at);
    const back = hand.hit("back") || touch("back"), retry = hand.hit("again") || touch("again"), push = hand.hit("act") || tapped || WAYS.some(w => hand.hit(w)) && !hand.held("touch");
    if (touch("lang")) P.swap();
    if (veil) {
      veil.t++;
      if (veil.t === 34) { veil.next(); want = null; }
      if (veil.t >= 72) veil = null;
    } else if (mode === "title") {
      if (tick - since > 20 && !touch("lang")) { if (retry && saved) { total = 0; pass(() => open(0)); P.play("blip"); } else if (push) { total = 0; pass(() => open(saved)); P.play("blip"); } }
      if (tick - since === 90 || (tick - since) % 520 === 300) say = { k: -1, key: (tick - since) % 520 === 300 ? "hey1" : "hey", t: 0 };
    } else if (mode === "play") {
      if (back) { undo(); want = null; } else if (retry) { again(); want = null; }
      else if (!busy(man) && !man.nudge) { const way = want || (held > 15 ? holding : null); want = null; if (way) move(way); }
    } else if (mode === "won") {
      const calm = ![man, ...flock].some(busy);
      if (!lifted) { if (calm && tick - since > 24) { lifted = true; since = tick; line = "done" + level; man.way = man.way === "left" ? "down" : man.way === "up" ? "right" : man.way; P.play("clear"); } }
      else if (level < LAST) { if (tick - since > 190 || tick - since > 45 && push) pass(() => open(level + 1)); }
      else if (tick - since === 130) { line = "gate"; wander(); }
      else if (tick - since === 420) line = "end";
      else if (tick - since > 460 && push) { save(0); pass(cover); }
      if (back && !lifted) { mode = "play"; total -= s.steps; undo(); }
    }
    const quick = flock.some(a => a.line.length > 2) && want;
    walk(man); flock.forEach(a => walk(a, quick));
    if (man.nudge && ++man.nudge.t > 9) man.nudge = null;
    for (const a of flock) {
      if (a.shake || a.chew) { if (a.soon && !busy(man)) { a.soon(); a.soon = null; } }
      if (!a.soon) { if (a.shake) a.shake--; if (a.chew && --a.chew === 20 && a.gone) { a.gone(); a.gone = null; } }
    }
    if (say && ++say.t > 86) say = null;
    chips = chips.filter(c => { c.x += c.vx; c.y += c.vy; c.vy += 0.07; return ++c.t < 22; });
  }

  // 그리기 ----------------------------------------------------------------------
  function shade(ctx, a, rows, spot) {  // 해를 뺀 땅을 그늘의 모양으로 오려 낸다
    const [x, y] = spot.map(Math.round);
    ctx.save(); ctx.beginPath(); for (const [dy, x0, x1] of rows) ctx.rect(x + x0, y + dy, x1 - x0, 1); ctx.clip(); P.draw("dusk" + tag(), 0, 0, 0); ctx.restore();
  }
  const looks = way => [way === "up" || way === "left" ? "back" : "front", way === "down" || way === "left"];
  function herder(time) {
    const [side, flip] = looks(man.way); let [x, y] = place(man), k = Math.floor(tick / 9) % 12;
    if (busy(man)) k = 12 + Math.floor(man.stride / 5.5) % 4;
    else if (mode === "won" && lifted && tick - since < 110) k = 16 + (Math.floor((tick - since) / 11) % 2);
    else if (mode === "title" && say && say.t < 60) k = 16 + (Math.floor(say.t / 12) % 2);
    if (man.nudge) { const u = Math.sin(Math.PI * man.nudge.t / 9) * 3; x += (man.nudge.dx + man.nudge.dy) * u; y += (man.nudge.dx - man.nudge.dy) * u / 2; }
    P.draw(`man_${side}_${time}`, k, x, y - man.lift, flip);
  }
  function ewe(a, n, time) {
    let [side, flip] = looks(a.way), [x, y] = place(a), name = "ewe", k = 0;
    const penned = s && !busy(a) && (R.cell(s, a.x, a.y) || {}).kind === "p" && a.still > 45, beat = (tick + n * 137) % 640;
    if (busy(a) && a.line[0].t > 0) { if (!a.line[0].slide) { name = "trot"; k = Math.floor(a.stride / 3) % 4; } }
    else if (a.chew) { side = "front"; k = a.soon ? 0 : 2 + (Math.floor(a.chew / 7) % 2); }
    else if (mode !== "title" && a.still > 60) {  // 가만히 두면 돌아앉아 제 할 일을 한다
      side = "front"; k = beat % 170 < 7 ? 1 : 0;
      if (penned) k = 4 + (beat % 230 < 130 ? 0 : 1);
      else if (beat > 420 && beat < 560 && ".c".includes((R.cell(s, a.x, a.y) || {}).kind || "x")) k = 2 + (Math.floor(beat / 9) % 2);
    }
    if (side === "back") k = name === "trot" ? k : 0;
    if (a.shake && !a.soon) x += Math.floor(a.shake / 3) % 2 ? 1 : -1;
    P.draw(`${name}_${side}_${time}`, k, x, y - a.lift, flip);
  }
  function sign(x, y, ...rows) {  // 하늘에 걸린 쪽지. x가 음수면 오른쪽에서 잰다
    const w = Math.max(...rows.map(P.wide)) + 13, h = rows.length * 15 + 7, left = x < 0 ? W + x - w : x;
    P.frame("paper", left, y, w, h, 6); rows.forEach((words, k) => P.write(words, left + 7, y + 3 + k * 15, "#4c4464"));
  }
  function weather(ctx, time) {
    const kind = { spring: ["petal", 12], autumn: ["leaf", 9], snow: ["snow", 38], night: ["fly", 8] }[time];
    if (!kind) return;
    for (let k = 0; k < kind[1]; k++) {
      const a = luck(k + 3), b = luck(k + 71), fast = 0.6 + 0.8 * luck(k + 29);
      if (time === "night") {  // 반딧불은 풀밭 위를 떠돌며 켜졌다 꺼진다
        const u = (tick * 0.012 * fast + a * 6.3), on = Math.sin(tick * 0.03 * fast + b * 6.3) > -0.1;
        const x = 70 + 180 * a + 22 * Math.sin(u), y = 78 + 62 * b + 9 * Math.sin(u * 1.7);
        if (on) { P.draw("glow", 0, x, y); P.draw("fly", 0, x, y); }
        continue;
      }
      const drop = tick * (time === "snow" ? 0.24 : 0.2) * fast, x = (a * (W + 40) + tick * 0.16 * fast + 9 * Math.sin(tick * 0.02 * fast + b * 6.3)) % (W + 20) - 10, y = (b * 190 + drop) % 190 - 6;
      P.draw(kind[0], Math.floor(tick / 14 + k) % 3, x, y);
    }
  }
  function thought() {
    const a = say.k < 0 ? man : flock[say.k], [x, y] = place(a), words = P.say(say.key), w = P.wide(words) + 13, rise = Math.max(0, 4 - say.t);
    // 목동은 늘 바로 옆에 있다. 말풍선은 목동의 반대쪽으로 뻗는다
    const side = say.k < 0 ? 0 : Math.sign(x - place(man)[0]), at = side > 0 ? x - 6 : side < 0 ? x - w + 6 : x - w / 2, left = Math.max(3, Math.min(W - 3 - w, at)), top = Math.max(20, y - (say.k < 0 ? 57 : 37) + rise);
    P.frame("bubble", left, top, w, 20, 6); P.draw("tail", 0, Math.max(left + 9, Math.min(left + w - 9, x)), top + 19); P.write(words, left + 7, top + 4, "#4c4464");
  }
  function keyed(k, name, right, y, ink) {  // 글쇠와 그 일. 누르면 단추가 된다
    const words = P.say(name), w = P.wide(words) + 19, x = right - w;
    P.draw("keys", k, x, y); P.write(words, x + 19, y + 1, ink); boxes[name] = [x - 3, y - 6, right + 3, y + 20];
    return x - 12;
  }
  function show(ctx) {
    const v = view(), t = tag(), time = v.time, low = v.ink;
    P.draw("sky" + t, 0, 0, 0);
    v.drift.forEach(([x, y, fast], k) => P.draw("cloud" + t, k, (x + 170 + tick * fast) % (W + 190) - 170, y));
    P.draw("land" + t, 0, 0, 0);
    if (P.has("fall" + t)) P.draw("fall" + t, Math.floor(tick / 5), 0, 0);
    if (s) v.clover.forEach((at, k) => P.draw("clover" + t, 2 * k + eaten.has(at), 0, 0));
    for (const a of flock) shade(ctx, a, v.ewe, place(a));
    shade(ctx, man, v.man, place(man));
    const things = v.depth.map((d, k) => [d, () => P.draw("prop" + t, k, 0, 0)]);
    things.push([man.x - man.y + 0.1, () => herder(time)]); flock.forEach((a, k) => things.push([a.x - a.y + 0.05, () => ewe(a, k, time)]));
    things.sort((a, b) => a[0] - b[0]).forEach(([, draw]) => draw());
    for (const c of chips) P.draw(c.name, c.k, c.x, c.y);
    P.draw("mist" + t, 0, 0, 0);
    weather(ctx, time);
    if (say) thought();
    for (const k in boxes) delete boxes[k];
    if (mode === "title") {
      P.draw("title", P.lang === "ko" ? 0 : 1, W / 2, 14 + Math.round(Math.sin(tick * 0.03)));
      if (tick % 80 < 58 || saved) P.write(saved ? P.say("goon").replace("%", saved + 1) : P.say("press"), W / 2, 184, low, 0.5);
      const words = P.say("lang"), w = P.wide(words); P.write(words, 8, 184, low); boxes.lang = [0, 176, w + 14, H];
      if (saved) keyed(5, "fresh", W - 8, 183, low);
      if (boxes.fresh) { boxes.again = boxes.fresh; }
    } else {
      sign(5, 4, line ? P.say(line).replace("%", total) : P.say("n" + level), ...(!line && level === 0 ? [P.say("rule")] : []));
      sign(-5, 4, `${level + 1}/${LAST + 1}`);
      if (mode === "play") {
        const right = keyed(5, "again", W - 8, 183, low); keyed(4, "back", right, 183, low);
        if (level === 0) {  // 어느 화살표가 어느 쪽인지
          P.draw("tile", 0, 42, 172);
          NAMES.forEach((way, k) => { const [dx, dy] = R.WAYS[way]; P.draw("keys", k, 42 - 7 + (dx + dy) * 25, 172 - 6 + (dx - dy) * 12 + (holding === way ? 1 : 0)); });
        }
      }
    }
    if (veil) { const u = veil.t / 72, e = u < 0.5 ? 2 * u * u : 1 - 2 * (1 - u) ** 2; P.draw("veil", 0, W - e * (2 * W + 160), 0); }
  }

  const asked = +(location.hash.slice(1) || 0);  // 주소 끝에 #3을 붙이면 셋째 판부터 연다
  if (asked >= 1 && asked <= LAST + 1) open(asked - 1); else cover();
  P.start({ step, show, peek: () => ({ tick, mode, level, s, total, line, veil: !!veil, busy: [man, ...flock].some(busy) || !!man.nudge }) });
}
