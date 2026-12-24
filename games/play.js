// 게임 셋이 함께 쓰는 틀. 정수배 확대, 60분의 1초 고정 걸음, 자판과 손가락, 소리, 도트 글자.
// 규칙(rules)은 화면을 모른다. 그래서 node에서 규칙만 불러 끝까지 풀리는지 검사할 수 있다.
const Play = (() => {
  if (typeof document === "undefined") return null;
  const game = JSON.parse(document.getElementById("game").textContent);
  const screen = document.getElementById("screen");
  const out = screen.getContext("2d");
  const page = document.createElement("canvas");
  page.width = game.w; page.height = game.h;
  let ctx = page.getContext("2d");
  const atlas = new Image(), glyphs = new Image();

  // 화면 ------------------------------------------------------------------
  let turn = 0, shown = 0;  // 화면이 따라 돌 때의 각도(90도 단위)
  function fit() {
    const dpr = window.devicePixelRatio || 1, side = Math.round(turn) % 2 !== 0;
    const [w, h] = side ? [game.h, game.w] : [game.w, game.h];
    const room = Math.min(innerWidth * dpr / w, innerHeight * dpr / h);
    const scale = room >= 1 ? Math.floor(room) : room;
    screen.width = game.w * Math.max(1, Math.floor(scale)); screen.height = game.h * Math.max(1, Math.floor(scale));
    screen.style.width = game.w * scale / dpr + "px"; screen.style.height = game.h * scale / dpr + "px";
  }
  addEventListener("resize", fit);
  function face(quarter) {  // 화면을 quarter * 90도로 돌려 세운다. 가까운 쪽으로 돈다
    if (quarter === turn) return;
    turn = quarter; fit();
  }

  // 그림 ------------------------------------------------------------------
  const sheet = name => { const s = game.sheets[name]; if (!s) throw new Error("없는 그림: " + name); return s; };
  function draw(name, k, x, y, flip) {
    const f = sheet(name).frames, [sx, sy, w, h, dx, dy] = f[((k | 0) % f.length + f.length) % f.length];
    x = Math.round(x); y = Math.round(y);
    if (!flip) { ctx.drawImage(atlas, sx, sy, w, h, x + dx, y + dy, w, h); return; }
    ctx.save(); ctx.translate(x, y); ctx.scale(-1, 1); ctx.drawImage(atlas, sx, sy, w, h, dx, dy, w, h); ctx.restore();
  }
  function frame(name, x, y, w, h, e = 6) {  // 모서리 e도트는 그대로 두고 가운데만 늘인 창. 그림 하나로 어떤 크기든 만든다
    const [sx, sy, sw, sh] = sheet(name).frames[0]; x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h);
    for (const [ax, aw, bx, bw] of [[0, e, 0, e], [e, sw - 2 * e, e, w - 2 * e], [sw - e, e, w - e, e]])
      for (const [ay, ah, by, bh] of [[0, e, 0, e], [e, sh - 2 * e, e, h - 2 * e], [sh - e, e, h - e, e]]) ctx.drawImage(atlas, sx + ax, sy + ay, aw, ah, x + bx, y + by, bw, bh);
  }
  const has = name => name in game.sheets;
  const count = name => sheet(name).frames.length;
  const inks = new Map();
  function ink(color) {  // 글자 띠를 그 색으로 물들여 둔다
    if (inks.has(color)) return inks.get(color);
    const c = document.createElement("canvas"), F = game.font;
    c.width = F.wide; c.height = F.high;
    const g = c.getContext("2d");
    g.drawImage(glyphs, 0, 0);
    g.globalCompositeOperation = "source-in"; g.fillStyle = color; g.fillRect(0, 0, F.wide, F.high);
    inks.set(color, c); return c;
  }
  const cell = c => game.font.at[c.toUpperCase()] || [0, 3];
  const wide = text => [...text].reduce((n, c) => n + cell(c)[1] + 1, 0) - 1;
  function write(text, x, y, color, align = 0) {  // align 0 왼쪽, 0.5 가운데, 1 오른쪽
    const strip = ink(color);
    for (const line of String(text).split("\n")) {
      let at = Math.round(x - wide(line) * align);
      for (const c of line) {
        const [sx, w] = cell(c);
        if (c !== " " && game.font.at[c.toUpperCase()]) ctx.drawImage(strip, sx, 0, w, game.font.high, at, Math.round(y), w, game.font.high);
        at += w + 1;
      }
      y += game.font.high + 3;
    }
  }

  // 소리 ------------------------------------------------------------------
  let audio = null, mute = false, music = null, wanted = null;
  const sounds = {};
  async function wake() {
    if (audio) { if (audio.state === "suspended") audio.resume(); return; }
    const Make = window.AudioContext || window.webkitAudioContext;
    if (!Make) return;
    audio = new Make();
    await Promise.all(Object.entries(game.sounds).map(async ([name, s]) => {
      const raw = Uint8Array.from(atob(s.wav), c => c.charCodeAt(0));
      sounds[name] = await audio.decodeAudioData(raw.buffer);
    }));
    if (wanted) tune(wanted);
  }
  function play(name, rate = 1, loud = 1) {
    if (!audio || mute || !sounds[name]) return null;
    const node = audio.createBufferSource(), gain = audio.createGain();
    node.buffer = sounds[name]; node.playbackRate.value = rate; node.loop = !!game.sounds[name].loop; gain.gain.value = loud;
    node.connect(gain).connect(audio.destination); node.start();
    return { node, gain };
  }
  function tune(name) {
    wanted = name;
    if (music) { try { music.node.stop(); } catch (e) { /* 이미 멎었다 */ } music = null; }
    if (name) music = play(name, 1, 0.55);
  }

  // 말 --------------------------------------------------------------------
  let lang = (navigator.language || "ko").startsWith("ko") ? "ko" : "en";
  try { lang = localStorage.getItem("dotwright.lang") || lang; } catch (e) { /* 저장소를 못 쓰는 곳 */ }
  const say = key => { const w = game.words[key]; return w === undefined ? key : typeof w === "string" ? w : w[lang]; };
  function swap() { lang = lang === "ko" ? "en" : "ko"; try { localStorage.setItem("dotwright.lang", lang); } catch (e) { /* 저장소를 못 쓰는 곳 */ } }

  // 손 --------------------------------------------------------------------
  const held = new Set(), fresh = new Set();
  const NAMES = { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right", KeyW: "up", KeyS: "down", KeyA: "left", KeyD: "right",
    Space: "act", Enter: "act", KeyZ: "act", KeyX: "back", Backspace: "back", Escape: "back", KeyM: "mute", KeyL: "lang", KeyT: "turn", KeyR: "again" };
  const press = key => { if (!held.has(key)) fresh.add(key); held.add(key); wake(); };
  addEventListener("keydown", e => { const key = NAMES[e.code]; if (!key || e.metaKey || e.ctrlKey) return; e.preventDefault(); if (!e.repeat) press(key); });
  addEventListener("keyup", e => { const key = NAMES[e.code]; if (key) held.delete(key); });
  addEventListener("blur", () => held.clear());
  let down = null, spot = null;  // 짧게 누르면 tap, 끌면 그쪽 방향. spot은 누른 자리의 도트
  const place = e => { const b = screen.getBoundingClientRect(); return { x: Math.floor((e.clientX - b.left) / b.width * game.w), y: Math.floor((e.clientY - b.top) / b.height * game.h) }; };
  screen.parentNode.addEventListener("pointerdown", e => { spot = place(e); down = { x: e.clientX, y: e.clientY, key: null }; held.add("touch"); fresh.add("touch"); wake(); });
  addEventListener("pointermove", e => {
    if (!down) return;
    const dx = e.clientX - down.x, dy = e.clientY - down.y;
    if (Math.hypot(dx, dy) < 22) return;
    const key = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : dy > 0 ? "down" : "up";
    if (key !== down.key) { if (down.key) held.delete(down.key); down.key = key; press(key); }
  });
  const lift = () => { if (!down) return; if (down.key) held.delete(down.key); else fresh.add("tap"); held.delete("touch"); down = null; };
  addEventListener("pointerup", lift); addEventListener("pointercancel", lift);

  // 걸음 ------------------------------------------------------------------
  const STEP = 1 / 60;
  function start(scene) {  // scene: {step(손), show(ctx)}
    let last = 0, owed = 0;
    const hand = { held: k => held.has(k), hit: k => fresh.has(k), get at() { return spot; } };
    const once = () => {
      if (fresh.has("mute")) { mute = !mute; if (mute) { const w = wanted; tune(null); wanted = w; } else tune(wanted); }
      if (fresh.has("lang")) swap();
      scene.step(hand); fresh.clear();
    };
    const paint = () => {
      ctx.setTransform(1, 0, 0, 1, 0, 0); scene.show(ctx);
      out.imageSmoothingEnabled = false; out.drawImage(page, 0, 0, screen.width, screen.height);
      shown += (turn - shown) * 0.22; if (Math.abs(turn - shown) < 0.004) shown = turn;
      screen.style.transform = shown ? `rotate(${shown * 90}deg)` : "";
    };
    const frame = now => {
      owed = Math.min(owed + (now - last) / 1000, 0.1); last = now;
      while (owed >= STEP) { once(); owed -= STEP; }
      paint(); requestAnimationFrame(frame);
    };
    const go = () => { fit(); ctx.imageSmoothingEnabled = false; window.game = { scene, press, release: k => held.delete(k), once, paint, page }; requestAnimationFrame(now => { last = now; frame(now); }); screen.focus(); };
    const load = (image, data) => new Promise(done => { image.onload = done; image.src = "data:image/png;base64," + data; });
    Promise.all([load(atlas, game.atlas), load(glyphs, game.font.png)]).then(go);
  }
  return { swap, frame, has, w: game.w, h: game.h, data: game.data, draw, count, write, wide, play, tune, say, start, face, get lang() { return lang; }, get turn() { return turn; }, ctx: () => ctx };
})();
