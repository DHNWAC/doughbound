'use strict';
/* The living kitchen, on a rainy evening. Gino makes your pizzas from the same clay pieces the cards are built from, bakes them
   and passes them through the window to the neighbours. This file tells the story: who does what, and how they feel about it.
   js/puppets.js turns that into bodies, js/stage.js draws them by firelight, js/home.js lays the clickable room on top. */
const World = (() => {
  if (typeof WORLD === 'undefined' || typeof Stage === 'undefined' || !Stage) return null;
  const W = WORLD, V = W.view, RW = V.rw, RH = V.rh, U = RW / V.w, { sin, cos, PI, hypot, min, max, abs, random } = Math;
  const flat = (u, v) => [(0.5 + u / V.w) * RW, (0.5 - (v - V.vmid) / V.h) * RH], px = (x, y = 0, z = 0) => flat(x, y * V.sin + z * V.cos);

  /* ---------- where things are ---------- */
  const BENCH = [0.05, -5.2, 0.83], PIZZA_R = 0.56, WIN = W.window, WC = 0.75, SILL = [0.12, -0.28, 2.07], OVEN = [W.points.ovenfloor[0] + 0.12, W.points.ovenfloor[1] - 0.2, W.points.ovenfloor[2] + 0.05];
  const NODES = { prep: [0.05, -3.88], oven: [-4.3, -4.02], window: [-1.55, -1.62], left: [-4.75, -4.7], front: [-4.55, -6.75], rug: [0.2, -7.2], cat: [-5.3, -6.2] };
  const PATHS = [['prep', 'oven'], ['prep', 'window'], ['oven', 'window'], ['oven', 'left'], ['left', 'front'], ['front', 'rug'], ['front', 'cat'], ['left', 'cat']];
  const route = (from, to) => {
    const seen = new Map([[from, null]]), queue = [from];
    while (queue.length) { const a = queue.shift(); for (const [x, y] of PATHS) { const b = x === a ? y : y === a ? x : null; if (b && !seen.has(b)) { seen.set(b, a); queue.push(b); } } }
    const path = [];
    for (let n = to; n && n !== from; n = seen.get(n)) path.unshift(n);
    return path;
  };
  const angle = (dx, dy) => Math.atan2(dx, -dy); // 0 looks at us, a quarter turn looks right

  /* ---------- everyone and everything ---------- */
  let stage = null, P = null, G = null, cat = null, cust = null, pie = null, dough = null, peel = null, label = null, story = null, time = 0, bits = [], served = [], lastName = '', node = 'prep', doing = 'rest', petted = -9;
  let canvas = null, top = null, ctx = null, raf = 0, last = 0, lit = '', litAmt = 0, hover = null, quality = 1, gaps = [], since = 0, good = 0, tries = 0, tooSlow = false, strikes = 0;
  const still = () => tooSlow || S.calm || matchMedia('(prefers-reduced-motion: reduce)').matches;

  const bit = (kind, p, o = {}) => { if (bits.length < 260) bits.push({ kind, p: [...p], v: [0, 0, 0], g: 0, age: 0, life: 1, size: 0.05, grow: 0, turn: 0, spin: 0, c: [1, 1, 1], a: 1, drag: 0, near: 0.4, ...o }); };
  const r1 = (k = 1) => (random() - 0.5) * 2 * k;
  const hearts = (p, n = 5, o) => { for (let j = 0; j < n; j++) bit(2, [p[0] + r1(0.45), p[1], p[2] + r1(0.15)], { v: [r1(0.2), 0, 0.55 + random() * 0.4], life: 1.4 + random() * 0.6, size: 0.10 + random() * 0.07, c: [1.5, 0.16, 0.2], turn: r1(0.3), ...o }); };
  const flour = (p, n = 5, k = 1) => { for (let j = 0; j < n; j++) bit(0, [p[0] + r1(0.2), p[1] + r1(0.12), p[2]], { v: [r1(0.8 * k), r1(0.4 * k), 0.3 + random() * 0.6 * k], g: -0.5, drag: 2.5, life: 0.7 + random() * 0.6, size: 0.08, grow: 0.25, c: [0.95, 0.74, 0.5], a: 0.28 }); };
  const steam = (p) => bit(0, [p[0] + r1(0.25), p[1], p[2] + 0.1], { v: [r1(0.08), 0, 0.42 + random() * 0.2], life: 1.7, size: 0.10, grow: 0.22, c: [0.75, 0.62, 0.52], a: -0.13 });
  const twinkle = (p, n = 4) => { for (let j = 0; j < n; j++) bit(4, [p[0] + r1(0.6), p[1], p[2] + r1(0.45)], { life: 0.5 + random() * 0.5, size: 0.10 + random() * 0.08, c: [3, 2.1, 0.9], a: -1, spin: r1(1) }); };
  const drip = (p, v = [0, 0, 0]) => bit(3, p, { v, g: -6, life: 0.7, size: 0.045, c: [0.7, 0.85, 1.2], a: 0.8 });

  /* ---------- whose pizza is next ---------- */
  function nextPizza() {
    const live = S.nights.filter((n) => !n.done && n.line.length).sort((a, b) => a.date.localeCompare(b.date))[0];
    let pool = live ? live.line.map((l) => ({ ...pizzaOf(l, live) })).filter((p) => p.ingredients) : [];
    if (!pool.length) {
      const liked = [...S.recipes, ...S.favs.map(by).filter(Boolean), ...all().filter((p) => rating(p) >= 8)];
      const rest = Array.from({ length: 12 }, () => MENU[Math.floor(Math.random() * MENU.length)]);
      pool = Math.random() < 0.6 && liked.length ? liked : rest;
    }
    const fresh = pool.filter((p) => !served.includes(p.id));
    const from = fresh.length ? fresh : pool, p = from[Math.floor(Math.random() * from.length)];
    if (p) served = [p.id, ...served].slice(0, live ? Math.max(0, pool.length - 1) : 8);
    return p;
  }

  /* One order: the bare base, a picture after each thing goes on, and the finished pizza. */
  function prepare(p) {
    const o = { p, stages: [], base: null, baked: null, ready: false, tex: new Map() };
    const copy = (pic, w = 512) => { const c = document.createElement('canvas'); c.width = c.height = w; c.getContext('2d').drawImage(pic, 0, 0, w, w); return c; };
    (async () => {
      const c = document.createElement('canvas');
      c.width = c.height = 512;
      try {
        const box = ART.pieces ? await getKit() : null;
        let form = 'classic';
        if (box) await assemble(p, c, (name, f) => { form = f; o.stages.push({ name, pic: copy(c) }); });
        else sketch(p, c);
        const plain = box && box.kit.crusts[form].plain, d = plain && (await stampOf(box.files, plain.replace(/\.\w+$/, '')));
        if (d) { const t = document.createElement('canvas'), trim = box.kit.canvas * 0.06, side = box.kit.canvas - trim * 2; t.width = t.height = 512; t.getContext('2d').drawImage(d, trim, trim, side, side, 0, 0, 512, 512); o.base = t; }
      } catch { sketch(p, c); }
      o.edge = edgeOf(c); o.base ??= c;
      if (rendered.has(p.id) && !p.changed) { const i = new Image(); await new Promise((ok) => { i.onload = i.onerror = ok; i.src = photoOf(p.id); }); o.baked = i.naturalWidth ? i : c; } else o.baked = c;
      o.ready = true;
    })();
    return o;
  }
  /* the outline of a pizza, all the way round, read from its picture: round, lopsided or square */
  function edgeOf(c) {
    let d; try { d = c.getContext('2d').getImageData(0, 0, 512, 512).data; } catch { return null; }
    return Array.from({ length: 72 }, (_, j) => { const a = -(j / 72) * 2 * PI; let r = 1.1; for (; r > 0.5; r -= 0.01) { const x = Math.round((0.5 + cos(a) * r * 0.482) * 512), y = Math.round((0.508 - sin(a) * r * 0.4437) * 512); if (x >= 0 && y >= 0 && x < 512 && y < 512 && d[(y * 512 + x) * 4 + 3] > 150) break; } return r; });
  }
  const texOf = (o, pic) => { if (!pic || !stage) return null; if (!o.tex.has(pic)) { let t = null; try { t = stage.texture(pic); } catch { /* drawn plain instead */ } o.tex.set(pic, t); } return o.tex.get(pic); };
  const forget = (o) => { for (const t of o.tex.values()) stage?.drop(t); o.tex.clear(); };
  const show_ = (o, pic) => { pie.a = pie.b || texOf(o, pic); pie.b = texOf(o, pic); pie.mix = 0; };

  /* ---------- small helpers for telling the story ---------- */
  function* wait(s) { while (s > 0) s -= yield; }
  function* during(s, f) { let t = 0; while (t < s) { const dt = yield; t += dt; f(min(1, t / s), t, dt); } }
  const smooth = (x) => x * x * (3 - 2 * x);
  const W2L = (p) => G.local(p);
  const lookAt = (p, k = 1) => { const l = W2L(p), a = Math.atan2(l[0], -l[1]), d = hypot(l[0], l[1]); G.to.yaw = k * max(-0.85, min(0.85, a)); G.to.nod = k * max(-0.4, min(0.42, Math.atan2(1.5 - l[2], d) * 0.75)); G.to.lookX = 0.03 * max(-1, min(1, a)); G.to.lookZ = max(-0.03, min(0.03, (l[2] - 1.5) * 0.02)); };
  function* face(a) { G.face(a); let t = 0; while (!G.facing() && t < 1.4) t += yield; }

  function* walk(to, carry) {
    const path = route(node, to), SPEED = carry ? 1.75 : 2.15; let vx = 0, vy = 0;
    for (let i = 0; i < path.length; i++) {
      const [tx, ty] = NODES[path[i]], end = i === path.length - 1; let guard = 0;
      for (;;) {
        const dt = yield, dx = tx - G.x, dy = ty - G.y, d = hypot(dx, dy); guard += dt;
        if (d < (end ? 0.035 : 0.45) || guard > 9) break;
        const s = end ? min(SPEED, d * 3.4 + 0.16) : SPEED, k = min(1, dt * 6.5); vx += ((dx / d) * s - vx) * k; vy += ((dy / d) * s - vy) * k;
        G.x += vx * dt; G.y += vy * dt; if (hypot(vx, vy) > 0.35) G.face(angle(vx, vy)); G.to.fwd = 0.05 + 0.03 * hypot(vx, vy); if (!carry) { G.to.yaw = 0.12 * sin(time * 1.3); G.to.nod = 0; }
      }
      node = path[i];
    }
    G.to.fwd = 0;
  }

  /* hands on the peel: b is where the blade is (his own space), a which way the handle points, e how it slopes */
  const PS = 0.72;
  function hold(b, a, e, quick) {
    peel ??= { s: new (class { constructor() { this.v = { x: b[0], y: b[1], z: b[2], a, e }; this.d = { x: 0, y: 0, z: 0, a: 0, e: 0 }; this.to = { ...this.v }; } run(dt) { const w = peel.fast ? 26 : 13; for (const n in this.v) { this.d[n] += (w * w * (this.to[n] - this.v[n]) - 1.7 * w * this.d[n]) * dt; this.v[n] += this.d[n] * dt; } } })() };
    peel.fast = quick; Object.assign(peel.s.to, { x: b[0], y: b[1], z: b[2], a, e });
  }
  const M = Stage.M, peelM = () => { const v = peel.s.v; return M.all(M.move(v.x, v.y, v.z), M.rz(v.a), M.ry(-v.e), M.size(PS / P.GS)); };
  function grip(dt) {
    if (!peel) return; const m = peelM(), k = peel.solo;
    if (peel.was !== !!k) { peel.was = !!k; peel.firm = 0; } peel.firm = min(1, peel.firm + dt * 3.2); const pull = 0.35 * peel.firm ** 3;
    const R = M.at(m, [k ? 1.35 : 1.62, 0, 0.12]), L = M.at(m, [0.98, 0, 0.12]);
    G.hand('R', R, { d: [m[0] * -0.5 + 0.5, -0.55, -0.1] }); if (!k) G.hand('L', L, { d: [-0.75, -0.55, -0.1] });
    for (const h of k ? 'R' : 'RL') for (const c of 'xyz') { const q = (h === 'R' ? R : L)['xyz'.indexOf(c)]; G.v[h + c] += (q - G.v[h + c]) * pull; }
  }
  const onPeel = () => { const m = M.mul(G.root(), peelM()); return { p: M.at(m, [-0.02, 0, 0.125]), m }; };

  /* ---------- the neighbours ---------- */
  const names = Object.keys(FOLKMESH.info).filter((n) => n !== 'cat');
  function* arrive() {
    const p = nextPizza();
    if (!p) return null;
    const who = names.filter((n) => n !== lastName);
    lastName = who[Math.floor(random() * who.length)];
    cust = P.neighbour(lastName); Object.assign(cust, { x: WIN.x1 + 2.1, order: prepare(p), bubble: 0, phase: 'walk', t: 0 });
    cust.to.turn = cust.v.turn = cust.s.a.turn = -1.0; cust.hand('R', [-0.62, -0.62, 1.12]); cust.mood('calm'); cust.s.snap();
    cust.mind = life_(cust); cust.mind.next();
    return cust.order;
  }
  /* what a neighbour does while Gino is busy with something else */
  function* go(c, x, speed) { let v = 0; for (;;) { const dt = yield, d = x - c.x; if (abs(d) < 0.03) break; v += (Math.sign(d) * min(speed, abs(d) * 3 + 0.12) - v) * min(1, dt * 6); c.x += v * dt; } }
  function* life_(c) {
    yield* go(c, WC, 1.7);
    c.to.turn = 0; c.to.fold = 1; c.mood('happy'); c.phase = 'here';
    yield* wait(0.55);
    for (let j = 0; j < 10; j++) { const q = c.screen([c.v.Rx + r1(0.2), c.v.Ry, c.v.Rz + 0.2 + random() * 0.6]); bit(3, [0, 0, 0], { flat: q, v: [r1(1.6), 0, 0.6 + random()], g: -6, life: 0.6, size: 0.04, c: [0.7, 0.85, 1.2], a: 0.8 }); }
    c.s.d.side += 1.6; yield* wait(0.25); c.umbrella = false; c.relax();
    while (!c.order.ready) yield;
    /* ding: the bell on the sill */
    c.hand('R', [-1.0, -1.25, 0.75]); c.to.fwd = 0.14; yield* wait(0.38); c.hand('R', [-1.0, -1.25, 0.55]); cue('ding', 0.25); c.rang = true; yield* wait(0.18);
    c.relax(); c.hand('L', [0.85, -0.9, 1.25]); c.jump(1.5); c.bubble = 0.001; c.phase = 'waiting'; c.mood('happy');
    yield* wait(1.4); c.relax(); c.mood('calm');
    for (;;) {
      const r = random();
      if (r < 0.3) { c.to.side = 0.09; c.to.tilt = 0.12; yield* wait(1 + random()); c.to.side = -0.07; c.to.tilt = -0.1; yield* wait(1 + random()); }
      else if (r < 0.5) { c.mood('sniff'); c.to.fwd = 0.2; c.to.nod = -0.15; yield* wait(1.5); c.mood('happy'); }
      else if (r < 0.68) { c.mood('dream'); c.to.nod = -0.28; c.to.lookZ = 0.03; c.watch = false; yield* wait(1.6); c.watch = true; c.mood('calm'); }
      else if (r < 0.84) { c.hand('L', [0.5, -1.0, 0.86]); c.hand('R', [-0.5, -1.0, 0.86]); c.to.fwd = 0.1; for (let j = 0; j < 6; j++) { c.s.d.nod += 0.8; yield* wait(0.24); } }
      else { c.jump(1.7); c.mood('joy'); yield* wait(0.7); c.mood('happy'); }
      yield* wait(0.8 + random() * 1.6); c.relax(); if (random() < 0.5) c.mood('calm');
    }
  }

  /* ---------- Gino at work ---------- */
  const at = (dx, dy, z) => W2L([BENCH[0] + dx, BENCH[1] + dy, z]);
  function* greet() {
    doing = 'greet'; G.mood('wow'); G.jump(2.4); lookAt([WC, 0.5, 3]); yield* wait(0.42);
    yield* face(2.55); G.to.yaw = 0.35; G.to.nod = -0.15; G.mood('joy');
    let t = 0; while (t < 1.25) { t += yield; G.hand('R', [-0.95 + 0.26 * sin(t * 15), -0.35, 1.95], { d: [0.3 * sin(t * 15 + 0.6), -0.1, 1] }); G.to.side = 0.05 * sin(t * 15); }
    G.relax(); G.mood('happy'); G.face(0.0001); yield* wait(0.5);
    /* right then: rubs his hands together */
    G.mood('proud'); yield* during(0.95, (k, t) => { G.hand('L', [0.17 + 0.07 * sin(t * 24), -1.02, 1.12], { d: [-0.5, -0.7, 0.4] }); G.hand('R', [-0.17 + 0.07 * sin(t * 24), -1.02, 1.12], { d: [0.5, -0.7, 0.4] }); G.to.nod = 0.12; G.to.fwd = 0.05; });
  }
  function* knead() {
    doing = 'knead'; G.busy = true; G.mood('focus'); lookAt([BENCH[0], BENCH[1], 0.9]);
    dough = { r: 0.02, flat: 0.95, press: [], turn: 0, pos: [BENCH[0], BENCH[1], BENCH[2] - 0.02] };
    /* slaps it down */
    yield* during(0.45, (k) => { G.hand('L', at(0.22, 0.1, 1.95)); G.hand('R', at(-0.22, 0.1, 1.95)); G.to.sq = 1.05; dough.r = 0.33 * smooth(k); dough.pos[2] = BENCH[2] + 0.85; dough.pos[1] = BENCH[1] + 0.18; });
    let vz = 0; while (dough.pos[2] > BENCH[2] - 0.02) { const dt = yield; vz -= 26 * dt; dough.pos[2] += vz * dt; dough.pos[1] += (BENCH[1] - dough.pos[1]) * min(1, dt * 12); G.hand('L', at(0.24, 0.05, 1.2)); G.hand('R', at(-0.24, 0.05, 1.2)); G.to.fwd = 0.25; }
    dough.pos[2] = BENCH[2] - 0.02; dough.flat = 0.6; dough.fv = 3; flour([BENCH[0], BENCH[1], 0.95], 16, 1.6); G.s.d.jig += 0.8; G.s.d.sq -= 1.4;
    yield* wait(0.25);
    const beat = 1.02;
    for (let n = 0; n < 4; n++) {
      G.mood('effort', 0.7 + n * 0.1); let puffed = false;
      yield* during(beat, (k, t, dt) => {
        const push = k < 0.55 ? smooth(k / 0.55) : 1 - smooth((k - 0.55) / 0.45), sway = n % 2 ? 1 : -1;
        const y = 0.17 - 0.30 * push, z = BENCH[2] + 0.07 + dough.r * dough.flat * 1.8 + 0.16 * sin(max(0, (k - 0.55) / 0.45) * PI);
        G.hand('L', at(0.13, y, z), { d: [-0.35, -1, -0.45] }); G.hand('R', at(-0.13, y + 0.02, z), { d: [0.35, -1, -0.45] });
        G.to.fwd = 0.16 + 0.34 * push; G.to.side = 0.09 * sway * push; G.to.sq = 1.03 - 0.12 * push; G.to.nod = 0.26 - 0.05 * push; G.to.tilt = 0.07 * sway * push;
        dough.aim = 0.88 - 0.40 * push; dough.long = 1 + 0.42 * push; dough.turn += dt * (k > 0.6 ? 2.6 : 0); dough.pushed = push;
        if (!puffed && k > 0.4) { puffed = true; flour([BENCH[0], BENCH[1] - 0.3, 0.95], 6); G.s.d.jig += 0.35; }
        if (n > 1 && random() < dt * 3.4) { const q = G.brow; if (q) bit(3, [q[0] + r1(0.3), q[1], q[2] + 0.2], { v: [r1(0.9), -0.2, 1.1], g: -5, life: 0.6, size: 0.055, c: [0.8, 0.95, 1.2], a: 0.85 }); }
      });
    }
    /* phew: wipes his brow */
    dough.aim = 0.85; dough.long = 1; dough.pushed = 0; doing = 'phew'; G.mood('phew'); G.to.fwd = -0.03; G.to.nod = -0.12; G.to.sq = 1.03; G.to.side = 0; G.hand('L', at(0.55, 0.25, 0.98), { d: [0, -1, -0.2] });
    yield* during(1.15, (k) => { const s = smooth(min(1, max(0, (k - 0.2) / 0.55))); G.hand('R', [0.24 - 0.62 * s, -0.86, 1.86], { d: [0.85, 0.25, 0.35] }); G.to.tilt = 0.16 - 0.3 * s; G.to.yaw = 0.12 - 0.25 * s; });
    G.to.tilt = 0; G.to.yaw = 0; G.s.d.sq -= 0.8;
  }
  function* stretch(o) {
    doing = 'stretch'; G.mood('focus'); lookAt([BENCH[0], BENCH[1], 0.9]);
    yield* during(1.25, (k, t) => { const a = t * 11, q = 0.24 + 0.16 * k; G.hand('L', at(q * cos(a * 0.4) * 0.9 + 0.06, 0.04, 1.0 + 0.13 * max(0, sin(a))), { d: [-0.4, -1, -0.3] }); G.hand('R', at(-q * cos(a * 0.4) * 0.9 - 0.06, 0.04, 1.0 + 0.13 * max(0, -sin(a))), { d: [0.4, -1, -0.3] }); G.to.fwd = 0.24 + 0.03 * sin(a); dough.aim = 0.85 - 0.62 * smooth(k); dough.r = 0.33 + 0.07 * k; });
    /* up it goes: crouch, throw, watch it, catch it */
    doing = 'toss'; G.s.quick = 3; const disc = (dough = { disc: true, r: 0.42, pos: [BENCH[0], BENCH[1], 0.95], spin: 0, rate: 2, flop: 0, tilt: [0, 0] }), Y = -4.95; let r = 0.42;
    const carry = (z, lag) => { disc.pos[0] += (G.x - disc.pos[0]) * lag; disc.pos[1] += (Y - disc.pos[1]) * lag; const hz = (G.world(G.wrist('L'))[2] + G.world(G.wrist('R'))[2]) / 2 + 0.13; disc.pos[2] += (hz - disc.pos[2]) * min(1, lag * 3.5); };
    const hands = (z, w = 0.33) => { G.hand('L', W2L([G.x + w, Y, z]), { d: [-0.55, -0.7, 0.35] }); G.hand('R', W2L([G.x - w, Y, z]), { d: [0.55, -0.7, 0.35] }); };
    G.to.fwd = 0.1; yield* during(0.45, (k, t, dt) => { hands(1.05 + 0.55 * smooth(k), 0.4 - 0.1 * k); carry(0, min(1, dt * 14)); lookAt(disc.pos); disc.flop += (-0.32 - disc.flop) * min(1, dt * 6); });
    for (let n = 0; n < 3; n++) {
      G.mood('focus'); yield* during(0.30, (k, t, dt) => { G.to.sq = 0.86; hands(1.18, 0.3); carry(0, min(1, dt * 20)); disc.flop += (-0.40 - disc.flop) * min(1, dt * 9); lookAt(disc.pos); });
      G.to.sq = 1.14; G.mood('wow'); if (n === 2) G.jump(2.2); yield* during(0.13, (k, t, dt) => { hands(2.15, 0.34); carry(0, min(1, dt * 26)); });
      let v = 4.9 + n * 0.5; disc.rate = 9 + n * 2; r = 0.42 + 0.055 * (n + 1); G.to.sq = 1.04; cue('tap', 0.12);
      while (v > 0 || disc.pos[2] > 1.86) { const dt = yield; v -= 9.2 * dt; disc.pos[2] += v * dt; disc.spin += disc.rate * dt; disc.r += (r - disc.r) * min(1, dt * 3); disc.flop += ((v > 0 ? -0.16 : 0.14) - disc.flop) * min(1, dt * 7); disc.tilt = [0.16 * sin(disc.spin * 0.8), 0.16 * cos(disc.spin * 0.8)]; hands(v > 0.5 ? 1.55 : 1.8, 0.36); G.to.nod = -0.38; G.to.lookZ = 0.03; G.to.yaw = 0; G.to.tilt = 0.08 * sin(disc.spin * 0.4); if (random() < dt * 7) bit(0, [disc.pos[0] + r1(0.4), disc.pos[1], disc.pos[2]], { v: [r1(0.5), 0, 0], g: -0.8, life: 0.8, size: 0.05, grow: 0.12, c: [0.95, 0.74, 0.5], a: 0.2 }); }
      G.s.d.sq -= 1.8; G.s.d.jig += 0.5; G.mood('joy'); disc.tilt = [0, 0]; disc.rate = 2;
      yield* during(0.2, (k, t, dt) => { hands(1.45, 0.34); disc.spin += dt * 4 * (1 - k); carry(0, min(1, dt * 22)); disc.flop += (-0.34 - disc.flop) * min(1, dt * 9); });
    }
    G.s.quick = 1.4; G.to.sq = 1; G.to.fwd = 0.24;
    yield* during(0.42, (k, t, dt) => { hands(1.6 - 0.68 * smooth(k), 0.36); disc.pos[1] += (BENCH[1] - disc.pos[1]) * min(1, dt * 9); disc.pos[2] += (mixn(1.6, BENCH[2], smooth(k)) - disc.pos[2]) * min(1, dt * 24); disc.flop += (0 - disc.flop) * min(1, dt * 8); lookAt(disc.pos); });
    dough = null; pie = { order: o, place: 'bench', p: [...BENCH], r: 0.56, cook: 0, a: null, b: null, mix: 1, squash: -0.25 }; P.shape(o.edge); pie.a = pie.b = texOf(o, o.base); flour([BENCH[0], BENCH[1] - 0.2, 0.92], 8, 1.2); G.s.d.jig += 0.4; G.s.quick = 1;
    yield* wait(0.2);
  }
  const mixn = (a, b, k) => a + (b - a) * k;
  const colourOf = (name) => (/tomato|pepper|salami|chorizo|nduja|chilli|capsicum|ham|bacon|pork|prosciutto|beef/i.test(name) ? [0.75, 0.07, 0.03] : /basil|rocket|spinach|olive|parsley|pesto|kale|broccoli|zucchini|herb/i.test(name) ? [0.12, 0.34, 0.06] : /onion|egg ?plant|radicchio/i.test(name) ? [0.34, 0.08, 0.3] : /mushroom|truffle|chicken|potato/i.test(name) ? [0.55, 0.33, 0.17] : [1, 0.78, 0.42]);
  function* dress(o) {
    const n = o.stages.length, each = max(1.25, min(2, 11 / max(1, n))); doing = 'top'; let side = 'L';
    for (let j = 0; j < n; j++) {
      const stage_ = o.stages[j], c = colourOf(stage_.name), sauce = j === 0 || /sauce|passata|oil|honey|pesto|drizzle|cream/i.test(stage_.name), cheese = /mozz|cheese|parm|ricotta|burrata|feta|provolone|pecorino|gorgonzola|fior/i.test(stage_.name);
      label = { text: stage_.name, age: 0 }; const h = side, k = h === 'L' ? 1 : -1, other = h === 'L' ? 'R' : 'L', grab = 0.36;
      G.mood(j % 3 === 1 ? 'happy' : 'focus', 1); G.hand(other, at(-k * 0.62, 0.12, 0.98), { d: [0, -1, -0.15] });
      /* reaches for the bowl, eyes first */
      const bowl = [BENCH[0] + (k > 0 ? 1.55 : -1.35), -5.0, 1.12]; lookAt(bowl); G.to.side = 0.12 * k; G.to.fwd = 0.2; G.hand(h, W2L(bowl), { d: [k * 0.6, -0.6, -0.6] }); yield* wait(each * grab * 0.85); G.s.d[h + 'z'] -= 1.5; yield* wait(each * 0.07);
      lookAt([BENCH[0], BENCH[1], 0.9]); G.to.side = -0.02 * k; G.to.fwd = 0.27; let swapped = false;
      yield* during(each * (1 - grab), (q, t, dt) => {
        const a = t * (sauce ? 10 : 7) + j; let p;
        if (sauce) { const w = 0.08 + 0.3 * q; p = at(w * cos(a), 0.05 + w * 0.7 * sin(a), 1.12); G.to.side = 0.05 * cos(a); }
        else if (cheese) { p = at(0.28 * sin(a), 0.1 + 0.12 * cos(a * 0.7), 1.75 + 0.05 * sin(a * 5)); G.to.fwd = 0.16; }
        else p = at(0.26 * sin(a * 0.8), 0.02 + 0.16 * cos(a * 1.1), 1.12 + 0.18 * abs(sin(a * 1.3)));
        G.hand(h, p, { d: [-k * 0.35, -0.75, -0.75], roll: cheese ? 0.4 * sin(t * 30) : 0 }); G.to.tilt = 0.05 * sin(a);
        const m = G.palm?.[h]; if (m && !sauce && random() < dt * (cheese ? 42 : 16)) bit(5, [m[0] + r1(0.1), m[1], m[2] - 0.1], { v: [r1(0.25), r1(0.1), -0.3], g: -9, floor: BENCH[2] + 0.06, life: 0.8, size: cheese ? 0.028 : 0.045, c });
        if (!swapped && q > (sauce ? 0.25 : 0.45)) { swapped = true; show_(o, stage_.pic); }
      });
      side = other;
    }
    label = null; G.to.side = 0; G.to.fwd = 0.1;
    /* admires it, then a kiss for the chef */
    G.mood('tender'); G.hand('L', at(0.62, 0.15, 0.98), { d: [0, -1, -0.15] }); G.to.tilt = 0.14; yield* wait(0.55);
    doing = 'kiss'; G.to.tilt = -0.06; G.hand('R', [-0.13, -1.12, 1.24], { d: [0.2, 0.25, 0.95] }); G.to.mw = 0.05; G.to.mo = 0.12; yield* wait(0.5); G.s.d.sq -= 0.7;
    G.mood('joy'); G.to.fwd = -0.06; G.to.nod = -0.14; G.hand('R', [-0.95, -1.05, 1.95], { d: [-0.4, -0.5, 0.8] }); if (G.lips) hearts([G.lips[0] - 0.2, G.lips[1] - 0.2, G.lips[2]], 3, { size: 0.09 }); twinkle([BENCH[0], BENCH[1], 1.05], 5); yield* wait(0.75);
    G.relax(); G.busy = false;
  }

  function* bake(o) {
    /* the peel lives behind the bench */
    doing = 'peel'; G.busy = true; G.mood('happy'); G.to.sq = 0.80; G.to.fwd = 0.2; G.to.nod = 0.2; G.hand('R', [-0.85, -0.55, 0.4]); yield* wait(0.32);
    hold([-0.75, -1.0, 0.55], 1.9, 0.5); peel.s.v.z = 0.1; G.to.sq = 1.06; G.to.nod = 0; hold([0.1, -1.15, 1.95], 2.2, -0.25); G.mood('proud'); yield* wait(0.55);
    G.to.sq = 1; G.mood('focus'); lookAt(BENCH); hold(at(0.02, 0.62, 1.02), 2.18, 0.12); G.to.fwd = 0.12; yield* wait(0.38);
    hold(at(0, 0, 0.875), 2.18, 0.1, true); G.to.fwd = 0.26; yield* wait(0.24); G.s.d.jig += 0.3;
    pie.place = 'peel'; pie.from = [...pie.p]; pie.k = 0; yield* during(0.2, (k) => { pie.k = k; });
    G.mood('happy'); const CARRY = [[0.08, -1.42, 1.22], 2.2, 0.0]; hold([0.05, -1.42, 1.55], 2.2, 0.03); G.to.fwd = 0; yield* wait(0.4); hold(...CARRY);
    G.to.yaw = 0; G.to.nod = 0.1; yield* walk('oven', true);
    doing = 'oven'; yield* face(angle(OVEN[0] - G.x, OVEN[1] - G.y)); G.mood('focus'); lookAt(OVEN);
    const inside = () => { const l = W2L(OVEN); return [l[0], l[1], l[2] - 0.02]; };
    { const l = inside(); hold([l[0] * 0.55, l[1] * 0.62, l[2] + 0.12], 1.75, 0.02); } G.to.fwd = 0; yield* wait(0.45);
    G.mood('effort', 0.6); hold(inside(), 1.68, 0.03); G.to.fwd = 0.32; G.to.sq = 0.95; yield* wait(0.6);
    pie.place = 'free'; pie.from = [...pie.p]; pie.k = 0; pie.to = [...OVEN]; for (let j = 0; j < 14; j++) bit(1, [OVEN[0] + r1(0.5), OVEN[1] - 0.2, OVEN[2] + 0.1], { v: [r1(0.5), -0.3, 0.6 + random()], drag: 1, life: 0.5 + random() * 0.6, size: 0.03, c: [3.5, 1.3, 0.25], a: -1 });
    { const l = inside(); hold([l[0] * 0.3, l[1] * 0.45, l[2]], 1.72, 0.05, true); } G.to.fwd = 0.02; G.to.sq = 1; yield* during(0.4, (k) => { pie.k = min(1, k * 1.6); });
    /* stands the peel on its end and waits, warming a hand */
    doing = 'wait'; peel.solo = true; hold([-1.0, 0.30, 2.2], 0.0, -1.5); G.hand('L', G.v ? [0.72, -1.08, 1.12] : 0, { d: [0.1, -1, 0.45] }); G.mood('tender'); G.to.yaw = 0.5; G.to.nod = 0; const need = 8.2; let t = 0, beat = -1; const T0 = G.to.turn;
    while (t < need) {
      const dt = yield; t += dt; pie.cook = smooth(min(1, t / (need * 0.92)));
      if (random() < dt * 5) bit(1, [OVEN[0] + r1(0.6), OVEN[1], OVEN[2] + 0.1 + random() * 0.4], { v: [0.25 + r1(0.3), -0.35, 0.5 + random() * 0.6], drag: 0.6, life: 0.7 + random() * 0.8, size: 0.022, c: [3.5, 1.2, 0.2], a: -1 });
      if (t > 4.5 && random() < dt * 5) steam(OVEN);
      const b = t < 2.4 ? 0 : t < 4.7 ? 1 : t < 6.5 ? 2 : 3;
      if (b !== beat) { beat = b;
        if (b === 0) { G.face(T0 + 1.05); G.mood('tender'); G.to.yaw = 0.1; G.to.side = 0; }
        if (b === 1) { G.face(T0 + 1.45); G.mood('dream'); lookAt([0.3, 2, 3.6], 1); G.to.yaw = -0.35; G.to.nod = -0.16; G.hand('L', [0.93, -0.4, 0.75]); }
        if (b === 2) { G.face(T0 + 0.8); G.mood('sniff'); G.to.yaw = 0.15; G.to.nod = -0.2; G.to.fwd = 0.16; G.hand('L', [0.5, -1.05, 1.5], { d: [-0.5, -0.3, 0.8] }); }
        if (b === 3) { G.face(T0 + 0.55); G.mood('wow', 0.7); lookAt(OVEN); G.to.fwd = 0.2; G.hand('L', [0.72, -0.98, 0.95]); } }
      if (b === 0) { G.to.sq = 1 + 0.015 * sin(t * 3); G.hand('L', [0.72 + 0.05 * sin(t * 7), -1.08, 1.12 + 0.04 * sin(t * 7)], { d: [0.1 * sin(t * 7), -1, 0.45] }); }
      if (b === 1) G.to.side = 0.06 * sin(t * 2.2);
      if (b === 2) { G.hand('L', [0.5 - 0.14 * sin(t * 9), -1.05 , 1.45 + 0.1 * cos(t * 9)], { d: [-0.6, -0.1, 0.75] }); G.to.sq = 1.03 + 0.03 * sin(t * 5); }
    }
    doing = 'oven'; peel.solo = false; G.mood('focus'); { const l = inside(); hold([l[0] * 0.5, l[1] * 0.55, l[2] + 0.04], 1.72, 0.04); } G.to.fwd = 0.05; G.to.sq = 1; yield* wait(0.5); hold(inside(), 1.68, 0.03); G.to.fwd = 0.32; G.mood('effort', 0.5); yield* wait(0.5);
    pie.place = 'peel'; pie.from = [...pie.p]; pie.k = 0; yield* during(0.15, (k) => { pie.k = k; });
    hold([0.1, -1.4, 1.3], 2.05, 0.02); G.to.fwd = -0.05; yield* wait(0.45); cue('ding', 0.4);
    /* look at that */
    G.mood('happy'); hold([0.1, -1.4, 1.1], 2.15, 0); yield* walk('left', true); doing = 'proud'; G.face(-0.12); G.mood('wow'); pie.hot = true; yield* wait(0.45); G.mood('proud'); hold([0.1, -1.38, 0.98], 2.25, -0.22); G.to.sq = 1.07; G.to.fwd = -0.12; G.to.nod = -0.16; G.to.tilt = 0.12; G.jump(1.6); const q = onPeel().p; twinkle([q[0], q[1] - 0.2, q[2] + 0.2], 9); if (cust) { cust.mood('wow'); cust.jump(1.8); }
    yield* during(1.7, (k, t) => { G.to.side = 0.07 * sin(t * 5.4); G.to.tilt = 0.1 * sin(t * 5.4); }); G.to.side = G.to.tilt = G.to.nod = G.to.fwd = 0; G.to.sq = 1; G.mood('happy'); hold(...CARRY);
  }

  function* serve(o) {
    doing = 'carry'; yield* walk('window', true); if (cust) { cust.phase = 'served'; cust.mind = null; cust.relax(); cust.mood('wow'); cust.to.fwd = 0.18; cust.hand('L', [0.52, -0.95, 0.95]); cust.hand('R', [-0.52, -0.95, 0.95]); }
    doing = 'give'; G.face(angle(SILL[0] - G.x, SILL[1] - G.y) - 0.25); G.mood('happy'); G.to.yaw = -0.35; hold([0.35, -1.45, 1.95], 1.95, -0.3); G.to.sq = 1.10; yield* wait(0.6);
    const l = W2L(SILL); G.to.up = 1; hold([l[0], l[1], l[2] + 0.06], 1.85, -0.42); G.to.fwd = 0.2; yield* wait(0.65);
    pie.place = 'free'; pie.from = [...pie.p]; pie.to = [...SILL]; pie.k = 0; yield* during(0.28, (k) => { pie.k = smooth(k); });
    hold([0.2, -1.2, 1.7], 1.9, -0.3); G.to.fwd = 0; G.to.up = 0; G.to.sq = 1; if (cust) { cust.hand('L', [0.0, -1.1, 0.72]); cust.hand('R', [-1.05, -1.1, 0.72]); } yield* wait(0.35);
    /* theirs now: up off the sill and into their arms */
    peel.solo = true; hold([-1.02, -0.6, 2.25], 0.0, -1.5); G.face(0.75); G.mood('tender'); G.hand('L', [0.12, -0.98, 1.0], { d: [-1, -0.1, 0.25] }); G.to.tilt = 0.14; G.to.yaw = 0.3;
    if (cust) {
      const [x, y, z] = pie.p, [u, v] = Stage.place(x, y, z), sy = -0.15; pie.place = 'folk'; pie.from = [u, sy, (v - P.FV - (sy - P.FY) * sin(0.2443)) / cos(0.2443)]; pie.k = 0; cust.bye = 1; cust.mood('joy');
      yield* during(0.55, (k) => { pie.k = smooth(k); const h = 0.68 + 0.36 * smooth(k); cust.hand('L', [0.52, -1.0, h]); cust.hand('R', [-0.52, -1.0, h]); }); cust.to.nod = 0.22; cust.mood('sniff'); yield* wait(0.6);
      cust.mood('joy'); cust.to.nod = 0; cust.jump(2.3); const q = cust.screen([0, -0.6, 2.0]); hearts([0, 0, 0], 7, { flat: q }); cue('tap'); yield* wait(0.55); cust.jump(1.8); yield* wait(0.55);
      /* a wave each */
      G.hand('L', [1.0, -0.6, 1.95], { d: [0, -0.2, 1] }); G.mood('joy'); G.to.tilt = 0; cust.to.turn = -1.05; cust.mood('happy'); const out = go(cust, WIN.x0 - 2.0, 1.55); out.next(); let fin = false, t = 0;
      while (!fin || t < 1.5) { const dt = yield; t += dt; if (!fin) fin = out.next(dt).done; if (t < 1.5) { G.hand('L', [1.0 + 0.24 * sin(t * 13), -0.6, 1.98], { d: [0.35 * sin(t * 13 + 0.5), -0.2, 1] }); G.to.side = 0.05 * sin(t * 13); } else { G.to.side = 0; G.hand('L', [0.98, -0.42, 0.72]); G.mood('tender'); } }
    }
    forget(o); cust = null; pie = null; G.busy = false;
  }

  /* a few moments to himself between orders */
  function* tidy() { yield* walk('prep', true); yield* face(0); G.to.sq = 0.8; G.to.fwd = 0.2; hold([-0.75, -1.0, 0.0], 1.9, 0.5); yield* wait(0.45); peel = null; G.relax(); G.mood('happy'); yield* wait(0.3); }
  function* breather() {
    doing = 'rest'; yield* tidy(); const music = Dj()?.state.playing, r = random();
    if (r < 0.34) { /* a word with the cat */
      yield* walk('cat'); yield* face(-1.15); G.mood('tender'); G.to.sq = 0.84; G.to.fwd = 0.34; lookAt([...W.points.cat.slice(0, 2), 0.5]); cat.s.to.awake = 1; petted = time; const c = W.points.cat;
      yield* during(2.6, (k, t) => { G.hand('L', W2L([c[0] - 0.15 + 0.2 * sin(t * 4), c[1] - 0.15, c[2] + 0.72]), { d: [0, -1, -0.5] }); cat.s.to.purr = 1; cat.s.to.hy = 0.1 * sin(t * 4); if (random() < 0.02) hearts([c[0] - 0.3, c[1], c[2] + 0.9], 1, { size: 0.08 }); }); cat.s.to.purr = 0; cat.s.to.awake = 0; G.relax();
    } else if (r < (music ? 0.85 : 0.6)) { /* dances on the rug */
      yield* walk('rug'); yield* face(0); G.mood('joy'); G.busy = true;
      yield* during(6.2, (k, t) => { const b = t * 2 * PI * 0.95, s = sin(b); G.to.side = 0.17 * s; G.to.tilt = -0.16 * s; G.to.sq = 1 + 0.07 * cos(b * 2); G.hand('L', [1.05, -0.5, 1.15 + 0.62 * s], { d: [0.5, -0.4, 0.7] }); G.hand('R', [-1.05, -0.5, 1.15 - 0.62 * s], { d: [-0.5, -0.4, 0.7] }); if (k > 0.45 && k < 0.62) G.to.turn += 0; G.to.yaw = 0.2 * sin(b * 0.5); G.to.step = 0.6; });
      G.face(G.to.turn); G.jump(2.6); G.hand('L', [0.9, -0.5, 2.0], { d: [0.2, 0, 1] }); G.hand('R', [-0.9, -0.5, 2.0], { d: [-0.2, 0, 1] }); yield* wait(0.8); G.busy = false; G.relax();
    } else { /* watches the rain */
      yield* walk('window'); yield* face(2.6); G.mood('dream'); G.to.nod = -0.16; G.to.yaw = -0.25; yield* during(3.4, (k, t) => { G.to.side = 0.05 * sin(t * 1.6); }); G.to.sq = 1.05; yield* wait(0.5); G.s.d.sq -= 1; G.relax(); G.face(0.6); G.mood('tender'); yield* wait(0.9);
    }
    G.relax(); G.mood('calm'); yield* walk('prep'); yield* face(0); node = 'prep';
  }
  function* life() {
    G.relax(); G.mood('calm'); yield* wait(0.3);
    for (;;) {
      const o = yield* arrive(); if (!o) { yield* wait(3); continue; }
      while (!cust.rang) { const dt = yield; G.to.side = 0.04 * sin(time * 1.4); G.to.yaw = 0.25 * sin(time * 0.6); if (random() < dt * 0.3) G.mood(random() < 0.5 ? 'calm' : 'dream'); }
      yield* greet(); yield* knead(); yield* stretch(o); yield* dress(o); yield* bake(o); yield* serve(o); yield* breather();
    }
  }

  /* ---------- one small step ---------- */
  /* he is not tall: a stool behind the bench and one at the window */
  const STOOLS = [[NODES.prep[0], NODES.prep[1], 0.34], [NODES.window[0], NODES.window[1], 0.42]];
  const lift = () => STOOLS.reduce((z, [x, y, h]) => max(z, h * (1 - P.ease(0.5, 0.95, hypot(G.x - x, G.y - y)))), 0);
  function step(dt) {
    time += dt; G.base = lift(); litAmt += ((lit ? 1 : 0) - litAmt) * min(1, dt * 9);
    if (!story) { story = life(); story.next(); }
    story.next(dt); if (cust?.mind) cust.mind.next(dt);
    if (label) label.age += dt;
    if (cust?.bubble) { cust.bubble = min(1, cust.bubble + dt * 3.2); if (cust.bye) { cust.bye -= dt * 5; if (cust.bye <= 0) cust.bubble = 0; } }
    if (cust && cust.phase !== 'walk' && cust.watch !== false && cust.phase !== 'served') { const d = angle(G.x - cust.x, G.y - 0.75); cust.to.yaw = max(-0.6, min(0.6, d * 0.8)); cust.to.lookX = 0.028 * max(-1, min(1, d)); cust.to.shades = cust.v.joy > 0.4 || cust.feeling === 'wow' ? 1 : 0; }
    if (dough && !dough.disc) { dough.fv = (dough.fv || 0) + ((dough.aim ?? 0.88) - dough.flat) * 260 * dt; dough.fv *= Math.exp(-11 * dt); dough.flat = max(0.16, dough.flat + dough.fv * dt); dough.lv = (dough.lv ?? 1) + ((dough.long ?? 1) - (dough.lv ?? 1)) * min(1, dt * 16); }
    if (pie) { pie.mix = min(1, pie.mix + dt * 4.5); if (pie.squash) pie.squash *= Math.exp(-9 * dt); if (pie.hot && random() < dt * 9 && pie.place !== 'folk') steam(pie.p); }
    const n = max(1, Math.ceil(dt * 120)), h = dt / n;
    for (let j = 0; j < n; j++) { if (peel) { peel.s.run(h); grip(h); } G.run(h); cust?.run(h); cat.run(h); }
    if (time - petted > 3 && cat.s.to.purr && doing !== 'rest') { cat.s.to.purr = 0; cat.s.to.awake = 0; }
    if (random() < dt * 2.2) bit(1, [OVEN[0] + 0.15 + r1(0.5), OVEN[1] - 0.4, OVEN[2] + 0.15 + random() * 0.5], { v: [0.1 + r1(0.25), -0.15, 0.35 + random() * 0.5], drag: 0.4, life: 0.8 + random(), size: 0.018, c: [3.2, 1.1, 0.18], a: -1 });
    if (Dj()?.state.playing && random() < dt * 0.9) bit(6, [0, 0, 0], { flat: [((W.radioBox[0] + W.radioBox[2]) / 2 - 0.5) * V.w, (0.5 - W.radioBox[1]) * V.h + V.vmid, 36], v: [r1(0.25), 0, 0.5], life: 2, size: 0.12 });
    bits = bits.filter((b) => (b.age += dt) < b.life);
    for (const b of bits) { const q = b.flat || b.p, k = Math.exp(-b.drag * dt); b.v[2] += b.g * dt; b.v = b.v.map((x) => x * k); if (b.flat) { q[0] += b.v[0] * dt; q[1] += b.v[2] * dt; } else for (let i = 0; i < 3; i++) q[i] += b.v[i] * dt; if (b.floor && q[2] < b.floor) { q[2] = b.floor; b.v = [0, 0, 0]; b.age = max(b.age, b.life - 0.12); } b.turn += b.spin * dt; }
  }

  /* ---------- drawing ---------- */
  const flicker = () => 1 + 0.07 * sin(time * 7.1) * sin(time * 3.3) + 0.05 * sin(time * 12.7 + 2) + 0.03 * sin(time * 23.1);
  function placePie(out) {
    if (!pie) return; const k = smooth(pie.k ?? 1), o = { a: pie.a, b: pie.b, mix: smooth(pie.mix), cook: pie.cook, kind: 1 };
    if (pie.place === 'folk') {
      const r = cust.root(), h = M.at(r, [0, -1.12, 0.98 + cust.hop * 0.2]), p = [0, 1, 2].map((i) => mixn(pie.from[i], h[i], k)); out.push(P.pizza(p, 0.54, o, { stand: P.STAND, turn: M.rx(mixn(0.28, 0.42, k)), noShadow: true })); pie.p = p; return;
    }
    let p = pie.p, turn = null;
    if (pie.place === 'peel' && peel) { const { p: q, m } = onPeel(), s = PS; turn = M.axes([m[0] / s, m[1] / s, m[2] / s], [m[4] / s, m[5] / s, m[6] / s], [m[8] / s, m[9] / s, m[10] / s], [0, 0, 0]); turn = M.mul(turn, M.rz(-(peel.s.v.a + G.v.turn))); p = k < 1 && pie.from ? [0, 1, 2].map((i) => mixn(pie.from[i], q[i], k)) : q; }
    else if (pie.place === 'free') p = [0, 1, 2].map((i) => mixn(pie.from[i], pie.to[i], k));
    pie.p = p; const s = 1 + (pie.squash || 0); out.push(P.pizza(p, PIZZA_R * (2 - s), o, { turn, thick: s, glow: pie.place === 'free' && pie.to === undefined ? 0.2 : 0 }));
  }
  function scene() {
    const out = [], blobs = [];
    G.draw(out); blobs.push([G.x, G.y + 0.05, 0, 0.85, 0.62 * (1 - min(0.5, G.hop + G.base))]);
    if (peel) out.push({ mesh: P.GM.peel, pre: null, world: M.mul(G.root(), peelM()), mat: Stage.mats.wood });
    cat.draw(out); cust?.draw(out);
    if (dough?.disc) { const d = dough, t = M.all(M.move(...d.pos), M.rx(d.tilt[0]), M.ry(d.tilt[1]), M.rz(d.spin), M.size(d.r, d.r, d.r * 0.85)); out.push({ mesh: P.PIE, pre: null, world: t, mat: Stage.mats.dough, flop: d.flop }); if (d.pos[2] < 1.3) blobs.push([d.pos[0], d.pos[1], 0.8, 0.5, 0.35]); }
    else if (dough) { const d = dough, c = cos(-d.turn), n = sin(-d.turn), press = d.pushed > 0.1 ? ['L', 'R'].map((h) => { const q = G.palm?.[h] || d.pos, x = q[0] - d.pos[0], y = q[1] - d.pos[1]; return [x * c - y * n, x * n + y * c, 0.12 * d.pushed]; }) : []; out.push({ mesh: P.ball(d.r, d.flat, press), pre: null, world: M.all(M.move(...d.pos), M.size(1 / Math.sqrt(d.lv || 1), d.lv || 1, 1), M.rz(d.turn)), mat: Stage.mats.dough }); blobs.push([d.pos[0], d.pos[1], 0.8, d.r * 1.5, 0.45]); }
    placePie(out); if (pie?.place === 'bench') blobs.push([pie.p[0], pie.p[1] - 0.03, 0.8, 0.66, 0.4]);
    const B = bits.filter((b) => b.kind < 6).map((b) => { const [x, v, d] = b.flat ? [b.flat[0], b.flat[1], b.flat[2] ?? 37.5] : Stage.place(...b.p), k = b.age / b.life, fade = b.kind === 5 ? 1 : b.kind === 0 ? min(1, k * 6) * (1 - k) : min(1, (1 - k) * 2.2); return { x, v, d: d - (b.kind === 5 ? 0.12 : b.near), size: (b.size + b.grow * b.age) * (b.kind === 2 ? min(1, k * 7) : b.kind === 4 ? sin(k * PI) : 1), kind: b.kind, turn: b.kind === 2 ? b.turn + 0.2 * sin(b.age * 5) : b.turn, r: b.c[0], g: b.c[1], b: b.c[2], a: b.a * fade }; });
    return [out, blobs, B];
  }
  function draw() {
    if (!stage || !canvas?.isConnected) return;
    const [out, blobs, B] = scene(), L = W.spots[lit];
    const drawn = stage.frame(out, { time, fire: flicker(), blobs, bits: B, pick: L?.id || 0, pickAmt: litAmt * (0.86 + 0.14 * sin(time * 4)) });
    if (drawn && !canvas.classList.contains('on')) canvas.classList.add('on');
    paper();
  }
  /* words and the thought bubble lie over the picture, like paper */
  function paper() {
    const w = canvas.width, k = w / RW; if (top.width !== w || top.height !== canvas.height) { top.width = w; top.height = canvas.height; }
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, w, top.height); ctx.setTransform(k, 0, 0, k, 0, 0); ctx.imageSmoothingQuality = 'high';
    if (cust?.bubble) {
      const q = cust.bubble, s = cust.bye !== undefined ? max(0.01, cust.bye * (2 - cust.bye)) : q < 1 ? 1 - Math.exp(-7 * q) * cos(q * 11) : 1, [bx, by] = bubbleAt();
      ctx.save(); ctx.translate(bx, by + sin(time * 1.9) * 5); ctx.scale(s, s); ctx.rotate(0.02 * sin(time * 1.3));
      ctx.shadowColor = 'rgba(10,4,16,.55)'; ctx.shadowBlur = 26 * k; ctx.shadowOffsetY = 8 * k; const g = ctx.createRadialGradient(-20, -30, 10, 0, 0, 0.8 * U); g.addColorStop(0, '#fbe9c6'); g.addColorStop(1, '#e6bf85'); ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(0, 0, 0.72 * U, 0, 6.29); ctx.fill(); ctx.beginPath(); ctx.arc(-0.72 * U, 0.55 * U, 0.14 * U, 0, 6.29); ctx.fill(); ctx.beginPath(); ctx.arc(-0.95 * U, 0.78 * U, 0.08 * U, 0, 6.29); ctx.fill();
      ctx.shadowColor = 'transparent'; const w2 = 1.36 * U; if (cust.order.baked) ctx.drawImage(cust.order.baked, -w2 / 2, -w2 / 2, w2, w2); ctx.restore();
      if (hover === 'customer' || hover === 'bubble') tag(cust.order.p.name, bx, by - 0.92 * U);
    }
    if (label) { const [x, y] = px(BENCH[0], BENCH[1] - 0.6, 0), a = min(1, label.age * 5); tag(label.text, x, y + 30 - 10 * (1 - a), a); }
    for (const b of bits) if (b.kind === 6) { const [x, y] = flat(b.flat[0], b.flat[1]), a = min(1, b.age * 4) * (1 - b.age / b.life); ctx.globalAlpha = a; ctx.fillStyle = '#ffce7a'; ctx.font = '44px sans-serif'; ctx.fillText('♪', x + sin(b.age * 4) * 14, y); ctx.globalAlpha = 1; }
  }
  const bubbleAt = () => flat(min(cust.x + 1.45, 2.35), P.FV + 1.62);
  function tag(text, x, y, alpha = 1) {
    ctx.save(); ctx.globalAlpha = alpha; ctx.font = "40px 'Jersey 10', sans-serif"; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; const w = ctx.measureText(text).width + 36;
    ctx.fillStyle = 'rgba(28,13,20,.88)'; ctx.beginPath(); ctx.roundRect(x - w / 2, y - 26, w, 52, 14); ctx.fill(); ctx.fillStyle = '#ffdfa8'; ctx.fillText(text, x, y + 2); ctx.restore();
  }

  /* as sharp as the screen, and a little less so on a computer that cannot keep up */
  function fit() { const w = min(RW, Math.round((canvas.clientWidth * min(1.5, devicePixelRatio || 1) * quality) / 2) * 2); if (w > 0 && canvas.width !== w) stage.resize(w, Math.round((w * RH) / RW)); }
  function tick(t) {
    if (!canvas?.isConnected) { raf = 0; return; }
    raf = requestAnimationFrame(tick); const gap = t - last; last = t; if (!stage.ready) return;
    if (still()) { fit(); return; }
    /* sharpness follows the usual time between redraws over a second and a half, so one hiccup changes nothing, and it comes back */
    gaps.push(gap);
    if (t > since + 1500 && gaps.length > 3) {
      const usual = gaps.sort((a, b) => a - b)[gaps.length >> 1]; gaps = []; since = t;
      if (usual > 21) { good = 0; if (quality > 0.6) { if (quality < 1) tries++; quality = max(0.55, quality - (usual > 60 ? 0.45 : 0.15)); } else if (usual > 110 && ++strikes > 2) { tooSlow = true; fit(); pose(); draw(); return; } }
      else { strikes = 0; if (quality < 1 && ++good > 6 && tries < 3) { good = 0; quality = min(1, quality + 0.15); } }
    }
    fit(); step(min(0.05, gap / 1000)); draw();
  }

  /* ---------- what a pointer is over ---------- */
  const near = (x, y, [cx, cy], rx, ry) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1;
  function hit(fx, fy) {
    if (!G) return null; const x = fx * RW, y = fy * RH;
    if (pie && pie.place !== 'folk' && near(x, y, px(...pie.p), 0.6 * U, 0.36 * U)) return 'pizza';
    if (near(x, y, px(G.x, G.y, 1.15), 0.8 * U, 1.05 * U)) return 'gino';
    if (cust?.bubble && near(x, y, bubbleAt(), 0.75 * U, 0.75 * U)) return 'bubble';
    if (cust) { const q = cust.screen([0, 0, 1.0]); if (near(x, y, flat(q[0], q[1]), 0.8 * U, 0.95 * U)) return 'customer'; }
    const c = W.points.cat; if (near(x, y, px(c[0], c[1], c[2] + 0.25), 0.75 * U, 0.45 * U)) return 'cat';
    return null;
  }
  function poke(what) {
    if (what === 'cat') { petted = time; cat.s.to.purr = 1; cat.s.to.awake = 1; const c = W.points.cat; hearts([c[0] - 0.3, c[1], c[2] + 0.8], 3); cue('tap'); }
    else if (what === 'gino') { G.s.d.sq -= 2.6; G.s.d.jig += 1.2; G.s.d.hatX += 2; G.jump(1.6); if (G.head) hearts(G.head, 4); cue('tap'); }
    else { const o = what === 'pizza' ? pie?.order : cust?.order, p = o && (by(o.p.id) || o.p); if (p) detail(p); }
    if (still()) draw();
  }

  function begin() {
    canvas = document.createElement('canvas'); canvas.id = 'world'; canvas.setAttribute('aria-hidden', 'true'); top = document.createElement('canvas'); top.id = 'paper'; top.setAttribute('aria-hidden', 'true'); ctx = top.getContext('2d');
    stage = Stage.make(canvas); if (!stage) return false;
    P = Puppets(stage); G = P.gino(); G.x = NODES.prep[0]; G.y = NODES.prep[1]; G.base = lift(); G.settle(); cat = P.cat(W.points.cat);
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); canvas.classList.remove('on'); const old = canvas, box = canvas.parentNode; stage = null; cust = pie = dough = peel = label = story = null; bits = []; node = 'prep'; setTimeout(() => { if (box?.isConnected && begin()) { old.replaceWith(canvas); box.querySelector('#paper')?.replaceWith(top); wake(); } }, 600); });
    return true;
  }
  function pose() { /* nothing moves: one good moment to look at */
    story = null; cust = pie = dough = peel = null; bits = []; const p = nextPizza(); G.x = NODES.prep[0]; G.y = NODES.prep[1]; node = 'prep'; G.relax(); G.mood('joy'); G.hand('L', [0.98, -0.75, 1.75], { d: [0.2, -0.2, 1] }); G.to.tilt = 0.08; G.to.turn = 0; G.settle();
    cust = P.neighbour(names[0]); cust.x = WC; cust.umbrella = false; cust.mood('happy'); cust.s.snap(); cust.bubble = 0; if (p) { cust.order = prepare(p); }
  }
  function wake() { last = performance.now(); since = last + 1500; gaps = []; good = tries = strikes = 0; tooSlow = false; stage.loading.then(() => { if (!stage) return; fit(); if (still()) { pose(); draw(); } }); if (!raf) raf = requestAnimationFrame(tick); }

  return {
    /* el is a place holder in the page; the same live canvas is put there every time the kitchen is opened */
    mount(el) { if (!stage && !begin()) { el.remove(); return; } el.replaceWith(canvas); canvas.nextElementSibling.after(top); wake(); },
    light(k) { if (k || lit) lit = k || ''; if (still()) { litAmt = lit ? 1 : 0; draw(); } },
    over(fx, fy) { hover = hit(fx, fy); return hover; },
    hit, poke,
    /* for the tests: run the story forward without waiting */
    skip(seconds, small = 1 / 30, blind) { for (let t = 0; t < seconds - 1e-6; t += small) { step(small); if (t + small < seconds - 1e-6) scene(); } if (!blind) { fit(); draw(); } },
    get ready() { return !!stage?.ready; }, get sharpness() { return quality; }, get trouble() { return stage?.gl.getError() || 0; }, get gino() { return G; },
    get state() { return { doing, x: G?.x, y: G?.y, customer: cust?.name || null, order: cust?.order?.p.name || null, stages: cust?.order?.stages.length || 0, onBench: pie?.place === 'bench', inOven: pie?.place === 'free' && pie.to?.[0] === OVEN[0], holding: pie?.place === 'peel', feeling: G?.feeling }; },
  };
})();
