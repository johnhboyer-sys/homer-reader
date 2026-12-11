#!/usr/bin/env node
// Screenshots for the Start Here guide (app/src/pages/start/index.astro):
// the reader's own screens, in both themes, cut to the part each entry is
// about (John, 2026-12-11: "let's use screen shots where appropriate").
// Run it again whenever the reader's look changes, so the guide does not
// show an old screen.
//
// Needs: a running site (astro dev or preview), cwebp on the PATH, Node 22,
// and playwright-core with a cached chrome-headless-shell. playwright-core is
// not a dependency of this repo; pass where it is:
//   node scripts/guide-shots.mjs --site http://localhost:4321 \
//     --pw ~/.npm/_npx/<hash>/node_modules/playwright-core \
//     --chrome ~/Library/Caches/ms-playwright/chromium_headless_shell-<n>/chrome-headless-shell-mac-arm64/chrome-headless-shell
// Options: --only word,scan (some shots), --keep <dir> (keep the PNGs).
// Writes app/public/guide/<name>-<theme>.webp, and <name>-phone-<theme>.webp
// for a shot that has a phone cut (taken at 390 px wide, shown at 600 px and
// under), and each picture's size, in CSS px, to app/public/guide/shots.json
// (GuideShot.astro reads it).
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (k, d) => { const i = process.argv.indexOf(`--${k}`); return i > 0 ? process.argv[i + 1] : d; };
const site = arg('site', 'http://localhost:4321').replace(/\/$/, '');
const pw = arg('pw'); const chrome = arg('chrome');
if (!pw || !chrome) { console.error('usage: see the head of this file (--pw and --chrome are required)'); process.exit(2); }
const only = arg('only')?.split(',');
const { chromium } = createRequire(import.meta.url)(path.resolve(pw.replace(/^~/, process.env.HOME)));
const out = path.resolve(import.meta.dirname, '../app/public/guide');
const keep = arg('keep'); const tmp = keep ? path.resolve(keep) : mkdtempSync(path.join(tmpdir(), 'guide-shots-'));
mkdirSync(out, { recursive: true }); mkdirSync(tmp, { recursive: true });

const settle = (p, ms = 700) => p.waitForTimeout(ms);
const press = (p, sel) => p.locator(`${sel}:visible`).first().click();
// Put a Greek line a little below the reader's bars.
const toLine = async (p, id, gap = 12) => {
  await p.evaluate(([id, gap]) => {
    const bar = Math.max(0, ...[...document.querySelectorAll('header, .reader-nav, .book-nav, .reader-controls')].filter((e) => ['sticky', 'fixed'].includes(getComputedStyle(e).position) && e.getBoundingClientRect().top < 200).map((e) => e.getBoundingClientRect().bottom));
    scrollBy(0, document.getElementById(id).getBoundingClientRect().top - bar - gap);
  }, [id, gap]);
  await settle(p, 500);
};
// The box round some elements, with a margin, kept inside the window;
// `wide` takes the window's whole width.
const around = async (p, sels, pad = 12, wide = false) => {
  const v = p.viewportSize();
  const r = await p.evaluate((sels) => {
    const rs = sels.flatMap((s) => [...document.querySelectorAll(s)]).map((e) => e.getBoundingClientRect()).filter((r) => r.width && r.height);
    return rs.length ? { x0: Math.min(...rs.map((r) => r.left)), y0: Math.min(...rs.map((r) => r.top)), x1: Math.max(...rs.map((r) => r.right)), y1: Math.max(...rs.map((r) => r.bottom)) } : null;
  }, sels);
  if (!r) throw new Error(`nothing matches ${sels.join(', ')}`);
  const x = wide ? 0 : Math.max(0, r.x0 - pad), y = Math.max(0, r.y0 - pad);
  return { x, y, width: (wide ? v.width : Math.min(v.width, r.x1 + pad)) - x, height: Math.min(v.height, r.y1 + pad) - y };
};
// The window's whole width, from the bottom of the page's top bars down.
const below = async (p, height) => {
  const v = p.viewportSize();
  const y = await p.evaluate(() => Math.max(0, ...[...document.querySelectorAll('header, .reader-nav, .book-nav, .reader-controls')].filter((e) => ['sticky', 'fixed'].includes(getComputedStyle(e).position) && e.getBoundingClientRect().top < 200).map((e) => e.getBoundingClientRect().bottom)));
  return { x: 0, y, width: v.width, height: Math.min(height, v.height - y) };
};

// The window's whole width, from just above an element down: `height` px,
// or to the bottom of the element `to` names (`to: 'window'` = the window's).
const from = async (p, sel, height, gap = 12, to = null) => {
  const v = p.viewportSize();
  const [top, end] = await p.evaluate(([sel, to]) => [document.querySelector(sel)?.getBoundingClientRect().top, to && to !== 'window' ? document.querySelector(to)?.getBoundingClientRect().bottom : null], [sel, to]);
  if (top == null) throw new Error(`nothing matches ${sel}`);
  if (to && to !== 'window' && end == null) throw new Error(`nothing matches ${to}`);
  const y = Math.max(0, top - gap);
  return { x: 0, y, width: v.width, height: (to === 'window' ? v.height : end ?? y + height) - y };
};

