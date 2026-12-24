// "마네킹은 퇴근합니다"의 규칙. 화면도 소리도 모른다. 단추 하나로 종이의 네 변을 달린다.
// 자리는 변마다 (u, v)로 잰다. u는 달리는 쪽, v는 땅에서 뜬 높이다. 변이 바뀌면 u와 v가 자리를 바꾼다.
const Rules = (() => {
  const W = 180, H = 240, G = 16, B = 32;     // 화면, 땅의 두께, 모서리 비탈의 크기
  const SPAN = [W, H, W, H];                   // 바닥, 오른벽, 천장, 왼벽을 달릴 때 화면의 길이
  const LEAP = 245, PULL = 791;                // 뛰는 힘과 당기는 힘. 38도트까지 0.62초
  const LIVES = 4, REACH = 36;                 // 이만큼 앞에 상대가 있으면 뛰지 않고 찬다
  const BOX = { pin: [4, 7], pencils: [11, 9], eraser: [7, 15], yarn: [6, 12] };  // 절반 폭과 높이
  const FOE = { eraser: 26, yarn: 62 };        // 마주 오는 빠르기

  // 판 --------------------------------------------------------------------
  // 변 하나는 {long, put: [[종류, u, ...]], cave: [[처음, 끝]], line: [[u, 말]]}
  const arc = (u, n = 5) => Array.from({ length: n }, (_, k) => { const s = n === 1 ? 0 : k / (n - 1) * 2 - 1; return ["drop", u + s * 24, 16 + 32 * (1 - s * s)]; });
  const row = (u, n = 4, v = 14) => Array.from({ length: n }, (_, k) => ["drop", u + k * 13, v]);
  const STAGES = [
    { paper: 0, speed: 92, legs: [
      { long: 620, put: [...row(150), ["sign", 214], ["pin", 262], ...arc(262), ["pit", 372, 28], ...arc(386), ["pin", 498], ...arc(498)], line: [[120, "s1a"], [420, "s1b"]] },
      { long: 660, put: [...row(130, 5), ["pit", 270, 30], ...arc(285), ["pencils", 420], ...arc(420), ...row(520, 4)], line: [[120, "s1c"], [400, "s1d"]] },
      { long: 640, put: [["eraser", 260], ...row(300, 4), ["pin", 420], ...arc(420), ["pit", 510, 28]], line: [[110, "s1e"], [380, "s1f"]] },
      { long: 660, put: [["ring", 200], ["pencils", 320], ...arc(320), ["eraser", 480], ...row(500, 3)], line: [[130, "s1g"]] },
      { long: 560, put: [["pit", 170, 30], ...arc(185), ["pin", 300], ["pit", 390, 30], ...arc(405)], finish: 500 },
    ] },
    { paper: 1, speed: 98, legs: [
      { long: 640, put: [...row(130, 4), ["eraser", 270], ["pit", 340, 32], ...arc(356), ["pencils", 470], ...arc(470)], line: [[110, "s2a"], [390, "s2b"]] },
      { long: 760, put: [["pin", 200], ...arc(200), ["pit", 330, 30], ...arc(345), ["eraser", 480], ["pin", 590], ...arc(590)], cave: [[250, 640]], line: [[280, "s2c"], [490, "s2d"]] },
      { long: 660, put: [["ring", 190], ["ring", 262], ["pencils", 360], ...arc(360), ["pit", 480, 34], ...arc(497)], line: [[110, "s2e"]] },
      { long: 780, put: [["eraser", 210], ["eraser", 290], ["pit", 390, 32], ...arc(406), ["pencils", 520], ...arc(520), ...row(610, 5)], cave: [[330, 700]], line: [[130, "s2f"], [440, "s2g"]] },
      { long: 600, put: [["pin", 160], ["pit", 250, 32], ...arc(266), ["eraser", 400], ["pencils", 450]], finish: 540 },
    ] },
    { paper: 2, speed: 104, legs: [
      { long: 680, put: [["pit", 160, 32], ...arc(176), ["pit", 270, 32], ...arc(286), ["eraser", 420], ["pin", 520], ...arc(520)], line: [[110, "s3a"], [360, "s3b"]] },
      { long: 780, put: [["pencils", 200], ...arc(200), ["ring", 300], ["pit", 390, 34], ...arc(407), ["eraser", 540], ["pencils", 640]], cave: [[150, 330], [470, 700]], line: [[160, "s3c"]] },
      { long: 700, put: [["eraser", 190], ["pit", 260, 32], ["pin", 372], ...arc(372), ["eraser", 510], ["pit", 570, 30]], line: [[110, "s3d"], [390, "s3e"]] },
      { long: 780, put: [["ring", 170], ["pencils", 250], ["pit", 350, 34], ...arc(367), ["pencils", 470], ...arc(470), ["ring", 570], ...row(620, 4)], cave: [[90, 700]], line: [[130, "s3f"], [430, "s3g"]] },
      { long: 1180, cat: [150, 1010], put: [["yarn", 330], ["yarn", 440], ["pit", 470, 30], ["yarn", 640], ["yarn", 700], ["pin", 720], ["yarn", 900], ["pit", 890, 32], ["yarn", 1040]], line: [[110, "s3h"], [560, "s3i"]], finish: 1110 },
    ] },
  ];

  const side = leg => leg % 4;
  const span = leg => SPAN[side(leg)];
  function floor(s, u) {  // 비탈의 높이
    const leg = STAGES[s.stage].legs[s.leg], last = s.leg === STAGES[s.stage].legs.length - 1;
    const up = last ? 0 : u - (leg.long - G - B), down = s.leg ? G + B - u : 0;
    return Math.max(0, up, down);
  }
  const lean = (s, u) => { const leg = STAGES[s.stage].legs[s.leg], last = s.leg === STAGES[s.stage].legs.length - 1; return !last && u > leg.long - G - B ? 1 : s.leg && u < G + B ? -1 : 0; };
  const cam = (s, u = s.u) => Math.max(0, Math.min(STAGES[s.stage].legs[s.leg].long - span(s.leg), u - span(s.leg) * 0.3));
  const total = stage => STAGES[stage].legs.reduce((n, leg) => n + leg.put.filter(p => p[0] === "drop").length, 0);

  function begin(stage = 0) {
    const s = { stage, leg: 0, u: 40, v: 0, vy: 0, lives: LIVES, score: 0, drops: 0, all: 0, time: 0, state: "run", since: 0, safe: 0, kick: 0, want: 0, things: [], hits: 0, flew: 0, events: [] };
    s.all = total(stage); enter(s); return s;
  }
  function enter(s) {
    s.things = STAGES[s.stage].legs[s.leg].put.map(([kind, u, a]) => ({ kind, u, a, v: kind === "drop" ? a : 0, gone: false, out: null }));
    s.start = { u: s.u, score: s.score, drops: s.drops };
  }
  const say = (s, name, more) => s.events.push({ name, ...more });

  function hurt(s, why) {
    if (s.safe > 0) return;
    s.lives--; s.hits++; s.safe = 1.5; s.pain = 0.35; say(s, "hurt", { why });
    if (s.lives <= 0) { s.state = "over"; s.since = 0; }
  }
  const solid = (s, u) => !s.things.some(t => t.kind === "pit" && u > t.u + 3 && u < t.u + t.a - 3);
  const near = s => s.things.find(t => FOE[t.kind] && !t.gone && !t.out && t.u > s.u - 2 && t.u - s.u < REACH);

  // 1/60초. press는 이번 걸음에 단추를 눌렀는가
  function step(s, press, dt = 1 / 60) {
    s.events = []; s.time += dt; s.since += dt;
    if (s.state === "over") { if (press && s.since > 0.6) again(s); else if (s.since > 10.5) s.state = "gone"; return s; }
    if (s.state === "clear" || s.state === "gone") return s;
    const stage = STAGES[s.stage], leg = stage.legs[s.leg];
    s.safe = Math.max(0, s.safe - dt); s.kick = Math.max(0, s.kick - dt); s.pain = Math.max(0, (s.pain || 0) - dt);
    s.want = press ? 0.12 : Math.max(0, s.want - dt);

    if (s.state === "fall") {  // 구멍으로 빠지면 종이 밖으로 나갔다가 맞은편에서 떨어진다
      s.vy -= PULL * dt; s.v += s.vy * dt;
      if (s.v < -46) { s.state = "drop"; s.v = span(s.leg + 1) - G; s.vy = -120; s.u = s.hole + 15; say(s, "back"); }
      return moveFoes(s, dt), s;
    }
    if (s.state === "drop") {
      s.vy = Math.max(s.vy - PULL * 0.5 * dt, -330); s.v += s.vy * dt;
      if (s.v <= 0) { s.v = 0; s.vy = 0; s.state = "run"; s.safe = Math.max(s.safe, 1.1); say(s, "land"); }
      return moveFoes(s, dt), s;
    }

    const base = floor(s, s.u), ground = s.v <= base + 0.01, slope = lean(s, s.u);
    if (s.want > 0 && ground && !slope && s.kick <= 0) {
      s.want = 0;
      if (near(s)) { s.kick = 0.3; say(s, "kick"); }
      else { s.vy = LEAP; s.v += 0.02; say(s, "jump"); }
    }
    s.u += stage.speed * (slope ? 0.72 : 1) * dt;
    if (s.v > base + 0.01 || s.vy > 0) {
      s.vy -= PULL * dt; s.v += s.vy * dt;
      const under = floor(s, s.u);
      if (s.v <= under && s.vy < 0) {
        if (solid(s, s.u) || under > 0) { s.v = under; s.vy = 0; say(s, "land"); }
      }
    } else s.v = floor(s, s.u);
    if (s.v <= 0 && s.vy <= 0 && !solid(s, s.u) && !floor(s, s.u)) {
      const pit = s.things.find(t => t.kind === "pit" && s.u > t.u + 3 && s.u < t.u + t.a - 3);
      if (pit) { s.hole = pit.u + pit.a; s.safe = 0; hurt(s, "pit"); s.vy = -40; if (s.state !== "over") s.state = "fall"; return s; }
    }
    moveFoes(s, dt);

    for (const t of s.things) {
      if (t.gone || t.out) continue;
      const du = t.u - s.u;
      if (t.kind === "drop") { if (Math.abs(du) < 10 && Math.abs(t.v - (s.v + 14)) < 19) { t.gone = true; s.drops++; s.score += 10; say(s, "drop", { u: t.u, v: t.v }); } continue; }
      if (t.kind === "ring") { if (!t.done && du < 0) { t.done = true; if (s.v > 9 && s.v < 34) { s.score += 50; t.hit = s.time; say(s, "ring", { u: t.u, v: 30 }); } } continue; }
      const box = BOX[t.kind];
      if (!box) continue;
      if (FOE[t.kind] && s.kick > 0.05 && s.kick < 0.26 && du > -4 && du < 24 && s.v < 12) {
        t.out = { at: s.time, u: t.u, v: 6 }; s.score += 30; s.flew++; say(s, "hit", { u: t.u, v: 10, kind: t.kind }); continue;
      }
      if (Math.abs(du) < box[0] + 3 && s.v < box[1] - 1 && !(FOE[t.kind] && s.kick > 0)) hurt(s, t.kind);
      if (s.state === "over") return s;
    }

    if (leg.finish && s.u > leg.finish + 14 && !s.done) { s.done = true; say(s, "finish"); }
    if (leg.finish && s.u > leg.finish + 70) { s.state = "clear"; s.since = 0; return s; }
    if (!leg.finish && s.u >= leg.long - G - B / 2) {  // 모서리. u와 v가 자리를 바꾼다
      const u = s.u; s.u = G + s.v; s.v = leg.long - G - u; s.leg++; s.vy = Math.min(s.vy, 0);
      s.v = Math.max(s.v, floor(s, s.u)); enter(s); say(s, "corner");
    }
    return s;
  }
  function moveFoes(s, dt) {
    const edge = cam(s) + span(s.leg) + 12;
    for (const t of s.things) if (FOE[t.kind] && !t.gone && !t.out && t.u < edge) { t.awake = true; t.u -= FOE[t.kind] * dt; }
  }
  function again(s) {  // 이어 하기. 그 변의 처음부터, 점수는 없이
    Object.assign(s, { lives: LIVES, state: "run", since: 0, safe: 1.2, kick: 0, vy: 0, u: s.leg ? G + B + 2 : 40, v: 0, score: 0, drops: s.start.drops, pain: 0, done: false });
    enter(s); say(s, "again");
  }
  return { W, H, G, B, SPAN, STAGES, LIVES, FOE, begin, step, floor, lean, cam, side, span, total, near };
})();
if (typeof module !== "undefined") module.exports = Rules;
