// "주소가 없습니다"의 화면. 발밑 줄이 위인 것부터 그려 앞뒤로 가린다.
(() => {
  const P = Play, R = Rules, W = P.w, H = P.h, M = P.data, INK = "#2a1c30", CREAM = "#fffaec";
  M.solid = Uint8Array.from(atob(M.bits), c => c.charCodeAt(0)).reduce((out, byte, k) => { for (let b = 0; b < 8; b++) out[k * 8 + b] = byte >> (7 - b) & 1; return out; }, new Uint8Array(M.w * M.h / 4));
  let mode = "title", t = 0, clock = 0, s = null, eye = [0, 0], shade = 0, note = null;
  const aim = () => [Math.max(0, Math.min(M.w - W, s.x - W / 2)), Math.max(0, Math.min(M.h - H, s.y - H / 2 - 8))];
  const mail = who => P.say("to_" + who);

  function wrap(text, wide) {  // 낱말에서 줄을 바꾼다
    const out = [""];
    for (const word of text.split(/(?<!-) /)) { const line = out[out.length - 1]; if (line && P.wide(line + " " + word) > wide) out.push(word); else out[out.length - 1] = line ? line + " " + word : word; }
    return out;
  }
  function folk(f, now) {
    const happy = s && s.given.includes(f.who), x = f.x, y = f.y, flip = s && !f.still && mode === "play" && Math.abs(s.x - x) < 60 ? s.x < x : f.flip;
    if (f.wet) { P.draw("ripple", now * 3, x, y); P.draw("folk_" + f.who, now * 1.6, x, y + Math.round(Math.sin(now * 1.7))); P.draw("wave", now * 3, x, y); }
    else P.draw("folk_" + f.who, f.who === "bear" ? now * 1.2 : happy ? now * 5 : 0, x, y, flip);
    if (f.who === "bear") P.draw("zzz", now * 2, x + 14, y - 16);
  }
  function village(c, now, people, me) {
    c.setTransform(1, 0, 0, 1, 0, 0); c.translate(-Math.round(eye[0]), -Math.round(eye[1]));
    P.draw("ground", now * 5, 0, 0);
    const list = M.things.map(([name, base]) => [base, () => P.draw(name, 0, 0, 0)]);
    list.push([M.box.y, () => P.draw("box", s && (s.phase === 1 || s.phase === 3) ? 1 + (now * 3 | 0) % 2 : 0, M.box.x, M.box.y)]);
    for (const f of people) list.push([f.y, () => folk(f, now)]);
    if (me) list.push(me);
    list.sort((a, b) => a[0] - b[0]).forEach(x => x[1]());
  }
  function hero(now) {
    const pose = s.giving > 0 || s.talk && s.talk.lines[0].endsWith("yes1") && s.talk.k === 0 ? "give" : s.go ? "walk" : "idle", side = s.way === "left" ? "right" : s.way;
    P.draw("shadow", 0, s.x, s.y);
    P.draw(`me_${pose}_${side}`, pose === "give" ? Math.min(2, (0.55 - s.giving) * 8) : pose === "walk" ? s.walked / 8 : now * 4, s.x, s.y, s.way === "left");
  }
  function hud(c) {
    c.setTransform(1, 0, 0, 1, 0, 0);
    if (s.bag.length && !s.talk) {
      const text = mail(s.bag[s.pick]), w = Math.max(P.wide(text) + 34, 96);
      P.frame("paper", 4, 4, w, 23); P.draw("envelope", 0, 9, 8); P.write(text, 28, 8, INK);
      if (s.bag.length > 1) { P.frame("night", 4, 29, P.wide(P.say("other")) + 16, 19); P.write(P.say("other").replace("%", s.bag.length), 12, 31, "#c8c0e0"); }
    } else if (!s.talk && (s.phase === 1 || s.phase === 3)) { const text = P.say("goback"); P.frame("paper", 4, 4, P.wide(text) + 16, 23); P.write(text, 12, 8, INK); }
    const f = !s.talk && s.giving <= 0 && R.near(s);
    if (f) P.draw("talk", clock * 3, f.x - Math.round(eye[0]), f.y - Math.round(eye[1]) - (f.who === "deer" ? 28 : 23));
  }
  function talk(c) {
    const T = s.talk, key = T.lines[T.k], text = P.say(key), reading = key.endsWith("yes1") || key === "me1", chars = Math.floor((s.time - T.at) * 34);
    c.setTransform(1, 0, 0, 1, 0, 0);
    const lines = wrap(text, W - 62), y = s.y - eye[1] > H * 0.62 ? 4 : H - 62;  // 지도 아래쪽에서는 창이 사람을 가리지 않게 위에 뜬다
    const total = lines.join("").length; T.typing = !T.full && chars < total;
    P.frame("paper", 4, y + 13, W - 8, 46); P.frame("night", 11, y + 22, 26, 26); P.draw("face_" + T.who, 0, 15, y + 26);
    const name = P.say("name_" + T.who); P.frame("wood", 38, y, P.wide(name) + 14, 21); P.write(name, 45, y + 4, "#fff4d8");
    let left = T.full ? 1e9 : chars;
    lines.slice(0, 2).forEach((line, k) => { P.write([...line].slice(0, Math.max(0, left)).join(""), 44, y + 24 + k * 15, reading ? "#8a4a34" : INK); left -= line.length; });
    if (!T.typing && clock * 2 % 1 < 0.6) P.draw("more", 0, W - 16, y + 48);
  }
  const banner = (c, lines, y) => { const w = Math.max(...lines.map(P.wide)) + 24; P.frame("paper", (W - w) >> 1, y, w, lines.length * 16 + 12); lines.forEach((line, k) => P.write(line, W / 2, y + 7 + k * 16, k ? "#6c4c50" : INK, 0.5)); };

  function show(c) {
    c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = "#84b45c"; c.fillRect(0, 0, W, H);
    if (mode === "title") {
      eye = [Math.round(24 + 12 * Math.sin(clock * 0.2)), 126]; const x = 112 + (clock * 22) % 190;
      village(c, clock, M.folk, [262, () => { P.draw("shadow", 0, x, 262); P.draw("me_walk_right", clock * 9, x, 262); }]);
      c.setTransform(1, 0, 0, 1, 0, 0);
      P.draw("title", P.lang === "ko" ? 0 : 1, W / 2, 14 + Math.round(Math.sin(clock * 1.6) * 1.5));
      if (clock % 1.1 < 0.75) banner(c, [P.say("press")], 146);
      const text = P.say("lang"); P.frame("night", W - P.wide(text) - 14, H - 20, P.wide(text) + 12, 18); P.write(text, W - 8, H - 18, "#c8c0e0", 1);
      return;
    }
    if (mode === "end") {
      eye = [M.fire[0] - W / 2, M.fire[1] - H / 2 - 6];
      village(c, clock, M.party, [M.fire[1] + 17, () => { P.draw("shadow", 0, M.fire[0] - 26, M.fire[1] + 17); P.draw("me_idle_right", clock * 4, M.fire[0] - 26, M.fire[1] + 17); }]);
      dusk(c, [M.fire[0], M.fire[1] + 4]); P.draw("logs", 0, M.fire[0], M.fire[1]); P.draw("flame", clock * 12, M.fire[0], M.fire[1] - 5);
      c.setTransform(1, 0, 0, 1, 0, 0);
      if (t > 2 && t < 6.5) banner(c, wrap(P.say("end1"), W - 60), 8); else if (t > 7) banner(c, [P.say("end2"), P.say("steps").replace("%", Math.round(s.walked / 10))], 8);
      return;
    }
    village(c, clock, M.folk, [s.y, () => hero(clock)]);
    dusk(c); hud(c);
    if (s.talk) talk(c);
    if (note && clock - note.at < 2.4) { const lines = wrap(P.say(note.key), W - 50); banner(c, lines, H - 20 - lines.length * 16); };
  }
  function dusk(c, fire) {  // 하루가 저문다. 온 화면에 한 색을 곱하므로 색의 수는 늘지 않는다
    if (shade <= 0.01) return;
    const mix = (a, b, k) => Math.round(a + (b - a) * k), stops = [[255, 255, 255], [255, 214, 178], [96, 104, 176]], k = Math.min(1.999, shade * 2), i = Math.floor(k), f = Math.floor((k - i) * 6) / 6;
    c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = "multiply"; 
    const tint = stops[i].map((v, n) => mix(v, stops[i + 1][n], f)), rings = fire ? [[Math.round(41 + Math.sin(clock * 9)), 1], [Math.round(66 + Math.sin(clock * 7)), 0.55], [Math.round(92 + Math.sin(clock * 5)), 0.22]] : [];
    for (let y = 0; y < H; y += 2) {  // 불 둘레는 덜 어둡고 붉다. 고리는 셋이고 두 도트 계단으로 끊는다
      const spans = rings.map(([r, warm]) => { const dy = (y + eye[1] - fire[1]) / 0.72, w = r * r - dy * dy; return [w > 0 ? Math.round(Math.sqrt(w) / 2) * 2 : 0, warm]; });
      c.fillStyle = `rgb(${tint.join()})`; const mid = fire ? Math.round(fire[0] - eye[0]) : 0, far = fire ? spans[2][0] : 0;
      if (!far) { c.fillRect(0, y, W, 2); continue; }
      c.fillRect(0, y, mid - far, 2); c.fillRect(mid + far, y, W, 2);
      spans.forEach(([w, warm], k) => { const inner = k ? spans[k - 1][0] : 0; if (w <= inner) return; c.fillStyle = `rgb(${tint.map((v, n) => mix(v, [255, 222, 170][n], warm)).join()})`; if (inner) { c.fillRect(mid - w, y, w - inner, 2); c.fillRect(mid + inner, y, w - inner, 2); } else c.fillRect(mid - w, y, 2 * w, 2); });
    }
    c.restore();
    if (shade > 0.33) { c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.translate(-Math.round(eye[0]), -Math.round(eye[1])); for (const [name] of M.things) if (P.has(name + "_lit")) P.draw(name + "_lit", 0, 0, 0); c.restore(); }
  }
  const go = next => { mode = next; t = 0; };
  function step(hand) {
    clock += 1 / 60; t += 1 / 60;
    const tapped = hand.hit("tap"), act = hand.hit("act") || tapped;
    if (mode === "title") {
      if (tapped && hand.at.y > H - 22 && hand.at.x > W / 2) { P.swap(); return; }
      if (act && t > 0.3) { s = R.begin(M); eye = aim(); shade = 0; go("play"); P.tune("road"); note = { key: "start", at: clock }; }
      return;
    }
    if (mode === "end") { shade += (1 - shade) * 0.05; if (act && t > 9) { s = null; shade = 0; P.tune(null); go("title"); } return; }
    const way = { x: (hand.held("right") ? 1 : 0) - (hand.held("left") ? 1 : 0), y: (hand.held("down") ? 1 : 0) - (hand.held("up") ? 1 : 0) };
    const swap = hand.hit("back") || tapped && !s.talk && hand.at.y < 50 && hand.at.x < 150;
    R.step(s, way, act && !swap, swap);
    const goal = aim(); eye = eye.map((v, k) => Math.abs(goal[k] - v) < 0.5 ? goal[k] : v + (goal[k] - v) * 0.14);
    shade += (Math.min(0.5, s.given.length * 0.085) - shade) * 0.01;
    for (const e of s.events) {
      if (e.name === "step") P.play("step", 0.95 + Math.random() * 0.1, 0.35);
      else if (e.name === "open" || e.name === "page" || e.name === "pick") P.play("blip");
      else if (e.name === "give") P.play("coin"); else if (e.name === "read") P.play("page");
      else if (e.name === "all") { P.play("heart"); note = { key: s.phase === 1 ? "all1" : "all2", at: clock }; }
      else if (e.name === "new") P.play("coin");
      else if (e.name === "end") { P.play("heart"); P.tune("night"); go("end"); }
    }
    if (s.talk && s.talk.typing && Math.floor(clock * 34) % 3 === 0 && Math.floor(clock * 60) % 5 === 0) P.play("blip", { bear: 0.5, mossback: 0.6, capybara: 0.75, deer: 1.1, fox: 1.25, cat: 1.5 }[s.talk.who] || 1, 0.18);
  }
  P.start({ step, show, get state() { return { mode, t, s, shade }; }, set(k) { shade = k; } });
})();