// The reader's own settings, set where it keeps them (localStorage), so a
// shot does not depend on where a control sits.
const METER = { 'reader-meter': 'true' };
const RAILS = { 'reader-speeches': 'true' };
const openWord = async (p) => { await p.locator('.tok').first().click(); await settle(p, 1500); };
const search = async (p) => { await p.locator('textarea.greek-input').click(); await p.keyboard.type('μῆνις', { delay: 40 }); await p.keyboard.press('Enter'); await settle(p, 4000); };
const toIliadDays = async (p) => { await p.evaluate(() => scrollTo(0, document.getElementById('iliad').getBoundingClientRect().top + scrollY - 140)); await settle(p); };

// name, address, window size, what is stored first, what to do first, and
// what to cut out (nothing = the whole window). The cuts keep to the page's
// own matter and leave the reader's bars out where they can, so a change to
// the bars does not date every picture. `phone` is the same shot at a
// phone's width, with only what differs.
const SHOTS = [
  { name: 'reading-mode', url: '/odyssey/book/9?mode=reading', size: [700, 900],
    clip: (p) => from(p, '.reading-scene-head', 430),
    // A phone has the scene's strip at the foot; the cut ends with it.
    phone: { size: [390, 800], clip: (p) => from(p, '.reading-scene-head', 0, 12, '.scene-context-sheet') } },
  { name: 'scenes', url: '/iliad/book/1?mode=scholar&view=both', size: [1100, 560],
    prep: async (p) => { await press(p, '.scenes-toggle'); await settle(p); },
    clip: (p) => around(p, ['#scene-rail'], 0) },
  { name: 'word', url: '/iliad/book/1?mode=scholar&view=greek', size: [860, 700],
    prep: async (p) => { await toLine(p, 'L1-1', 20); await openWord(p); await p.locator('.lexicon-panel').getByText('Cunliffe', { exact: true }).click(); await settle(p, 2500); },
    // At this width the card lies over the header, so the cut starts at the top.
    clip: () => ({ x: 0, y: 0, width: 860, height: 420 }),
    phone: { size: [390, 760], prep: async (p) => { await toLine(p, 'L1-1', 20); await openWord(p); }, clip: (p) => from(p, '[id="L1-1"]', 0, 4, 'window') } },
  { name: 'scan', url: '/iliad/book/1?mode=scholar&view=greek', size: [700, 700], store: METER,
    prep: (p) => toLine(p, 'L1-1'),
    clip: (p) => around(p, ['[id="L1-1"]', '[id="L1-6"]'], 6, true),
    // On a phone the pattern sits under its line; stop short of line 7.
    phone: { size: [390, 760], clip: async (p) => { const c = await around(p, ['[id="L1-1"]', '[id="L1-6"]'], 6, true); return { ...c, height: c.height - 10 }; } } },
  { name: 'rails', url: '/iliad/book/1?mode=scholar&view=both', size: [900, 700], store: RAILS,
    prep: (p) => toLine(p, 'L1-16', 16),
    clip: (p) => around(p, ['[id="L1-16"]', '[id="L1-23"]'], 4, true),
    phone: { size: [390, 760], url: '/iliad/book/1?mode=scholar&view=greek' } },
  { name: 'differ', url: '/iliad/book/1?mode=scholar&view=greek', size: [700, 700],
    prep: async (p) => { await toLine(p, 'L1-7', 40); await p.locator('.ed-mark').first().click(); await p.mouse.move(1, 1); await settle(p); },
    clip: (p) => around(p, ['[id="L1-7"]', '.ed-note', '[id="L1-12"]'], 4, true),
    phone: { size: [390, 760] } },
  { name: 'goto', url: '/iliad', size: [900, 620],
    prep: async (p) => { await p.keyboard.press('Control+k'); await settle(p, 600); await p.keyboard.type('Ithaca', { delay: 40 }); await settle(p, 1200); },
    clip: (p) => around(p, ['.cp-box'], 4) },
  { name: 'search', url: '/search', size: [900, 1100], prep: search,
    clip: (p) => below(p, 770),
    phone: { size: [390, 900], prep: async (p) => { await search(p); await p.evaluate(() => scrollBy(0, document.querySelector('.result-bar').getBoundingClientRect().top - 80)); await settle(p); }, clip: (p) => from(p, '.result-bar', 700) } },
  // The base map's tiles come from another host and can be slow.
  { name: 'maps', url: '/maps/?map=wanderings', size: [900, 900], wait: 9000,
    clip: async (p) => { const c = await around(p, ['.maps-island'], 0, true); return { x: 0, y: c.y, width: 900, height: Math.min(600, 900 - c.y) }; },
    // A phone's map opens far out; bring the map up the window and zoom in on the route.
    phone: { size: [390, 800],
      prep: async (p) => {
        await p.evaluate(() => scrollBy(0, document.querySelector('.leaflet-container').getBoundingClientRect().top - 150)); await settle(p);
        const span = () => p.evaluate(() => { const xs = [...document.querySelectorAll('.leaflet-marker-icon')].map((e) => e.getBoundingClientRect().left); return Math.max(...xs) - Math.min(...xs); });
        const c = await around(p, ['.leaflet-marker-icon'], 0), was = await span();
        await p.mouse.move(c.x + c.width / 2, c.y + c.height / 2);
        for (let i = 0; i < 2; i++) { await p.mouse.wheel(0, -240); await settle(p, 900); }
        await settle(p, 4000);
        if (!(await span() > was * 1.5)) throw new Error('the map did not zoom in');
      },
      clip: (p) => from(p, '.leaflet-container', 520, 84) } },
  { name: 'timeline', url: '/timeline/', size: [900, 800], wait: 1500, prep: toIliadDays,
    clip: async (p) => { const c = await around(p, ['#iliad .pg-h2', '#iliad .day-strip-scroll'], 14, true); return { ...c, height: Math.min(c.height + 16, p.viewportSize().height - c.y) }; },
    phone: { size: [390, 800] } },
];

