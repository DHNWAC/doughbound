'use strict';
/* The website's front door: "Continue as guest" or "Continue as Me". The copy opened from disk has no door.
   A guest never opens the saved kitchen and nothing they do is kept. Me signs in once and this browser remembers.
   It is a door, not a vault: it keeps visitors out of the way, it does not encrypt what the browser has saved. */
const Door = (() => {
  const KEY = 'doughbound-me';
  const web = /^https?:$/.test(location.protocol) && !window.NO_GATE;
  const remembered = () => { try { return localStorage.getItem(KEY) === 'yes'; } catch { return false; } };
  const remember = (yes) => { try { localStorage.setItem(KEY, yes ? 'yes' : 'no'); } catch {} };
  let me = false;

  function open() {
    if (!web) return Promise.resolve();
    return new Promise((done) => {
      const box = document.createElement('div');
      box.id = 'door';
      box.setAttribute('role', 'dialog');
      box.setAttribute('aria-modal', 'true');
      box.setAttribute('aria-label', 'Come in to Doughbound');
      document.body.append(box);
      const behind = $$('#bar, #main, .skip');
      for (const el of behind) el.inert = true;
      let signing = false, problem = '', busy = false, name = '';

      const enter = (asMe) => {
        me = asMe;
        store.guest = !asMe;
        for (const el of behind) el.inert = false;
        box.hidden = true;
        render(box, () => '');
        done();
      };
      async function signIn(e) {
        if (busy) return;
        const form = e.target, password = form.elements.password.value;
        name = form.elements.username.value;
        busy = true; problem = ''; draw();
        let status = 0;
        try { status = (await fetch('/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username: name, password }) })).status; } catch {}
        busy = false;
        if (status === 200) { remember(true); return enter(true); }
        problem = status === 401 ? 'That username or password is not right.' : status === 503 ? 'Signing in is not set up yet. You can still continue as guest.' : 'Could not check that just now. Try again in a moment.';
        draw();
        box.querySelector('#door-pass')?.focus();
      }
      function draw() {
        render(box, () => html`<div class="paper">${ginoFace()}<h1>Doughbound</h1>${signing ? html`<form${onSubmit(signIn)}>
            <label class="field"><span class="lab">Username</span><span class="box"><input id="door-name" name="username" value="${name}" autocomplete="username" autocapitalize="none" spellcheck="false" required></span></label>
            <label class="field"><span class="lab">Password</span><span class="box"><input id="door-pass" name="password" type="password" autocomplete="current-password" required></span></label>
            ${problem && html`<p class="note bad" role="alert"><span>${problem}</span></p>`}
            <button type="submit" class="btn gold big full" ${busy ? raw('disabled') : ''}><span>${busy ? 'Checking' : 'Sign in'}</span></button>
            ${btn('Back', () => { signing = false; problem = ''; draw(); }, { cls: 'full' })}</form>`
          : html`<p>A cosy pizza night planner.</p>
            ${btn('Continue as Me', () => { if (remembered()) return enter(true); signing = true; draw(); box.querySelector('#door-name').focus(); }, { cls: 'gold big full' })}
            ${btn('Continue as guest', () => enter(false), { cls: 'big full' })}
            <p class="tiny">As a guest you can use everything, but nothing is kept once you close or reload the page.</p>`}</div>`);
      }
      draw();
    });
  }
  return { open, web, get me() { return me; }, leave() { if (me) remember(false); location.reload(); } };
})();
