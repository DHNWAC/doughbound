/* Checks the sign-in for "Continue as Me". The username and password live in the Vercel project's
   environment variables (ME_USERNAME and ME_PASSWORD), never in this repository.
   Nothing private sits behind it yet: what you save stays in your own browser. */
const { createHash, timingSafeEqual } = require('node:crypto');

const same = (a, b) => timingSafeEqual(createHash('sha256').update(a).digest(), createHash('sha256').update(b).digest());

module.exports = (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') { res.setHeader('Allow', 'POST'); return res.status(405).json({ ok: false }); }
  const { ME_USERNAME, ME_PASSWORD } = process.env;
  if (!ME_USERNAME || !ME_PASSWORD) return res.status(503).json({ ok: false });
  let username = '', password = '';
  try { username = String(req.body?.username ?? ''); password = String(req.body?.password ?? ''); } catch { return res.status(400).json({ ok: false }); }
  const name = same(username.trim().toLowerCase(), ME_USERNAME.trim().toLowerCase()), word = same(password, ME_PASSWORD);
  return res.status(name && word ? 200 : 401).json({ ok: name && word });
};