const browser = await chromium.launch({ executablePath: chrome.replace(/^~/, process.env.HOME) });
let failed = 0;
const sizesFile = path.join(out, 'shots.json');
const sizes = existsSync(sizesFile) ? JSON.parse(readFileSync(sizesFile, 'utf-8')) : {};

// One cut of a shot in both themes, taken and converted in the temp folder.
// Nothing in the output folder changes here.
async function take(shot, stem, phone) {
  const taken = [];
  for (const theme of ['light', 'dark']) {
    const ctx = await browser.newContext({ viewport: { width: shot.size[0], height: shot.size[1] }, deviceScaleFactor: 2, colorScheme: theme, serviceWorkers: 'block', ...(phone ? { isMobile: true, hasTouch: true } : {}) });
    try {
      // The site keeps its theme and the reader's settings in localStorage
      // (ThemeInit.astro, Reader.svelte); set them before any page script runs.
      await ctx.addInitScript((kv) => { try { for (const [k, v] of Object.entries(kv)) localStorage.setItem(k, v); } catch {} }, { 'ne-theme': theme, ...shot.store });
      const p = await ctx.newPage();
      p.setDefaultTimeout(10000); p.setDefaultNavigationTimeout(45000);
      await p.goto(site + shot.url, { waitUntil: 'load' });
      await settle(p, shot.wait ?? 2200);
      await p.evaluate(() => document.querySelectorAll('astro-dev-toolbar').forEach((e) => e.remove()));
      if (shot.prep) await shot.prep(p);
      const shown = await p.evaluate(() => document.documentElement.dataset.theme);
      if (shown !== theme) throw new Error(`the page shows the ${shown} theme, not ${theme}`);
      const png = path.join(tmp, `${stem}-${theme}.png`);
      const clip = shot.clip ? await shot.clip(p) : { x: 0, y: 0, width: shot.size[0], height: shot.size[1] };
      // Playwright trims a cut that runs past the window; the size recorded would then be wrong.
      if (!(clip.width >= 1 && clip.height >= 1 && clip.x >= 0 && clip.y >= 0 && clip.x + clip.width <= shot.size[0] + 0.5 && clip.y + clip.height <= shot.size[1] + 0.5)) throw new Error(`the cut ${JSON.stringify(clip)} does not lie inside the ${shot.size.join('×')} window`);
      await p.screenshot({ path: png, clip });
      taken.push({ theme, png, w: Math.round(clip.width), h: Math.round(clip.height) });
    } finally {
      await ctx.close();
    }
  }
  const [a, b] = taken;
  if (a.w !== b.w || a.h !== b.h) throw new Error(`light is ${a.w}×${a.h} and dark is ${b.w}×${b.h}; the page reserves one size for both`);
  for (const t of taken) execFileSync('cwebp', ['-quiet', '-q', '82', t.png, '-o', t.png.replace(/\.png$/, '.webp')]);
  return { size: { w: a.w, h: a.h }, files: taken.map((t) => [t.png.replace(/\.png$/, '.webp'), path.join(out, `${stem}-${t.theme}.webp`)]) };
}

for (const shot of SHOTS.filter((s) => !only || only.includes(s.name))) {
  // Every cut of a shot is taken before any of its files is replaced or
  // its size recorded, so a shot that fails keeps what it had.
  try {
    const wide = await take(shot, shot.name, false);
    const phone = shot.phone && await take({ ...shot, ...shot.phone }, `${shot.name}-phone`, true);
    for (const [src, dest] of [...wide.files, ...(phone?.files ?? [])]) copyFileSync(src, dest);
    sizes[shot.name] = { ...wide.size, ...(phone ? { phone: phone.size } : {}) };
    console.log('ok  ', shot.name);
  } catch (e) {
    failed++; console.error('FAIL', `${shot.name}:`, String(e.message).split('\n')[0]);
  }
}
await browser.close();
writeFileSync(sizesFile, JSON.stringify(Object.fromEntries(Object.entries(sizes).sort()), null, 1) + '\n');
if (!keep) rmSync(tmp, { recursive: true, force: true });
process.exit(failed ? 1 : 0);
