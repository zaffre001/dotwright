// "마네킹은 퇴근합니다"의 화면. 규칙이 준 (u, v)를 네 변에 맞춰 돌려 그린다.
(() => {
  const P = Play, R = Rules, { W, H, G, B } = R, INK = "#15121c", LIGHT = "#f6f2ea";
  const TONE = ["#4a9cc4", "#cc6c84", "#b88a2c"];               // 벽지에 적힌 혼잣말의 색
  const SIDE = [[1, 0, 0, 1, 0, H - G], [0, -1, 1, 0, W - G, H], [-1, 0, 0, -1, W, G], [0, 1, -1, 0, G, 0]];
  const WAY = [[1, 0], [0, -1], [-1, 0], [0, 1]];
  const HERO = 36, OTHERS = [[92, 0], [146, 1]];                 // 첫 화면에서 서는 자리
  let mode = "title", t = 0, clock = 0, s = null, best = 0, follow = false, quarter = 0, fx = [], pops = [], shake = 0, stop = 0, chain = 0, chainAt = 0, sums = [], blinked = 0, hopped = false;
  try { best = +localStorage.getItem("dotwright.clocking") || 0; follow = localStorage.getItem("dotwright.follow") === "1"; } catch (e) { /* 저장소를 못 쓰는 곳 */ }

  // 자리 ------------------------------------------------------------------
  function origin(stage, leg) {  // 변마다 화면이 놓이는 세상 속 자리
    let x = 0, y = 0;
    for (let k = 0; k < leg; k++) { const [dx, dy] = WAY[k % 4], run = R.STAGES[stage].legs[k].long - R.span(k); x += dx * run; y += dy * run; }
    return [x, y];
  }
  function place(c, leg, eye) {
    const [ox, oy] = origin(s.stage, leg), [a, b, cc, d, e, f] = SIDE[leg % 4];
    c.setTransform(a, b, cc, d, Math.round(e + ox - eye[0] + shakeX()), Math.round(f + oy - eye[1] + shakeY()));
  }
  const shakeX = () => shake > 0 ? Math.round(Math.sin(clock * 71) * shake * 9) : 0, shakeY = () => shake > 0 ? Math.round(Math.cos(clock * 83) * shake * 9) : 0;
  const rough = (u, y) => ((Math.sin(u * 12.99 + y * 78.23) * 43758.5) % 1 + 1) % 1;

  // 한 변 -----------------------------------------------------------------
  function ground(c, leg, L, last, ink) {
    const pits = L.put.filter(p => p[0] === "pit").map(p => [p[1], p[1] + p[2]]);
    let from = leg ? 0 : -W;
    c.fillStyle = ink;
    for (const [a, b] of [...pits, [L.long + (last ? W : 0), 0]]) {
      c.fillRect(from, 0, a - from, G + 60);
      from = b;
    }
    for (const [a, b] of pits) for (let y = 0; y < G + 2; y += 2) {  // 찢어진 가장자리
      c.fillRect(a, y, 1 + Math.round(rough(a, y) * 3), 2); const w = 1 + Math.round(rough(b, y) * 3); c.fillRect(b - w, y, w, 2);
    }
    if (!last) for (let i = 0; i < B; i++) c.fillRect(L.long - G - B + i, -i - 1, 1, i + 2);
    if (!last) c.fillRect(L.long - G, -R.span(leg + 1), G + 60, R.span(leg + 1) + 2);
  }
  function rim(c, leg, L, last) {  // 굴 안에서는 땅의 윗선만 하얗게 남는다
    let from = 0; c.fillStyle = LIGHT;
    for (const p of [...L.put.filter(p => p[0] === "pit"), [0, L.long, 0]]) { c.fillRect(from, 0, p[1] - from, 2); if (p[2]) { c.fillRect(p[1] - 2, 0, 2, G + 2); c.fillRect(p[1] + p[2], 0, 2, G + 2); } from = p[1] + p[2]; }
  }
  function things(c, list, now, tone) {
    for (const it of list) {
      const u = it.u;
      if (it.kind === "pit") continue;
      if (it.kind === "drop") { if (!it.gone) P.draw("drop", Math.floor(it.u0 / 13) % 4, u, -it.v + Math.round(Math.sin(now * 4 + u * 0.1))); }
      else if (it.kind === "pin" || it.kind === "pencils") P.draw(it.kind + tone, 0, u, 0);
      else if (it.kind === "sign") { P.write("JUMP", u, -34, tone ? LIGHT : INK, 0.5); P.draw("arrow" + tone, 0, u, -38 + (now * 3 % 2 | 0) * 2); }
      else if (it.kind === "ring") P.draw("ring" + tone, 0, u, -30 - (it.hit && now - it.hit < 0.25 ? 2 : 0));
      else if (it.out) { const a = now - it.out.at; P.draw(it.kind + tone, a * 24, it.out.u + a * 210, -(it.out.v + a * 260 - a * a * 260)); }
      else P.draw(it.kind + tone, it.kind === "yarn" ? now * 10 : it.awake ? now * 9 : 0, u, 0);
    }
  }
  function runner(c, now, tone) {
    if (s.safe > 0 && s.state === "run" && !(s.pain > 0) && (now * 14 | 0) % 2) return;
    if (s.state === "over") { P.draw("hurt" + tone, 1, s.u, -s.v); return; }
    const x = s.u, y = -s.v, way = R.lean(s, s.u), air = s.v > R.floor(s, s.u) + 0.5;
    if (s.state === "fall" || s.state === "drop") P.draw("fall" + tone, 0, x, y);
    else if (s.pain > 0) P.draw("hurt" + tone, s.pain > 0.17 ? 0 : 1, x, y);
    else if (s.kick > 0) P.draw("kick" + tone, s.kick > 0.25 ? 0 : s.kick > 0.1 ? 1 : 2, x, y);
    else if (air) P.draw((s.vy > 40 ? "rise" : "fall") + tone, 0, x, y);
    else P.draw((way > 0 ? "climb" : way < 0 ? "descend" : "run") + tone, Math.floor(s.u / 6.4), x, y);
  }
  function side(c, leg, eye) {
    const stage = R.STAGES[s.stage], L = stage.legs[leg], last = leg === stage.legs.length - 1;
    if (!L) return;
    const here = leg === s.leg;
    const list = here ? s.things : L.put.map(([kind, u, a]) => ({ kind, u, u0: u, a, v: kind === "drop" ? a : 0, gone: leg < s.leg && kind === "drop", stale: leg < s.leg && R.FOE[kind] })).filter(x => !x.stale);
    if (here) for (const it of list) if (it.u0 === undefined) it.u0 = it.u;
    place(c, leg, eye);
    const words = color => { if (here) for (const [u, key] of L.line || []) P.write(P.say(key), u, L.cat ? -92 : -(R.span(leg + 1) * 0.5) - 12, color); };
    const all = (tone) => { things(c, list, clock, tone); if (here) { runner(c, clock, tone); bursts(c, tone); } };
    words(TONE[stage.paper]); ground(c, leg, L, last, INK);
    if (L.finish) P.draw("finish", 0, L.finish, 0);
    all("");
    for (const [a, b] of L.cave || []) {
      c.save(); c.beginPath(); c.rect(a, -320, b - a, 320 + G + 60); c.clip();
      c.fillStyle = INK; c.fillRect(a, -320, b - a, 400);
      words("#5c5470"); rim(c, leg, L, last); all("_w"); c.restore();
    }
  }
  function bursts(c, tone) {
    for (const f of fx) { const k = Math.floor((clock - f.at) * 15); if (k < P.count(f.name)) P.draw(f.name + (f.tint ? tone : ""), k, f.u, -f.v); }
    for (const p of pops) { const a = clock - p.at; P.write(p.text, p.u, -p.v - 12 - a * 26, tone ? LIGHT : INK, 0.5); }
  }

  // 판 하나 -----------------------------------------------------------------
  const eyeOf = () => { const [ox, oy] = origin(s.stage, s.leg), [dx, dy] = WAY[s.leg % 4], cam = R.cam(s); return [ox + dx * cam, oy + dy * cam]; };
  function world(c) {
    const stage = R.STAGES[s.stage], L = stage.legs[s.leg], eye = eyeOf();
    c.setTransform(1, 0, 0, 1, 0, 0); P.draw("paper", stage.paper, 0, 0);
    if (s.stage === 0 && s.leg === 0) shop(-eye[0]);
    if (L.cat && s.u > L.cat[0] - 60 && s.u < L.cat[1] + 90) {  // 맞은편에서 내려다보는 고양이
      const rise = Math.min(1, (s.u - L.cat[0] + 60) / 90, (L.cat[1] + 90 - s.u) / 90), hit = clock - blinked < 0.5, foe = s.things.find(x => x.kind === "yarn" && !x.out && x.u > s.u);
      P.draw("giant", hit ? 3 : (clock % 3.7) < 0.12 ? 3 : foe && foe.u - s.u < 70 ? 1 : foe ? 2 : 0, W / 2, Math.round(24 - (1 - rise * rise * (3 - 2 * rise)) * 110 + Math.sin(clock * 1.7) * 2));
    }
    for (const leg of [s.leg - 1, s.leg + 1, s.leg]) if (leg >= 0 && leg < stage.legs.length) side(c, leg, eye);
    hud(c);
  }
  function hud(c) {
    const [a, b, cc, d, e, f] = SIDE[s.leg % 4], long = R.span(s.leg), high = R.span(s.leg + 1);
    c.setTransform(a, b, cc, d, e, f);
    const y = -(high - G) + 5, text = String(s.score);
    c.fillStyle = INK; c.fillRect(6, y, P.wide(text) + 24, 17); c.fillRect(long - 6 - 46, y, 46, 17);
    P.draw("drop", 0, 14, y + 13); P.write(text, 23, y + 2, LIGHT);
    for (let k = 0; k < R.LIVES; k++) { c.fillStyle = k < s.lives ? LIGHT : "#4a4458"; c.fillRect(long - 48 + k * 10, y + 4, 8, 9); }
  }
  function plate(c, lines, y, big) {  // 가운데 놓이는 까만 판
    const w = Math.max(...lines.map(P.wide)) + 24, h = lines.length * 16 + 14;
    c.fillStyle = INK; c.fillRect((W - w) >> 1, y, w, h); c.fillStyle = LIGHT; c.fillRect(((W - w) >> 1) + 2, y + 2, w - 4, 1); c.fillRect(((W - w) >> 1) + 2, y + h - 3, w - 4, 1);
    lines.forEach((line, k) => P.write(line, W / 2, y + 9 + k * 16, k === 0 && big ? "#ffb43c" : LIGHT, 0.5));
  }
  const upright = c => { const q = follow ? s ? s.leg % 4 : 0 : s ? s.leg % 4 : 0, [a, b, cc, d] = SIDE[q]; const w = q % 2 ? H : W, h = q % 2 ? W : H;  // 달리는 변을 아래로 둔 자리
    c.setTransform(a, b, cc, d, [0, 0, W, W][q], [0, H, H, 0][q]); return [w, h]; };

  // 매장과 집 --------------------------------------------------------------
  function shop(x) {  // 받침대. 벽지 색으로 남은 마네킹들은 오늘 야간 근무다
    for (const [u, k] of OTHERS) { P.draw("stand_k", 1, x + u, H - G); P.draw("others", k, x + u, H - G - 5); }
    P.draw("stand_k", 0, x + HERO, H - G);
  }
  function room(c, paper) { P.draw("paper", paper, 0, 0); c.fillStyle = INK; c.fillRect(0, H - G, W, G); }
  function title(c) {
    room(c, 0); shop(0); P.draw("stand", clock * 1.2, HERO, H - G - 5);
    P.draw("title", P.lang === "ko" ? 0 : 1, W / 2, 34 + Math.round(Math.sin(clock * 1.6) * 1.5));
    c.fillStyle = INK; c.fillRect(0, 0, W, 15);
    P.write(P.say("homage"), W / 2, 1, "#ffb43c", 0.5);
    if (clock % 1.1 < 0.75) { const text = P.say("press"), w = P.wide(text) + 14; c.fillStyle = INK; c.fillRect((W - w) >> 1, 140, w, 17); P.write(text, W / 2, 142, LIGHT, 0.5); }
    P.write(P.say("turn") + " " + P.say(follow ? "on" : "off"), 5, H - 14, "#c8c0d8"); P.write(P.say("lang"), W - 5, H - 14, "#c8c0d8", 1);
  }
  const LEAVE = { hop: 3.4, run: 3.85 };
  function leave(c) {
    room(c, 0); shop(0);
    const a = t - LEAVE.hop, far = LEAVE.run - LEAVE.hop;
    if (a < 0) P.draw("stand", clock * 1.2, HERO, H - G - 5);
    else P.draw(a < far / 2 ? "rise" : "fall", 0, HERO + 34 * a / far, H - G - 5 * (1 - a / far) - 56 * (a / far) * (1 - a / far));
    if (t > 0.3 && a < 0) plate(c, P.say(t < 1.8 ? "closed" : "leave").split("\n"), 96);
  }
  function ending(c) {  // 집에도 받침대가 있다
    const x = 66, near = 1.3, hop = 1.75, high = H - G;
    room(c, 1); P.draw("lamp", 0, 140, high); P.draw("stand_k", 0, x, high);
    if (t < near) P.draw("run", t * 15, -20 + (x - 14) * t / near + 20 * t / near, high);
    else if (t < hop) { const a = (t - near) / (hop - near); P.draw(a < 0.5 ? "rise" : "fall", 0, x - 14 + 14 * a, high - 5 * a - 60 * a * (1 - a)); }
    else P.draw("stand", clock * 1.2, x, high - 5);
    const cat = 9.6; if (t > cat) { const u = Math.max(104, 200 - (t - cat) * 40); P.draw("cat", u > 104 ? clock * 8 : 0, u, high); }
    const got = String(sums.reduce((n, v) => n + v, 0)), said = t < hop + 0.3 ? "" : t < 4.2 ? P.say("home") : t < 6.8 ? P.say("stand") : t < 9.4 ? P.say("got").replace("%", got) : t < 10.8 ? "" : t < 13 ? P.say("cat") : P.say("credit");
    if (said) plate(c, said.split("\n"), said === P.say("credit") ? 34 : 70, said === P.say("credit"));
  }

  // 걸음 ------------------------------------------------------------------
  const go = next => { mode = next; t = 0; };
  function stageOf(k) { s = R.begin(k); fx = []; pops = []; chain = 0; s.u = k ? 20 : HERO + 34; go("play"); }
  function face() { P.face(follow && s && mode !== "title" && mode !== "leave" && mode !== "end" ? quarter + s.leg : Math.round(P.turn / 4) * 4); }
  function step(hand) {
    clock += 1 / 60; t += 1 / 60; shake = Math.max(0, shake - 1 / 60);
    const press = hand.hit("act") || hand.hit("up") || hand.hit("touch");
    if (hand.hit("turn")) flip();
    if (mode === "title") {
      if (hand.hit("touch") && hand.at.y > H - 18) { if (hand.at.x < W / 2) flip(); else P.swap(); }
      else if (press && t > 0.3) { go("leave"); sums = []; P.play("bell"); }
    } else if (mode === "leave") {
      if (press && t > 0.6 && t < LEAVE.hop) t = LEAVE.hop;
      if (Math.abs(t - LEAVE.hop) < 1 / 100 && !hopped) { hopped = true; P.play("jump"); }
      if (t > LEAVE.run) { hopped = false; P.tune("lap"); P.play("land"); stageOf(0); }
    } else if (mode === "play") play(press);
    else if (mode === "clear") { if (t > 3 || press && t > 0.8) { if (s.stage + 1 < R.STAGES.length) { quarter += 4; stageOf(s.stage + 1); } else { P.tune(null); P.play("heart"); go("end"); } } }
    else if (mode === "end") { if (press && t > 13.4 || t > 26) { s = null; quarter = 0; go("title"); } }
    face();
  }
  function flip() { follow = !follow; P.play("blip"); try { localStorage.setItem("dotwright.follow", follow ? "1" : "0"); } catch (e) { /* 저장소를 못 쓰는 곳 */ } }
  function play(press) {
    if (stop > 0) { stop -= 1 / 60; if (press) s.want = 0.12; return; }
    const before = s.state;
    R.step(s, press);
    for (const e of s.events) {
      if (e.name === "jump") { P.play("jump"); fx.push({ name: "dust", at: clock, u: s.u, v: 0, tint: true }); }
      else if (e.name === "land") { P.play("land", 1, 0.5); fx.push({ name: "dust", at: clock, u: s.u, v: s.v, tint: true }); }
      else if (e.name === "drop") { chain = clock - chainAt < 0.6 ? Math.min(chain + 1, 9) : 0; chainAt = clock; P.play("pick", Math.pow(2, [0, 2, 4, 7, 9, 12, 14, 16, 19, 21][chain] / 12), 0.7); fx.push({ name: "pop", at: clock, u: e.u, v: e.v }); }
      else if (e.name === "ring") { P.play("coin"); pops.push({ text: "+50", at: clock, u: e.u, v: 44 }); }
      else if (e.name === "kick") P.play("slash");
      else if (e.name === "hit") { P.play("hit"); stop = 0.06; shake = 0.12; blinked = clock; fx.push({ name: "bang", at: clock, u: e.u, v: e.v, tint: true }); pops.push({ text: "+30", at: clock, u: e.u, v: 24 }); }
      else if (e.name === "hurt") { P.play("hurt"); shake = 0.25; stop = 0.08; }
      else if (e.name === "corner") { fx = []; pops = []; }
      else if (e.name === "finish") P.play("heart");
      else if (e.name === "again") { fx = []; pops = []; P.tune("lap"); }
    }
    fx = fx.filter(f => clock - f.at < 1.2); pops = pops.filter(p => clock - p.at < 0.8);
    if (s.state === "over" && before !== "over") P.tune(null);
    if (s.state === "gone") { s = null; quarter = 0; go("title"); return; }
    if (s.state === "clear") { sums[s.stage] = s.drops; const score = s.score; if (score > best) { best = score; try { localStorage.setItem("dotwright.clocking", best); } catch (e) { /* 저장소를 못 쓰는 곳 */ } } go("clear"); }
  }
  function show(c) {
    c.setTransform(1, 0, 0, 1, 0, 0);
    if (mode === "title") return title(c);
    if (mode === "leave") return leave(c);
    if (mode === "end") return ending(c);
    world(c);
    if (mode === "clear") { upright(c); plate(c, [P.say("clear").replace("%", 3 - s.stage), P.say("count").replace("%", `${s.drops}/${s.all}`), P.say(["n1", "n2", "n3"][s.stage])], 76, true); }
    else if (s.state === "over") { const [w, h] = upright(c); c.save(); c.translate((w - W) >> 1, 0); plate(c, [P.say("over"), P.say("go") + " " + Math.max(0, Math.ceil(9.5 - s.since))], (h >> 1) - 34, true); c.restore(); }
    else if (s.leg === 0 && t < 1.8) { c.setTransform(1, 0, 0, 1, 0, 0); plate(c, [P.say("stage").replace("%", 3 - s.stage), P.say(["t1", "t2", "t3"][s.stage])], 36, true); }
  }
  P.start({ step, show, get state() { return { mode, t, s, follow }; }, skip(k, leg = 0) { P.tune(null); stageOf(k); for (let j = 0; j < leg; j++) { s.leg = j + 1; } if (leg) { s.u = 60; const L = R.STAGES[k].legs[leg]; s.things = L.put.map(([kind, u, a]) => ({ kind, u, a, v: kind === "drop" ? a : 0, gone: false, out: null })); s.start = { u: 60, score: 0, drops: 0 }; } }, end() { sums = [60, 50, 40]; s = null; go("end"); } });
})();
