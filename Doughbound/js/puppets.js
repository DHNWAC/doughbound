'use strict';
/* The people in the kitchen, as jointed clay puppets. Nothing here is a picture: every pose is a set of aims that springs
   chase, so nobody ever snaps from one position to another. js/world.js sets the aims; js/stage.js draws what comes out. */
const Puppets = (stage) => {
  const { M, mats } = Stage, { sin, cos, PI, hypot, min, max, abs } = Math;
  const GM = stage.unpack(GINOMESH), FM = stage.unpack(FOLKMESH), GI = GINOMESH.info, FI = FOLKMESH.info;
  const clamp = (x, a = 0, b = 1) => min(b, max(a, x)), mix = (a, b, k) => a + (b - a) * k, ease = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], sub = (a, b) => add(a, b, -1), len = (a) => hypot(...a), unit = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const rgb = (h, a = 1) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).concat(a), lin = (h, a = 1) => [...rgb(h).slice(0, 3).map((x) => x ** 2.2), a];

  /* ---------- springs ---------- */
  class Springs {
    constructor(table) { this.v = {}; this.d = {}; this.to = {}; this.a = {}; this.k = table; this.quick = 1; for (const [n, [x]] of Object.entries(table)) { this.v[n] = this.to[n] = this.a[n] = x; this.d[n] = 0; } }
    /* the aim itself glides, so every move eases in as well as out */
    run(dt) { for (const n in this.k) { const [, f, z] = this.k[n], w = f * 2 * PI, a = (this.a[n] += (this.to[n] - this.a[n]) * min(1, dt * w * 0.42 * this.quick)); this.d[n] += (w * w * (a - this.v[n]) - 2 * z * w * this.d[n]) * dt; this.v[n] += this.d[n] * dt; } }
    snap() { for (const n in this.k) { this.v[n] = this.a[n] = this.to[n]; this.d[n] = 0; } }
  }
  const FACE = { browUp: [0, 5, 0.6], browTilt: [0, 5, 0.6], open: [1, 9, 0.8], joy: [0, 5, 0.9], lookX: [0, 6, 0.9], lookZ: [0, 6, 0.9], mw: [0.13, 5, 0.65], mo: [0.02, 5.5, 0.6], mc: [0.5, 5, 0.65], teeth: [0, 5, 1], blush: [0.35, 1.5, 1], stache: [0, 4, 0.4] };
  const MOODS = {
    calm: { browUp: 0, browTilt: 0.05, open: 1, joy: 0, mw: 0.12, mo: 0.03, mc: 0.55, teeth: 0, blush: 0.35, stache: 0 },
    happy: { browUp: 0.03, browTilt: 0.12, open: 1, joy: 0, mw: 0.15, mo: 0.5, mc: 0.9, teeth: 0, blush: 0.6, stache: 0.05 },
    joy: { browUp: 0.07, browTilt: 0.15, open: 1, joy: 1, mw: 0.17, mo: 0.95, mc: 0.9, teeth: 0, blush: 1, stache: 0.1 },
    proud: { browUp: 0.06, browTilt: 0.05, open: 1, joy: 1, mw: 0.17, mo: 0.35, mc: 1.1, teeth: 0.9, blush: 1, stache: 0.12 },
    tender: { browUp: 0.05, browTilt: 0.42, open: 1, joy: 1, mw: 0.12, mo: 0.03, mc: 1, teeth: 0, blush: 1, stache: 0.04 },
    effort: { browUp: -0.055, browTilt: -0.42, open: 0.6, joy: 0, mw: 0.155, mo: 0.42, mc: -0.35, teeth: 1, blush: 0.9, stache: -0.08 },
    focus: { browUp: -0.02, browTilt: -0.14, open: 0.8, joy: 0, mw: 0.075, mo: 0.16, mc: 0.4, teeth: 0, blush: 0.4, stache: 0 },
    wow: { browUp: 0.11, browTilt: 0.12, open: 1.2, joy: 0, mw: 0.085, mo: 1.15, mc: 0.1, teeth: 0, blush: 0.5, stache: 0.06 },
    worry: { browUp: 0.05, browTilt: 0.45, open: 1.06, joy: 0, mw: 0.1, mo: 0.12, mc: -0.6, teeth: 0, blush: 0.3, stache: -0.04 },
    phew: { browUp: 0.05, browTilt: 0.36, open: 0.06, joy: 0, mw: 0.075, mo: 0.6, mc: 0, teeth: 0, blush: 0.9, stache: 0.03 },
    sniff: { browUp: 0.08, browTilt: 0.2, open: 0.05, joy: 0, mw: 0.11, mo: 0.02, mc: 0.95, teeth: 0, blush: 0.7, stache: 0.14 },
    dream: { browUp: 0.04, browTilt: 0.28, open: 0.72, joy: 0, mw: 0.1, mo: 0.03, mc: 0.7, teeth: 0, blush: 0.5, stache: 0 },
  };

  /* what the clay shader does to a body, done here too so arms and hands stay joined on */
  function bend(b, p) {
    const w = ease(0.9, 1.5, p[2]), [nod, tilt, yaw, jig] = b.head;
    let q = M.at(M.all(M.move(0, 0, 1.1), M.rz(yaw * w), M.ry(tilt * w), M.rx(nod * w), M.move(0, 0, -1.1)), p);
    const j = 1 + jig * Math.exp(-(((q[2] - 0.62) / 0.42) ** 2));
    q = [q[0] * j * b.sq[0], q[1] * j * b.sq[1], q[2] * b.sq[2]];
    const l = (clamp(q[2], 0, 3) / 1.7) ** 1.7;
    return [q[0] + b.lean[0] * l, q[1] + b.lean[1] * l, q[2]];
  }

  /* ---------- soft shapes made on the spot ---------- */
  const paint = (g, i, c, ao = 1, x = 0) => { const k = i * 5; g.col[k] = c[0] * 255; g.col[k + 1] = c[1] * 255; g.col[k + 2] = c[2] * 255; g.col[k + 3] = ao * 255; g.col[k + 4] = x * 255; };
  const put = (g, i, p) => { g.pos[i * 3] = p[0]; g.pos[i * 3 + 1] = p[1]; g.pos[i * 3 + 2] = p[2]; };
  const spline = (P, t) => { const n = P.length - 1, x = clamp(t) * n, i = min(n - 1, Math.floor(x)), f = x - i, a = P[max(0, i - 1)], b = P[i], c = P[i + 1], d = P[min(n, i + 2)]; return b.map((_, k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * f + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * f * f + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * f * f * f)); };
  /* a tube along points; the fourth number of each point is how thick it is there */
  function tube(g, P, colour, shade = () => 1) {
    let side = null;
    for (let i = 0; i < g.nu; i++) {
      const t = i / (g.nu - 1), p = spline(P, t), d = unit(sub(spline(P, min(1, t + 0.02)), spline(P, max(0, t - 0.02))));
      side = side ? unit(sub(side, d.map((x) => x * dot(side, d)))) : unit(cross(d, abs(d[2]) > 0.9 ? [0, 1, 0] : [0, 0, 1]));
      const up = cross(d, side), cap = min(1, Math.sqrt(max(0, 1 - (1 - min(1, min(i, g.nu - 1 - i) / 1.6)) ** 2)) + 0.02);
      for (let j = 0; j < g.nv; j++) { const a = (j / g.nv) * 2 * PI, r = max(0.004, p[3]) * cap, k = i * g.nv + j; put(g, k, add(add(p, side, cos(a) * r), up, sin(a) * r)); paint(g, k, colour, shade(t)); }
    }
    g.done(true);
  }
  function lathe(prof, nv, colour, edge, g = stage.grid(prof.length, nv, true)) { prof.forEach(([r, z, c], i) => { for (let j = 0; j < nv; j++) { const a = -(j / nv) * 2 * PI, R = r * (edge ? edge[j] : 1); put(g, i * nv + j, [cos(a) * R, sin(a) * R, z]); paint(g, i * nv + j, c || colour); } }); g.done(true); return g; }
  const CRUST = [[0.001, 0.012], [0.4, 0.012], [0.7, 0.014], [0.8, 0.03], [0.87, 0.075], [0.93, 0.1], [0.98, 0.075], [1, 0.03], [0.97, -0.02], [0.8, -0.03], [0.001, -0.03]], DOUGH = rgb('#F3DAAA'), PIE = lathe(CRUST, 40, DOUGH), SLICE = lathe(CRUST, 72, DOUGH), shape = (edge) => lathe(CRUST, 72, DOUGH, edge, SLICE);
  const BALL = stage.grid(15, 24, true);
  /* a ball of dough, pressed where the hands are */
  function ball(r, flat, press) {
    for (let i = 0; i < 15; i++) for (let j = 0; j < 24; j++) {
      const a = (i / 14) * PI, b = (j / 24) * 2 * PI, s = sin(a); let p = [s * cos(b), s * sin(b), -cos(a)];
      const wide = 1 / Math.sqrt(flat), lump = 1 + 0.035 * sin(b * 3 + 1) * s + 0.03 * sin(b * 2 - a * 3);
      p = [p[0] * r * wide * lump, p[1] * r * wide * lump, (p[2] + 0.86) * r * flat * lump];
      for (const h of press) { const dx = p[0] - h[0], dy = p[1] - h[1], k = Math.exp(-(dx * dx + dy * dy) / 0.035); p[2] = max(p[2] - k * h[2] * (p[2] > 0.05 ? 1 : 0), min(p[2], 0.05)); }
      if (p[2] < 0) p[2] = 0;
      put(BALL, i * 24 + j, p); paint(BALL, i * 24 + j, DOUGH, 0.6 + 0.4 * clamp(p[2] / (r * 0.7)));
    }
    BALL.done(true); return BALL;
  }

  function mouth(g, at, curve, f, size = 1) {
    const dark = rgb('#4A1512'), red = rgb('#C9483C'), white = rgb('#FFF6E6'), W = f.mw * size, O = max(0.012, 0.15 * f.mo * size), nv = g.nv;
    for (let i = 0; i < g.nu; i++) for (let j = 0; j < nv; j++) {
      const s = (i / (g.nu - 1)) * 2 - 1, t = j / (nv - 1), x = s * W, round = Math.sqrt(max(0, 1 - s * s)), mid = f.mc * W * 0.42 * (s * s - 0.5);
      const top = mid + O * 0.32 * round + 0.014 * size * round, low = mid - O * 0.75 * round - 0.014 * size * round, z = mix(top, low, t);
      put(g, i * nv + j, [at[0] + x, at[1] + curve * x * x - 0.012 - 0.018 * sin(t * PI) * round, at[2] + z]);
      const tongue = ease(0.62, 0.8, t) * ease(0.75, 0.45, abs(s)) * clamp(f.mo * 2.2 - 0.5), tooth = f.teeth * (t < 0.55 && t > 0.08 ? 1 : 0) * clamp(f.mo * 5) * (abs(s) < 0.86 ? 1 : 0);
      paint(g, i * nv + j, dark.map((c, k) => mix(mix(c, red[k], tongue), white[k], tooth)), 1);
    }
    g.done(true);
  }

  /* shoulder to wrist with an elbow that bends the way elbows do */
  function arm(g, S, T, side, radii, colour, end) {
    const d = sub(T, S), l = max(0.05, len(d)), L = max(0.62, l / 1.93), n = unit(d), pole = [side * 0.75, 0.3, -0.62];
    const out = unit(sub(pole, n.map((x) => x * dot(pole, n)))), E = add(add(S, d, 0.5), out, Math.sqrt(max(0, L * L - (l * l) / 4)) * 0.85), f = unit(sub(T, E));
    const thin = clamp(1.24 / l, 0.78, 1), r = radii.map((x) => x * thin);
    const P = [[...add(S, unit(sub(E, S)), -0.16), r[0]], [...S, r[1]], [...E, r[2]], [...add(T, f, -0.12), r[3]], [...T, r[4]]];
    if (end) P.push([...add(T, f, 0.1), end], [...add(T, f, 0.2), end * 0.9]);
    tube(g, P, colour, (t) => 0.62 + 0.38 * ease(0.02, 0.3, t));
    return f;
  }
  const armGrid = () => stage.grid(20, 12, true), mouthGrid = () => stage.grid(17, 7, false);

  /* eyes, brows, mouth for anybody */
  function blinker() {
    let next = 1.5, at = 9;
    return (dt) => { next -= dt; at += dt; if (next < 0) { at = 0; next = Math.random() < 0.18 ? 0.28 : 1.8 + Math.random() * 3.4; } return at < 0.16 ? abs(at / 0.08 - 1) : 1; };
  }
  const about = (c, ...m) => M.all(M.move(...c), ...m, M.move(-c[0], -c[1], -c[2]));

  /* ---------- Gino ---------- */
  const GS = 0.9, REST = { L: [0.98, -0.42, 0.72], R: [-0.98, -0.42, 0.72] };
  function gino() {
    const table = { ...FACE, fwd: [0, 2.6, 0.55], side: [0, 2.4, 0.5], nod: [0, 3.2, 0.6], tilt: [0, 3, 0.55], yaw: [0, 3, 0.7], sq: [1, 3.4, 0.42], jig: [0, 3.2, 0.25], hatX: [0, 2.6, 0.28], hatY: [0, 2.6, 0.28], turn: [0, 2.1, 0.78], step: [0, 4, 0.9], up: [0, 6, 0.8] };
    for (const h of 'LR') { REST[h].forEach((x, i) => { table[h + 'xyz'[i]] = [x, 5.2, 0.72]; }); table[h + 'roll'] = [0, 4, 0.7]; for (const [i, c] of ['x', 'y', 'z'].entries()) table[h + 'd' + c] = [[0, -1, -0.4][i], 5, 0.8]; table[h + 'aim'] = [0, 5, 0.9]; }
    const s = new Springs(table), v = s.v, to = s.to, G = { s, v, to, x: 0, y: 0, base: 0, hop: 0, vh: 0, sweat: 0, walked: 0, speed: 0, breath: 1 };
    const armL = armGrid(), armR = armGrid(), lips = mouthGrid(), blink = blinker(); let lid = 1, phase = 0, wasTurn = 0, wasV = [0, 0], wasX = [0, 0], glance = 0, glanceX = 0, glanceZ = 0, clock = 0;
    G.mood = (n, k = 1) => { const m = MOODS[n]; for (const a in m) to[a] = mix(MOODS.calm[a], m[a], k); G.feeling = n; };
    G.hand = (h, p, o = {}) => { 'xyz'.split('').forEach((c, i) => { to[h + c] = p[i]; if (o.d) to[h + 'd' + c] = o.d[i]; }); to[h + 'aim'] = o.d ? 1 : 0; to[h + 'roll'] = o.roll || 0; };
    G.relax = () => { G.hand('L', REST.L); G.hand('R', REST.R); to.fwd = to.side = to.nod = to.tilt = to.yaw = to.lookX = to.lookZ = to.up = 0; to.sq = 1; };
    G.face = (a) => { let d = a - to.turn; d -= Math.round(d / (2 * PI)) * 2 * PI; to.turn += d; };
    G.facing = () => { const d = to.turn - v.turn; return abs(d) < 0.12 && abs(s.d.turn) < 0.6; };
    G.jump = (p = 2.6) => { if (G.hop <= 0.001) { G.vh = p; s.d.sq += p * 0.9; } };
    G.root = () => M.all(M.move(G.x, G.y, G.base + G.hop + v.up * 0.1), M.rz(v.turn), M.size(GS));
    G.local = (p) => { const c = cos(-v.turn), n = sin(-v.turn), x = (p[0] - G.x) / GS, y = (p[1] - G.y) / GS; return [x * c - y * n, x * n + y * c, (p[2] - G.hop - G.base) / GS]; };
    G.world = (p) => M.at(G.root(), p);
    G.shape = () => { const q = clamp(v.sq, 0.72, 1.25) * (1 + 0.010 * sin(clock * 2.3)), w = 1 / Math.sqrt(q), swing = v.step; return { sq: [w, w, q], lean: [v.side + swing * 0.075 * sin(phase * 2 * PI), -v.fwd - swing * 0.05], head: [v.nod, v.tilt - swing * 0.05 * sin(phase * 2 * PI), v.yaw, v.jig + 0.008 * sin(clock * 2.3)] }; };
    G.wrist = (h) => [v[h + 'x'], v[h + 'y'], v[h + 'z']];
    G.run = (dt) => {
      clock += dt;
      const vx = (G.x - wasX[0]) / dt, vy = (G.y - wasX[1]) / dt; wasX = [G.x, G.y]; G.speed = hypot(vx, vy);
      const turned = v.turn - wasTurn; wasTurn = v.turn; const go = G.speed * dt + abs(turned) * 0.24; G.walked += go; phase = (phase + go / 0.86) % 1;
      to.step = clamp(G.speed / 1.5 + abs(s.d.turn) * 0.14);
      /* the hat, belly and moustache are always a little late */
      const c = cos(-v.turn), n = sin(-v.turn), ax = clamp((vx - wasV[0]) / dt, -14, 14), ay = clamp((vy - wasV[1]) / dt, -14, 14); wasV = [vx, vy];
      to.hatX = clamp(-(ax * n + ay * c) * 0.020 - s.d.nod * 0.03 + s.d.fwd * 0.05, -0.3, 0.3); to.hatY = clamp(-(ax * c - ay * n) * 0.020 - s.d.side * 0.10 - s.d.tilt * 0.04, -0.3, 0.3);
      G.vh -= 11 * dt; G.hop += G.vh * dt; if (G.hop <= 0) { if (G.vh < -1) { s.d.sq += G.vh * 1.1; s.d.jig += -G.vh * 0.25; } G.hop = 0; G.vh = 0; }
      glance -= dt; if (glance < 0) { glance = 0.7 + Math.random() * 2.2; glanceX = Math.random() < 0.45 ? 0 : (Math.random() - 0.5) * 0.035; glanceZ = (Math.random() - 0.5) * 0.014; }
      lid = blink(dt); s.run(dt);
    };
    G.draw = (out, glow = 0) => {
      const b = G.shape(), root = G.root(), it = (mesh, pre, mat, o) => out.push({ mesh, pre, world: root, body: b, mat, ...o }), swing = v.step, walkBob = swing * 0.03 * abs(sin(phase * 2 * PI));
      root[14] += walkBob;
      it(GM.body, null, mats.dough, { blush: v.blush });
      it(GM.apron, null, mats.cloth); it(GM.straps, null, mats.cloth); it(GM.brass, null, mats.metal); it(GM.scarf, null, mats.cloth);
      it(GM.nose, about(GI.nose, M.size(1 + 0.1 * max(0, v.stache) * abs(sin(clock * 18)) * (G.feeling === 'sniff' ? 1 : 0.1))), mats.dough);
      it(GM.hat, M.all(M.move(0, 0, 1.93), M.rx(0.07 + v.hatX), M.ry(-0.12 + v.hatY)), mats.cloth);
      const lx = v.lookX + glanceX, lz = v.lookZ + glanceZ, open = max(0.05, v.open * mix(lid, 1, v.joy)), arcs = v.joy > 0.5;
      for (const h of 'RL') {
        const e = GI['eye' + h], sx = h === 'R' ? -1 : 1, br = GI['brow' + h];
        if (arcs) it(GM['arc' + h], about(e, M.move(0, 0, 0.01), M.size(1, 1, clamp((v.joy - 0.5) * 3, 0.3, 1.1))), mats.eye);
        else if (open < 0.16) it(GM['shut' + h], null, mats.eye);
        else { const m = about(e, M.move(lx, abs(lx) * 0.25, lz), M.size(v.open > 1 ? 1 + (v.open - 1) * 0.5 : 1, 1, open * (1 - clamp(v.joy * 1.7)))); it(GM['eye' + h], m, mats.eye); if (open > 0.5) it(GM['glint' + h], M.mul(M.move(lx * 0.3, 0, lz * 0.3), m), mats.eye, { glow: 1.1 }); }
        it(GM['brow' + h], about(br, M.move(sx * -0.02 * max(0, -v.browTilt), -0.006, v.browUp - (1 - min(1, v.open)) * 0.03), M.ry(sx * v.browTilt)), mats.fur);
        it(GM['stache' + h], about(GI['stache' + h], M.move(0, 0, v.stache * 0.12), M.ry(-sx * (v.stache * 0.9 + 0.03 * sin(clock * 3)))), mats.fur);
      }
      mouth(lips, GI.mouth, GI.bend, v); it(lips, null, [0.2, 0.5, 0.2, 0]);
      const feet = (h, sx) => { const p = (phase + (h === 'R' ? 0.5 : 0)) % 1, S = 0.62, y = p < 0.6 ? -S / 2 + (S * p) / 0.6 : S / 2 - S * ease(0.6, 1, p), lift = p < 0.6 ? 0 : sin(((p - 0.6) / 0.4) * PI); out.push({ mesh: GM['shoe' + h], pre: null, world: M.all(root, M.move(sx * 0.4, -0.42 + y * swing, -walkBob / GS + lift * 0.17 * swing), M.rx(-lift * 0.35 * swing)), mat: mats.glaze }); };
      feet('L', 1); feet('R', -1);
      G.palm = {};
      for (const h of 'LR') {
        const sx = h === 'L' ? 1 : -1, sw = swing * (G.busy ? 0.15 : 1) * sin(phase * 2 * PI) * sx, S = bend(b, [sx * 0.74, -0.06, 1.0]), T = [v[h + 'x'] - sx * 0.05 * abs(sw), v[h + 'y'] + sw * 0.42 , v[h + 'z'] + abs(sw) * 0.1], g = h === 'L' ? armL : armR;
        const f = arm(g, S, T, sx, [0.17, 0.185, 0.15, 0.115, 0.13], DOUGH), k = clamp(v[h + 'aim']), d = unit(add(f.map((x) => x * (1 - k)), [v[h + 'dx'], v[h + 'dy'], v[h + 'dz']], k));
        out.push({ mesh: g, pre: null, world: root, mat: mats.dough });
        let up = cross(cross(d, abs(d[2]) > 0.93 ? [0, 1, 0] : [0, 0, 1]), d); up = unit(up); const y = cross(up, d);
        const m = M.all(M.axes(d, y, up, T), M.rx(v[h + 'roll'])); out.push({ mesh: GM['mitt' + h], pre: null, world: M.mul(root, m), mat: mats.dough });
        G.palm[h] = M.at(M.mul(root, m), [0.12, 0, 0]);
      }
      G.brow = M.at(root, bend(b, [-0.4, -0.55, 1.75])); G.lips = M.at(root, bend(b, add(GI.mouth, [0, -0.15, 0]))); G.head = M.at(root, bend(b, [0, 0, 2.3]));
    };
    G.settle = () => { s.snap(); wasX = [G.x, G.y]; wasTurn = v.turn; };
    return G;
  }

  /* ---------- the neighbours, at the window ---------- */
  const FS = 0.86, FY = 0.75, FV = 1.44, FD = 40.3, STAND = [FY, FV, FD, 1];
  const BROLLY = { tomato: '#2F7D6B', mushroom: '#C2452F', olive: '#D9A441', garlic: '#6A4C93', chilli: '#2D5DA8', lemon: '#C2452F', aubergine: '#E0A43A' };
  function neighbour(name) {
    const I = FI[name], skin = rgb(I.skin), s = new Springs({ ...FACE, fwd: [0, 2.2, 0.5], side: [0, 2, 0.45], nod: [0, 3, 0.6], tilt: [0, 2.6, 0.5], yaw: [0, 3, 0.75], sq: [1, 3.2, 0.35], turn: [0, 2.2, 0.8], shades: [0, 2.6, 0.5], fold: [0, 1.8, 0.7],
      Lx: [I.reach, 4.5, 0.65], Ly: [-0.45, 4.5, 0.65], Lz: [0.6, 4.5, 0.65], Rx: [-I.reach, 4.5, 0.65], Ry: [-0.45, 4.5, 0.65], Rz: [0.6, 4.5, 0.65] });
    const v = s.v, to = s.to, N = { name, s, v, to, x: 0, hop: 0, vh: 0, umbrella: true }, aL = armGrid(), aR = armGrid(), lips = mouthGrid(), lids = [stage.grid(9, 7, true), stage.grid(9, 7, true)], brows = [stage.grid(9, 7, true), stage.grid(9, 7, true)], blink = blinker(); let lid = 1, clock = Math.random() * 9, last = null, phase = 0, step = 0;
    N.mood = (n) => { Object.assign(to, MOODS[n]); N.feeling = n; };
    N.hand = (h, p) => { [to[h + 'x'], to[h + 'y'], to[h + 'z']] = p; };
    N.relax = () => { N.hand('L', [I.reach, -0.45, 0.6]); N.hand('R', [-I.reach, -0.45, 0.6]); to.fwd = to.side = to.nod = to.tilt = to.yaw = 0; };
    N.jump = (p = 2) => { if (N.hop <= 0.001) { N.vh = p; s.d.sq += p * 0.8; } };
    N.root = () => M.all(M.move(N.x, FY, N.hop + step * 0.05 * abs(sin(phase * 2 * PI))), M.rz(v.turn), M.size(FS));
    N.screen = (p) => { const q = M.at(N.root(), p); return [q[0], FV + (q[1] - FY) * sin(0.2443) + q[2] * cos(0.2443)]; };
    N.run = (dt) => { clock += dt; if (last === null) last = N.x; const go = abs(N.x - last); last = N.x; phase = (phase + go / 0.8) % 1; step = mix(step, clamp(go / dt / 1.2), min(1, dt * 8)); N.vh -= 11 * dt; N.hop += N.vh * dt; if (N.hop <= 0) { if (N.vh < -0.8) s.d.sq += N.vh * 1.2; N.hop = 0; N.vh = 0; } lid = blink(dt); s.run(dt); };
    N.draw = (out) => {
      const q = clamp(v.sq, 0.75, 1.25) * (1 + 0.012 * sin(clock * 2.6)), w = 1 / Math.sqrt(q), b = { sq: [w, w, q], lean: [v.side + step * 0.09 * sin(phase * 2 * PI), -v.fwd], head: [v.nod, v.tilt, v.yaw, 0] }, root = N.root();
      const it = (mesh, pre, mat, o) => out.push({ mesh, pre, world: root, body: b, mat, stand: STAND, ...o });
      it(FM[name], null, name === 'mushroom' || name === 'garlic' ? mats.dough : mats.glaze.with(2, 0.22));
      const cool = name === 'chilli' ? v.shades : 1, arcs = v.joy > 0.5, open = max(0.05, v.open * lid);
      if (name === 'chilli') { const c = I.eyes[0]; it(FM.chilli_shades, about([0, c[1], c[2]], M.move(0, 0.03 * cool, 0.27 * cool), M.rx(-0.5 * cool)), mats.eye); }
      I.eyes.forEach((e, i) => {
        const g = lids[i], sx = i ? 1 : -1, r = 0.078 * I.size;
        if (name !== 'chilli' || cool > 0.45) {
          if (arcs || open < 0.16) { const up = arcs ? 1 : -1, P = [-1, -0.5, 0, 0.5, 1].map((t) => [e[0] + t * 0.1, e[1] - 0.012 + 0.02 * t * t, e[2] + up * (0.04 - 0.062 * t * t), 0.024 * (1.15 - 0.6 * t * t)]); tube(g, P, rgb('#2A120E')); it(g, null, mats.eye); }
          else { const k = GI.eyeR, m = M.all(M.move(e[0] + v.lookX, e[1] - 0.005, e[2] + v.lookZ), M.size(1.02 * I.size, 1, open), M.move(-k[0], -k[1], -k[2])); it(GM.eyeR, m, mats.eye); if (open > 0.5) it(GM.glintR, m, mats.eye, { glow: 0.9 }); }
        }
        const B = I.brows[i], bt = sx * v.browTilt, P = [-1, -0.5, 0, 0.5, 1].map((t) => [B[0] + t * 0.1, B[1] - 0.01, B[2] + v.browUp + (name === 'chilli' ? 0.12 : 0) - t * 0.1 * Math.tan(bt) + 0.026 * (1 - t * t), 0.03 * (1.1 - 0.5 * t * t)]); tube(brows[i], P, rgb(I.brow)); it(brows[i], null, mats.fur);
      });
      mouth(lips, I.mouth, max(0.3, I.bend), v, 1.05); it(lips, null, [0.2, 0.5, 0.2, 0]);
      for (const h of 'LR') {
        const sx = h === 'L' ? 1 : -1, S = bend(b, [sx * (I.reach - 0.24), -0.1, 0.78]), g = h === 'L' ? aL : aR, T = [v[h + 'x'], v[h + 'y'], v[h + 'z']];
        arm(g, S, T, sx, [0.1, 0.11, 0.095, 0.085, 0.1], skin, 0.135); out.push({ mesh: g, pre: null, world: root, mat: mats.glaze.with(2, 0.15), stand: STAND });
      }
      if (N.umbrella) {
        const f = clamp(v.fold), h = [v.Rx, v.Ry - 0.12, v.Rz], r = mix(1.12, 0.2, f), tall = mix(0.4, 0.95, f), g = N.cover ??= stage.grid(9, 32, true), pole = N.pole ??= stage.grid(6, 8, true), c = rgb(BROLLY[name]), top = [h[0] + 0.18 * (1 - f), h[1] + 0.05, h[2] + mix(1.78, 0.55, f)];
        for (let i = 0; i < 9; i++) for (let j = 0; j < 32; j++) { const k = i / 8, a = (j / 32) * 2 * PI, rib = abs(cos(a * 4)), R = r * k * (1 - 0.07 * (1 - rib) * k); put(g, i * 32 + j, [top[0] + cos(a) * R, top[1] - sin(a) * R, top[2] - tall * k * k * (1 - 0.10 * (1 - rib))]); paint(g, i * 32 + j, c.map((x) => x * ((Math.floor(j / 4) % 2) ? 1 : 0.86)), 0.75 + 0.25 * rib); }
        g.done(true); tube(pole, [[...add(h, [-0.02, 0, -0.18]), 0.03], [...h, 0.028], [...mix3(h, top, 0.5), 0.024], [...top, 0.024]], rgb('#8A5A34'));
        out.push({ mesh: g, pre: null, world: root, mat: mats.glaze, stand: STAND }, { mesh: pole, pre: null, world: root, mat: mats.wood, stand: STAND });
        N.tip = top;
      }
    };
    return N;
  }
  const mix3 = (a, b, k) => a.map((x, i) => mix(x, b[i], k));

  /* ---------- the cat ---------- */
  function cat(at) {
    const s = new Springs({ awake: [0, 2, 0.7], purr: [0, 2, 1], hx: [0, 2, 0.6], hy: [0, 2, 0.6], tail: [0, 1.4, 0.4], ear: [0, 5, 0.3] }), eyes = [stage.grid(9, 7, true), stage.grid(9, 7, true)], I = FI.cat; let clock = 0, next = 3;
    return { s, at, run(dt) { clock += dt; next -= dt; if (next < 0) { next = 2 + Math.random() * 5; s.d.tail += 3 + Math.random() * 3; if (Math.random() < 0.5) s.d.ear += 3; } s.run(dt); },
      draw(out) {
        const v = s.v, k = 0.92, br = 1 + 0.022 * sin(clock * 1.7), root = M.all(M.move(...at), M.rz(0.15), M.size(k)), t = (mesh, m, mat = mats.fur, o) => out.push({ mesh, pre: null, world: M.mul(root, m), mat, ...o });
        t(FM.cat_body, M.size(1, 1, br)); t(FM.cat_tail, M.all(M.move(0.46, 0.16, 0.1), M.rz(v.tail * 0.25), M.rx(-abs(v.tail) * 0.12), M.move(-0.46, -0.16, -0.1)));
        const h = M.all(M.move(I.head[0], I.head[1], I.head[2] - 0.05 + v.awake * 0.17 + 0.01 * sin(clock * 1.7)), M.rz(-0.1 + v.hx), M.rx(0.22 - v.awake * 0.32 + v.hy), M.ry(0.16 - v.awake * 0.1 + v.ear * 0.08 + v.purr * 0.07 * sin(clock * 5))); t(FM.cat_head, h);
        I.eyes.forEach((e, i) => { const up = v.purr > 0.4 ? 1 : -1, open = v.awake > 0.6 && v.purr < 0.4; tube(eyes[i], [-1, -0.5, 0, 0.5, 1].map((q) => (open ? [e[0] + q * 0.03, e[1] - 0.012, e[2] + 0.01, 0.04 * (1 - q * q * 0.6)] : [e[0] + q * 0.052, e[1] - 0.012 + 0.012 * q * q, e[2] + up * (0.018 - 0.03 * q * q), 0.013])), rgb(open ? '#1C1210' : '#2A1A1C')); t(eyes[i], h, mats.eye); });
      } };
  }

  /* ---------- pizzas, dough and the peel ---------- */
  const pizza = (p, r, pie, o = {}) => ({ mesh: SLICE, pre: null, world: M.all(M.move(...p), o.turn || M.id(), M.size(r, r, o.thick ? r * o.thick : r)), mat: mats.pie, pie, ...o });
  return { gino, neighbour, cat, ball, pizza, shape, PIE, BALL, GM, GS, FS, STAND, MOODS, bend, tube, clamp, mix, mix3, ease, add, sub, unit, len, rgb, lin, FV, FY, FD };
};
