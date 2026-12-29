'use strict';
/* Saving. Same database and same main record as the first version of the app, so nothing has to be moved.
   Extra records sit beside it: rev (spots a second window), undo (what a restore replaced), before2 (your data as it was
   before this version first touched it) and day-0..6 (one automatic copy for each day of the week, photos left out). */

const BackupError = class extends Error {};
const clean = (() => {
  const BAD = new Set(['__proto__', 'constructor', 'prototype', 'toString', 'valueOf', 'hasOwnProperty']);
  const obj = (x) => x !== null && typeof x === 'object' && !Array.isArray(x), arr = (x) => (Array.isArray(x) ? x : []);
  const str = (x, max = 4000) => (typeof x === 'string' ? x : typeof x === 'number' && isFinite(x) ? String(x) : '').replace(/\u0000/g, '').slice(0, max);
  const num = (x, d = 0, lo = 0, hi = 1e9) => { const n = typeof x === 'string' && x.trim() === '' ? NaN : Number(x); return Number.isFinite(n) && typeof x !== 'boolean' && x !== null ? Math.min(hi, Math.max(lo, n)) : d; };
  const maybe = (x, lo = 0, hi = 1e9) => { const n = num(x, NaN, lo, hi); return Number.isNaN(n) ? undefined : n; };
  const pick = (x, list, d) => (list.includes(x) ? x : d);
  const date = (x, d) => { const s = str(x, 40); return /^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(s) && !isNaN(new Date(s)) ? s.slice(0, 16) : d; };
  const id = (x) => { const s = str(x, 80); return /^[\w-]+$/.test(s) ? s : ''; };
  const web = (x) => { const s = str(x, 1000); return /^https?:\/\/[^\s"'<>]+$/i.test(s) ? s : ''; };
  const photo = (x) => (typeof x === 'string' && x.length < 6e6 && /^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/]+=*$/.test(x) ? x : '');
  const pairs = (a) => arr(a).filter((x) => Array.isArray(x) && str(x[0], 120).trim() && num(x[1]) > 0).map((x) => [str(x[0], 120).trim(), num(x[1], 0, 0, 1e6)]);
  const drop = (o) => { for (const k of Object.keys(o)) if (o[k] === undefined) delete o[k]; return o; };
  const map = (x, f) => { const o = {}; if (obj(x)) for (const [k, v] of Object.entries(x)) if (!BAD.has(k) && k.length < 121) { const y = f(v, k); if (y !== undefined) o[k] = y; } return o; };
  const tuple = (z) => (Array.isArray(z) && num(z[0]) > 0 ? [num(z[0], 100, 0.01), ...Array.from({ length: 9 }, (_, j) => num(z[j + 1])), str(z[10], 120), str(z[11], 200), web(z[12])] : undefined);
  const recipe = (p) => { if (!obj(p) || !id(p.id)) return null; return { id: id(p.id), name: str(p.name, 160) || 'Untitled pizza', shop: str(p.shop, 160) || 'My kitchen', city: str(p.city, 160), style: str(p.style, 80) || 'Personal', url: web(p.url), kind: str(p.kind, 160), notes: str(p.notes), finish: str(p.finish, 600), ingredients: pairs(p.ingredients) }; };
  function dough(d) {
    const b = base();
    if (!obj(d)) return b;
    const out = {
      title: str(d.title, 160) || b.title, flour: str(d.flour, 120) || b.flour, flour2: str(d.flour2, 120) || b.flour2, blend: num(d.blend, 0, 0, 100), weight: num(d.weight, b.weight, 20, 5000), count: Math.round(num(d.count, 6, 1, 200)), h: num(d.h, 62.5, 30, 120), salt: num(d.salt, 2, 0, 8), oil: num(d.oil, 0, 0, 30),
      yeast: pick(d.yeast, ['Instant dry yeast', 'Active dry yeast', 'Fresh yeast', 'Starter'], b.yeast), dose: num(d.dose, 0.15, 0, 10), starter: num(d.starter, 20, 1, 50), calc: pick(d.calc, ['House rule', 'Estimate', 'Manual'], 'House rule'), room: num(d.room, 25, 1, 45), cold: num(d.cold, 0, 0, 168), fridge: num(d.fridge, 4, 0, 20), hours: num(d.hours, 23, 1, 200), method: pick(d.method, ['Bulk', 'Balls'], 'Bulk'), proof: num(d.proof, 6, 0, 48), mix: pick(d.mix, ['Hand', 'Stand mixer'], 'Hand'), target: num(d.target, 24, 5, 40), ft: num(d.ft, 23, -5, 45), water: num(d.water, 5, 0, 60), friction: num(d.friction, 4, 0, 40), time: date(d.time, b.time), pre: num(d.pre, 0, 0, 90), preH: num(d.preH, 100, 20, 150), preTime: num(d.preTime, 12, 0, 72), mode: pick(d.mode, ['Flour weight', 'Ball weight'], 'Flour weight'), grams: num(d.grams, 1000, 10, 100000),
    };
    if (num(d.loss) > 0) out.loss = num(d.loss, 0, 0, 20);
    return out;
  }
  const frozen = (f) => (obj(f) && id(f.id) ? { id: id(f.id), d: dough(f.d), date: date(f.date, stamp(Date.now())), cost: num(f.cost) } : null);
  function night(n) {
    if (!obj(n) || !id(n.id)) return null;
    const done = n.done === true, d = dough(n.d);
    const line = arr(n.line).filter((l) => obj(l) && id(l.id)).map((l) => {
      const snap = l.snapshot ? recipe({ ...l.snapshot, id: l.snapshot.id || l.id }) : null;
      return drop({
        id: id(l.id), rate: num(l.rate, 0, 0, 10), note: str(l.note), temp: str(l.temp, 40), photo: photo(l.photo), cooked: l.cooked === true, lock: l.lock === true || undefined, secs: maybe(l.secs, 0, 7200), name: str(l.name, 160) || undefined,
        mod: Array.isArray(l.mod) ? pairs(l.mod) : undefined, snapshot: snap || (done ? recipe(by(l.id) || lost(l.id, l.name)) : undefined), price: done ? num(l.price) : maybe(l.price), nut: Array.isArray(l.nut) ? Array.from({ length: 8 }, (_, j) => num(l.nut[j])) : undefined,
        prices: Array.isArray(l.prices) ? l.prices.filter((x) => Array.isArray(x) && str(x[0])).map((x) => [str(x[0], 120), num(x[1]), num(x[2])]) : done ? [] : undefined,
      });
    });
    const t = arr(n.target), fz = n.frozen ? frozen(n.frozen) : null, gasPaid = done ? num(n.gasPaid) : undefined;
    return drop({
      id: id(n.id), name: str(n.name, 160) || 'Pizza night', date: date(n.date, d.time), people: Math.max(1, Math.round(num(n.people, 1, 1, 500))), count: Math.max(1, Math.round(num(n.count, line.length || 1, 1, 64))), d, target: [0, 1, 2].map((j) => Math.round(num(t[j], 0, 0, 64))), budget: num(n.budget), types: Math.round(num(n.types, 0, 0, 200)), fresh: n.fresh === true, line,
      checks: map(n.checks, (v) => (v ? true : undefined)), home: map(n.home, (v) => (v ? true : undefined)), swap: map(n.swap, (v) => str(v, 120) || undefined), notes: str(n.notes, 20000), temp: str(n.temp, 40) || undefined, aim: num(n.aim, 0, 0, 1e5) || undefined, quick: n.quick === true || undefined, source: str(n.source, 200) || undefined, frozen: fz || undefined, ready: pick(n.ready, ['under', 'right', 'over'], undefined), gasBefore: maybe(n.gasBefore, 0, 100), gasAfter: maybe(n.gasAfter, 0, 100), closed: date(n.closed, undefined),
      clock: obj(n.clock) && num(n.clock.at) > 0 ? { at: num(n.clock.at, 0, 0, 1e14), secs: num(n.clock.secs, 90, 1, 7200), kind: pick(n.clock.kind, ['bake', 'heat', 'plain'], 'plain') } : undefined,
      gas: maybe(n.gas, 0, 100), gasPaid, total: done ? num(n.total, num(gasPaid) + sum(line.map((l) => l.price || 0))) : undefined, done: done || undefined,
    });
  }
  const once = (a) => { const seen = new Set(); return a.filter((x) => x && !seen.has(x.id) && seen.add(x.id)); };
  /* strict = a file someone chose, so refuse anything that is not ours. Not strict = our own database, so keep all we can. */
  return function clean(z, strict = false) {
    const fail = (m) => { throw new BackupError(m); };
    if (!obj(z)) fail('That file is not a Doughbound backup.');
    if (strict) {
      if (z.version !== 1) fail('That file is not a Doughbound backup, or it is from a version this app does not know.');
      for (const k of ['recipes', 'nights', 'priceLog', 'logs', 'frozen', 'favs', 'saved', 'gear']) if (!Array.isArray(z[k])) fail('That backup is damaged: the "' + k + '" part is missing.');
      if (!obj(z.products)) fail('That backup is damaged: the prices are missing.');
    }
    const b = blank(), lost_ = { nights: 0, recipes: 0, photos: 0 };
    const recipes = once(arr(z.recipes).map(recipe)), nights = once(arr(z.nights).map(night));
    lost_.recipes = arr(z.recipes).length - recipes.length;
    lost_.nights = arr(z.nights).length - nights.length;
    lost_.photos = sum(arr(z.nights).filter(obj).map((n) => arr(n.line).filter((l) => obj(l) && l.photo).length)) - sum(nights.map((n) => n.line.filter((l) => l.photo).length));
    if (strict && (lost_.nights || lost_.recipes)) fail('That backup is damaged: ' + [lost_.nights && lost_.nights + ' of its nights', lost_.recipes && lost_.recipes + ' of its recipes'].filter(Boolean).join(' and ') + ' cannot be read. Nothing was changed.');
    const s = {
      version: 1, favs: [...new Set(arr(z.favs).map(id).filter(Boolean))], recipes, nights, products: map(z.products, tuple),
      logs: arr(z.logs).filter(obj).map((l) => drop({ d: dough(l.d), date: date(l.date, stamp(Date.now())), title: str(l.title, 160), dough: num(l.dough, 0, -10, 90), stone: num(l.stone, 0, 0, 800), rate: num(l.rate, 0, 0, 10), notes: str(l.notes, 20000), ready: pick(l.ready, ['under', 'right', 'over'], undefined) })),
      priceLog: arr(z.priceLog).filter((l) => obj(l) && tuple(l.old) && tuple(l.z)).map((l) => ({ k: str(l.k, 120), date: date(l.date, stamp(Date.now())), old: tuple(l.old), z: tuple(l.z) })),
      saved: arr(z.saved).filter(obj).map(dough), frozen: once(arr(z.frozen).map(frozen)), likes: str(z.likes, 600), dislikes: str(z.dislikes, 600), sound: z.sound !== false, ambience: z.ambience === true, gas: num(z.gas, b.gas), kg: num(z.kg, b.kg, 0.1), preferred: str(z.preferred, 120) || b.preferred,
      gear: arr(z.gear).filter(obj).map((g) => ({ name: str(g.name, 160), cost: num(g.cost) })), lab: obj(z.lab) ? dough(z.lab) : null,
      sauces: arr(z.sauces).filter((x) => Array.isArray(x) && str(x[0]).trim() && !BAD.has(str(x[0])) && num(x[1]) > 0).map((x) => [str(x[0], 120).trim(), num(x[1], 100, 0.1), pairs(x[2]), str(x[3])]),
      diet: map(z.diet, (v) => (typeof v === 'string' && /^[pmfsdreznghbau?]*$/.test(v) ? v : undefined)), house: obj(z.house) ? { cool: num(z.house.cool, 1.5, 0, 50), warm: num(z.house.warm, 0.75, 0, 50), at: num(z.house.at, 26, 10, 45) } : b.house,
      turnEvery: num(z.turnEvery, 25, 5, 300), bakeFor: num(z.bakeFor, 90, 20, 1800), bigText: z.bigText === true, calm: z.calm === true, hidePrices: z.hidePrices === true,
    };
    if (obj(z.audio)) s.audio = { effects: z.audio.effects !== false, room: z.audio.room !== false, music: z.audio.music === true, level: num(z.audio.level, 0.8, 0, 1), ...(typeof z.audio.muted === 'boolean' ? { muted: z.audio.muted } : z.audio.musicOff === true && { musicOff: true }) };
    Object.defineProperty(s, '_lost', { value: lost_, enumerable: false });
    return s;
  };
})();

const store = {
  db: null, rev: 0, state: 'opening', timer: 0, dirty: false, guest: false, onChange: () => {},
  set(state) { if (this.state !== state) { this.state = state; this.onChange(state); } },
  /* one transaction, promised */
  tx(mode, fn) {
    return new Promise((ok, no) => {
      if (!this.db) return no(new Error('closed'));
      let out;
      const t = this.db.transaction('app', mode);
      t.oncomplete = () => ok(out);
      t.onabort = t.onerror = () => no(t.error || new Error('failed'));
      fn(t.objectStore('app'), (v) => (out = v), t);
    });
  },
  get(k) { return this.tx('readonly', (s, set) => { const r = s.get(k); r.onsuccess = () => set(r.result); }); },
  async open() {
    /* a guest on the website: the saved kitchen is never opened, so nothing can be read from it or written to it */
    if (this.guest) return this.set('guest');
    try {
      this.db = await new Promise((ok, no) => {
        const o = indexedDB.open('Doughbound', 1);
        o.onupgradeneeded = () => { if (!o.result.objectStoreNames.contains('app')) o.result.createObjectStore('app'); };
        o.onsuccess = () => ok(o.result);
        o.onerror = () => no(o.error);
        o.onblocked = () => no(new Error('blocked'));
      });
      this.db.onversionchange = () => this.db.close();
      const [main, rev, before] = [await this.get('main'), await this.get('rev'), await this.get('before2')];
      this.rev = rev || 0;
      if (main) {
        if (!before && !rev) await this.tx('readwrite', (s) => s.put({ at: Date.now(), data: main }, 'before2'));
        S = clean(main);
      }
      this.set('saved');
      navigator.storage?.persist?.().catch(() => {});
    } catch (e) { console.error(e); this.set('off'); }
  },
  /* Quick typing is gathered into one write. Leaving the page writes at once. */
  save(now = false) {
    if (this.guest) return;
    this.dirty = true;
    if (this.state === 'off' || this.state === 'clash') return;
    this.set('saving');
    clearTimeout(this.timer);
    if (now) return this.flush();
    this.timer = setTimeout(() => this.flush(), 350);
  },
  /* one write at a time, or the second would mistake the first for another window */
  flush() { return (this.queue = (this.queue || Promise.resolve()).then(() => this.write())); },
  async write() {
    clearTimeout(this.timer);
    if (!this.dirty || !this.db || this.state === 'clash') return;
    this.dirty = false;
    const copy = S;
    let clash = false;
    try {
      await this.tx('readwrite', (s, _, t) => {
        const r = s.get('rev');
        r.onsuccess = () => {
          if ((r.result || 0) !== this.rev) { clash = true; t.abort(); return; }
          try { s.put(copy, 'main'); s.put(this.rev + 1, 'rev'); } catch (e) { t.abort(); }
        };
      });
      this.rev++;
      if (!this.dirty) this.set('saved');
      this.daily();
    } catch (e) {
      this.dirty = true;
      this.set(clash ? 'clash' : 'full');
    }
  },
  async daily() {
    const day = new Date().getDay(), today = stamp(Date.now()).slice(0, 10);
    if (this.day === today) return;
    this.day = today;
    try {
      const old = await this.get('day-' + day);
      if (old && old.on === today) return;
      const light = clone(S);
      for (const n of light.nights) for (const l of n.line) l.photo = '';
      await this.tx('readwrite', (s) => s.put({ on: today, at: Date.now(), data: light }, 'day-' + day));
    } catch {}
  },
  async copies() {
    const out = [];
    for (let j = 0; j < 7; j++) { const c = await this.get('day-' + j).catch(() => null); if (c) out.push({ key: 'day-' + j, at: c.at, nights: c.data.nights.length, light: true }); }
    const u = await this.get('undo').catch(() => null), b = await this.get('before2').catch(() => null);
    if (u) out.push({ key: 'undo', at: u.at, nights: (u.data.nights || []).length });
    if (b) out.push({ key: 'before2', at: b.at, nights: (b.data.nights || []).length });
    return out.sort((x, y) => y.at - x.at);
  },
  /* Swaps in a whole new state. The old one is kept under "undo", and put back if the write fails. */
  async replace(next) {
    const old = S;
    await this.flush();
    if (this.state === 'clash') throw new Error('clash');
    if (this.db) {
      await this.tx('readwrite', (s, _, t) => {
        const r = s.get('rev');
        r.onsuccess = () => {
          if ((r.result || 0) !== this.rev) return t.abort();
          try { s.put({ at: Date.now(), data: old }, 'undo'); s.put(next, 'main'); s.put(this.rev + 1, 'rev'); } catch { t.abort(); }
        };
      });
      this.rev++;
      this.dirty = false;
      this.set('saved');
    }
    S = next;
  },
  async reload() {
    const [main, rev] = [await this.get('main'), await this.get('rev')];
    if (main) S = clean(main);
    this.rev = rev || 0;
    this.dirty = false;
    this.state = '';
    this.set('saved');
  },
  /* Coming back to this window: pick up what another window saved, unless we have changes of our own. */
  async wake() {
    if (!this.db || this.dirty || this.state === 'clash') return false;
    const rev = await this.get('rev').catch(() => this.rev);
    if ((rev || 0) === this.rev) return false;
    await this.reload();
    return true;
  },
};
const save = (now) => store.save(now);
