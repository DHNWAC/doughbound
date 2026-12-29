/* Doughbound sound: short effects, the room, and the radio.
 * Classic script, no dependencies, works from file://. Load after sounds-data.js.
 *
 *   DoughSound.init(savedPrefs, prefs => save(prefs))   // everything plays unless muted was saved
 *   DoughSound.toggleMute()          one switch for music, fire and kitchen sounds
 *   DoughSound.play('page')          one short sound
 *   DoughSound.set({ music: true })  change any setting; the save callback is told
 *   DoughSound.ring()  .hush()       timer bell, repeating until answered
 *   DoughSound.playTrack('wood-smoke')  .skip()   choose a tune, or the next one
 *   DoughSound.onChange(fn)          fn({ ...prefs, playing, track }) for the radio and the buttons
 *
 * Clicks on buttons get a soft tap by themselves. If the click also plays something
 * more specific, the tap is dropped. data-sound="page" picks a sound for an element,
 * data-sound="none" silences it.
 */
(() => {
  'use strict';
  const TRACKS = [
    { file: 'after-closing', title: 'After Closing' },
    { file: 'midnight-dough', title: 'Midnight Dough' },
    { file: 'wood-smoke', title: 'Wood Smoke' },
    { file: 'one-more-slice', title: 'One More Slice' },
    { file: 'rain-on-the-awning', title: 'Rain on the Awning' },
    { file: 'basil-on-the-sill', title: 'Basil on the Sill' },
    { file: 'little-trattoria', title: 'Little Trattoria' },
    { file: 'flour-dust', title: 'Flour Dust' },
  ];
  const FAR = ['far-plate', 'far-cup', 'far-cutlery', 'far-bottles', 'far-chair', 'far-scooter'];
  const CLICKABLE = 'button, a[href], [role=button], summary, input[type=checkbox], input[type=radio], [data-sound]';
  const MUSIC = 0.45, ROOM = 0.5;
  const here = (document.currentScript?.src || location.href).replace(/[^/]*$/, '');
  const pick = (a) => a[Math.floor(Math.random() * a.length)];
  const between = (a, b) => a + Math.random() * (b - a);

  let prefs = { effects: true, room: true, music: true, muted: false, level: 0.8 };
  let musicPath = here + 'music/';
  let save = () => {};
  const listeners = new Set();
  let ctx, master, bus, roomGain, fire, farTimer, awake = false;
  let blocked = false, unblockedAt = -1e9; // the browser may hold music back until the first click
  let pendingTap = 0, ringTimer = 0, rings = 0;
  const decoded = new Map(), families = {}, lastVariant = {};

  for (const key of Object.keys(window.DOUGH_SOUND_DATA || {})) {
    const family = key.replace(/-\d+$/, '');
    (families[family] ??= []).push(key);
  }

  const loud = () => (prefs.muted ? 0 : prefs.level);
  function context() {
    if (ctx) return ctx;
    const Ctx = window.AudioContext;
    if (!Ctx) return null;
    ctx = new Ctx({ latencyHint: 'interactive' });
    master = ctx.createGain();
    master.gain.value = loud();
    // A safety net: overlapping sounds can never add up to something harsh.
    const limit = ctx.createDynamicsCompressor();
    limit.threshold.value = -8;
    limit.ratio.value = 12;
    limit.attack.value = 0.002;
    limit.release.value = 0.15;
    master.connect(limit).connect(ctx.destination);
    bus = ctx.createGain();
    bus.connect(master);
    roomGain = ctx.createGain();
    roomGain.gain.value = 0;
    roomGain.connect(master);
    return ctx;
  }

  function buffer(key) {
    if (!decoded.has(key)) {
      const raw = atob(window.DOUGH_SOUND_DATA[key]);
      const bytes = Uint8Array.from(raw, (c) => c.charCodeAt(0));
      decoded.set(key, context().decodeAudioData(bytes.buffer).catch(() => null));
    }
    return decoded.get(key);
  }

  function glide(param, value, seconds) {
    const t = ctx.currentTime;
    param.cancelScheduledValues(t);
    param.setValueAtTime(param.value, t);
    param.linearRampToValueAtTime(value, t + seconds);
  }

  // --- short sounds ------------------------------------------------------
  async function play(name, { gain = 1, force = false } = {}) {
    clearTimeout(pendingTap);
    pendingTap = 0;
    if (prefs.muted || !(prefs.effects || force) || !families[name] || !context()) return;
    ctx.resume();
    const set = families[name];
    const choices = set.length > 1 ? set.filter((k) => k !== lastVariant[name]) : set;
    const key = (lastVariant[name] = pick(choices));
    const buf = await buffer(key);
    if (!buf) return;
    const src = ctx.createBufferSource(), g = ctx.createGain();
    src.buffer = buf;
    const steady = name === 'bell' || name === 'turn' || name === 'counter-bell'; // a bell never changes its note
    src.playbackRate.value = steady ? 1 : between(0.97, 1.03);
    g.gain.value = gain * (steady ? 1 : between(0.85, 1.05));
    src.connect(g).connect(bus);
    src.start();
    if (name === 'bell' || name === 'turn') duck();
  }

  function onClick(e) {
    wake();
    const el = e.target.closest?.(CLICKABLE);
    if (!el || el.disabled) return;
    const own = el.closest('[data-sound]')?.dataset.sound;
    if (own === 'none') return;
    clearTimeout(pendingTap);
    // Waits for the click's own handlers. play() inside them cancels this one.
    pendingTap = setTimeout(() => play(own && families[own] ? own : 'tap'), 0);
  }

  function ring({ every = 6000, times = 10 } = {}) {
    hush();
    rings = times;
    const go = () => {
      play('bell', { force: true });
      if (--rings > 0) ringTimer = setTimeout(go, every);
    };
    go();
  }
  function hush() {
    clearTimeout(ringTimer);
    ringTimer = rings = 0;
  }

  // --- the room ----------------------------------------------------------
  async function room() {
    if (!awake || !context()) return;
    if (!prefs.room) {
      if (fire) glide(roomGain.gain, 0, 0.6);
      clearTimeout(farTimer);
      farTimer = 0;
      return;
    }
    if (!fire && families.embers) {
      fire = [];
      for (const [name, length] of [['embers', 60], ['crackle', 47], ['rain', 53]]) {
        const buf = await buffer(name);
        if (!buf) continue;
        const src = ctx.createBufferSource();
        src.buffer = buf;
        src.loop = true; // each clip ends with a copy of its first 2 s, so this join is exact
        src.loopStart = 1;
        src.loopEnd = 1 + length;
        src.connect(roomGain);
        src.start(0, between(1, length));
        fire.push(src);
      }
    }
    if (!prefs.room) return;
    glide(roomGain.gain, ROOM, 2.5);
    if (!farTimer) farTimer = setTimeout(far, between(15000, 40000));
  }
  async function far() {
    if (!prefs.room) return;
    const set = FAR.filter((k) => families[k] && k !== lastVariant.far);
    const key = (lastVariant.far = pick(set));
    const buf = key && (await buffer(key));
    if (buf && prefs.room) {
      const src = ctx.createBufferSource(), pan = ctx.createStereoPanner(), g = ctx.createGain();
      src.buffer = buf;
      src.playbackRate.value = between(0.94, 1.04);
      g.gain.value = between(0.22, 0.42);
      pan.pan.value = between(-0.8, 0.8);
      src.connect(g).connect(pan).connect(roomGain);
      src.start();
    }
    farTimer = setTimeout(far, between(35000, 110000));
  }

  // --- the radio ---------------------------------------------------------
  // A media element, not Web Audio: pages opened from file:// may not read audio files into Web Audio.
  let deck, queue = [], lastTrack, gapTimer, fadeTimer, level = 0, ducked = 1, duckTimer;
  const apply = () => { if (deck) deck.volume = Math.min(1, Math.max(0, level * ducked * MUSIC * loud())); };
  function fade(to, ms, done) {
    clearInterval(fadeTimer);
    const from = level, t0 = performance.now();
    fadeTimer = setInterval(() => {
      const k = Math.min(1, (performance.now() - t0) / ms);
      level = from + (to - from) * k;
      apply();
      if (k === 1) { clearInterval(fadeTimer); done?.(); }
    }, 30);
  }
  function duck() {
    clearTimeout(duckTimer);
    ducked = 0.35;
    apply();
    if (prefs.room && ctx) glide(roomGain.gain, ROOM * 0.4, 0.1);
    duckTimer = setTimeout(() => {
      ducked = 1;
      apply();
      if (prefs.room && ctx) glide(roomGain.gain, ROOM, 1.2);
    }, 2600);
  }
  function nextTrack() {
    if (!queue.length) {
      queue = TRACKS.map((t) => [Math.random(), t]).sort((a, b) => a[0] - b[0]).map((x) => x[1]);
      if (queue[0] === lastTrack) queue.push(queue.shift());
    }
    return (lastTrack = queue.shift());
  }
  function start(track = nextTrack(), misses = 0) {
    clearTimeout(gapTimer);
    if (!prefs.music) return;
    if (!deck) {
      deck = new Audio();
      deck.preload = 'auto';
      deck.addEventListener('ended', () => {
        tell();
        gapTimer = setTimeout(() => start(), between(1500, 3500));
      });
    }
    lastTrack = track;
    deck.onerror = () => { if (misses < TRACKS.length) start(undefined, misses + 1); else tell(); };
    deck.src = musicPath + track.file + '.ogg';
    level = 0;
    apply();
    deck.play().then(
      () => { blocked = false; fade(1, 1400); tell(); },
      (err) => { blocked = err?.name === 'NotAllowedError'; tell(); }, // tried again on the next click
    );
  }
  function radio() {
    if (prefs.music) {
      if (deck && deck.src && !deck.ended && deck.paused && deck.currentTime > 0) deck.play().then(() => { fade(1, 900); tell(); }, tell);
      else if (deck && !deck.paused) fade(1, 900); // switched back on while fading out
      else if (!deck || !deck.src || deck.paused) start();
    } else {
      clearTimeout(gapTimer);
      if (deck && !deck.paused) fade(0, 500, () => { deck.pause(); tell(); });
    }
  }
  function skip() {
    if (!prefs.music) return set({ music: true });
    if (deck && !deck.paused) fade(0, 350, () => start());
    else start();
  }

  function playTrack(file) {
    const track = TRACKS.find((t) => t.file === file);
    if (!track) return;
    wake();
    if (prefs.muted || !prefs.music) set({ muted: false, music: true });
    if (deck && !deck.paused) fade(0, 350, () => start(track));
    else start(track);
  }

  // --- settings ----------------------------------------------------------
  const state = () => ({ ...prefs, playing: !!deck && !deck.paused && !deck.ended && prefs.music && !prefs.muted, track: lastTrack?.title || '', file: lastTrack?.file || '' });
  function tell() { for (const fn of listeners) fn(state()); }
  function set(change) {
    const before = prefs;
    prefs = { ...prefs, ...change };
    prefs.level = Math.min(1, Math.max(0, Number(prefs.level) || 0));
    if (ctx) glide(master.gain, loud(), 0.15);
    apply();
    if (before.music !== prefs.music && awake) play(prefs.music ? 'on' : 'off');
    if (before.room !== prefs.room) room();
    if (before.music !== prefs.music) radio();
    save({ ...prefs });
    tell();
  }
  function wake() {
    // Browsers allow sound only after the first click or key press.
    if (blocked && prefs.music) {
      blocked = false;
      unblockedAt = performance.now();
      start(lastTrack);
    }
    if (awake) return;
    awake = true;
    if (!context()) return;
    ctx.resume();
    for (const k of ['tap-1', 'tap-2', 'tap-3', 'bell']) if (window.DOUGH_SOUND_DATA?.[k]) buffer(k);
    room();
    radio();
  }
  function init(initial = {}, onSave, options = {}) {
    prefs = { ...prefs, ...initial };
    /* music, fire and kitchen sounds always play together; the one switch is "muted" (older copies remembered musicOff) */
    prefs.muted = initial.muted ?? initial.musicOff === true;
    prefs.effects = prefs.room = prefs.music = true;
    delete prefs.musicOff;
    if (onSave) save = onSave;
    if (options.musicPath) musicPath = options.musicPath;
    document.addEventListener('click', onClick, true);
    document.addEventListener('keydown', wake, { capture: true });
    tell();
    if (prefs.music) start(); // a new random order each time the app opens
  }

  window.DoughSound = {
    init, play, set, ring, hush, skip, playTrack,
    toggleMute: () => {
      if (!prefs.muted && performance.now() - unblockedAt < 600) return; // that click was what let the sound start
      set({ muted: !prefs.muted });
    },
    onChange: (fn) => { listeners.add(fn); fn(state()); return () => listeners.delete(fn); },
    get state() { return state(); },
    names: Object.keys(families),
    tracks: TRACKS.map((t) => ({ ...t })),
  };
})();
