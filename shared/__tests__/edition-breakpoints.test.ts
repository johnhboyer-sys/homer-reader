// Round-2 review finding: a CSS rule hid the English column on side-by-side
// rows up to 690px, but Reader.svelte only swaps those rows for stacked groups
// at its own phoneWidth (680px). Between the two, Both view showed no English.
// The rules that depend on the swap must live at the width the swap happens.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const root = path.resolve(process.cwd(), '..');
const css = readFileSync(path.join(root, 'shared/styles/global.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const reader = readFileSync(path.join(root, 'shared/components/Reader.svelte'), 'utf8');

/** Every rule whose selector matches, with the @media preludes that enclose it. */
function rulesMatching(source: string, test: (selector: string) => boolean) {
  const found: { selector: string; body: string; media: string[] }[] = [];
  const stack: string[] = [];
  let i = 0;
  let chunk = '';
  while (i < source.length) {
    const ch = source[i];
    if (ch === '{') {
      const prelude = chunk.trim();
      chunk = '';
      if (prelude.startsWith('@')) {
        stack.push(prelude);
      } else {
        const end = source.indexOf('}', i);
        const body = source.slice(i + 1, end);
        if (test(prelude)) found.push({ selector: prelude, body, media: stack.filter((s) => s.startsWith('@media')) });
        i = end;
      }
    } else if (ch === '}') {
      stack.pop();
      chunk = '';
    } else {
      chunk += ch;
    }
    i++;
  }
  return found;
}

describe('the reader phone breakpoint', () => {
  const m = reader.match(/phoneWidth\s*=[^;]*matchMedia\('\(max-width:\s*(\d+)px\)'\)/);
  it('Reader.svelte still states its phone width as a max-width media query', () => {
    expect(m).not.toBeNull();
  });
  const phone = Number(m?.[1]);

  it('the rule that hides the English column before stacking uses that same width', () => {
    const rules = rulesMatching(css, (s) => /:not\(\.stacked-both\)/.test(s) && /\.english-col/.test(s))
      .filter((r) => /display:\s*none/.test(r.body));
    expect(rules.length).toBeGreaterThan(0);
    for (const r of rules) {
      // `@media screen` (the skin's wrapper) carries no width; the one width
      // query around the rule must be the phone's.
      expect(r.media.filter((q) => /width/.test(q))).toEqual([`@media (max-width: ${phone}px)`]);
    }
  });

  it('that rule stands down while a saved single-language view or Reader mode is pending', () => {
    const rules = rulesMatching(css, (s) => /:not\(\.stacked-both\)/.test(s) && /\.english-col/.test(s))
      .filter((r) => /display:\s*none/.test(r.body));
    for (const r of rules) {
      expect(r.selector).toContain(':not([data-rview])');
      expect(r.selector).toContain(':not([data-rposture])');
    }
  });

  it('every rule that styles the stacked groups lives at or inside the phone width', () => {
    const rules = rulesMatching(css, (s) => /\.stacked-both/.test(s) && !/:not\(\.stacked-both\)/.test(s));
    expect(rules.length).toBeGreaterThan(0);
    for (const r of rules) {
      const widths = r.media.flatMap((q) => Array.from(q.matchAll(/max-width:\s*(\d+)px/g)).map((x) => Number(x[1])));
      // Print rules and unconditional rules are fine: .stacked-both only exists
      // on screen at phone width. A max-width wider than the phone's is the bug.
      for (const w of widths) expect(w).toBeLessThanOrEqual(phone);
    }
  });
});

// Codex review, 2026-12-05: on a phone the strip's citation line is hidden,
// and with it the only Greek edition picker; and the picker's border was the
// decorative --border (about 1.3:1), not the 3:1 control edge.
describe('the Greek edition picker', () => {
  const style = reader.slice(reader.indexOf('<style>') + '<style>'.length).replace(/\/\*[\s\S]*?\*\//g, '');
  const hide = rulesMatching(css, (s) => s === '.rc-cite').filter((r) => /display:\s*none/.test(r.body));

  // The cascade, not one rule: every rule in global.css and Reader.svelte that
  // could set `display` on the picker or an ancestor, applied at 390px wide
  // (media queries evaluated, specificity and source order respected) to a
  // stand-in of the strip. Round 1 re-showed .rc-cite while its parent
  // .reader-controls stayed display:none on .reader-page phones.
  const WIDTH = 390;
  const HEIGHT = 844;
  const mediaHolds = (prelude: string) => prelude.replace(/^@media\s*/, '').split(',').some((alt) => {
    // `not <query>` negates the whole query (Media Queries 4).
    const neg = /^\s*not\s/.test(alt);
    if (neg) alt = alt.replace(/^\s*not\s+/, '');
    return neg !== alt.split(/\band\b/).map((c) => c.trim()).every((c) => {
      if (c === 'screen' || c === 'all' || c === '') return true;
      if (c === 'print') return false;
      const m = c.match(/^\((min|max)-(width|height):\s*([\d.]+)px\)$/);
      if (m) {
        const v = m[2] === 'width' ? WIDTH : HEIGHT;
        return m[1] === 'min' ? v >= Number(m[3]) : v <= Number(m[3]);
      }
      const r = c.match(/^\((width|height)\s*(<=|>=|<|>)\s*([\d.]+)px\)$/);
      if (r) {
        const v = r[1] === 'width' ? WIDTH : HEIGHT;
        const n = Number(r[3]);
        return r[2] === '<=' ? v <= n : r[2] === '>=' ? v >= n : r[2] === '<' ? v < n : v > n;
      }
      if (/^\(orientation:\s*portrait\)$/.test(c)) return true;
      if (/^\(orientation:\s*landscape\)$/.test(c)) return false;
      if (/^\(pointer:\s*coarse\)$/.test(c)) return true;
      if (/^\(prefers-reduced-motion/.test(c)) return false;
      throw new Error(`unhandled media condition: ${c}`);
    });
  });
  const splitTop = (sel: string) => {
    const out: string[] = [];
    let depth = 0;
    let cur = '';
    for (const ch of sel) {
      if (ch === '(') depth++;
      if (ch === ')') depth--;
      if (ch === ',' && depth === 0) { out.push(cur.trim()); cur = ''; } else cur += ch;
    }
    if (cur.trim()) out.push(cur.trim());
    return out;
  };
  // [ids, classes/attributes/pseudo-classes, types]; :not/:is/:has take their
  // most specific argument, :where nothing.
  const specificity = (sel: string): number[] => {
    let s = sel;
    const sum = [0, 0, 0];
    s = s.replace(/:(not|is|has)\(((?:[^()]|\([^()]*\))*)\)/g, (_, _k, arg) => {
      const best = splitTop(arg).map(specificity).sort((a, b) => b[0] - a[0] || b[1] - a[1] || b[2] - a[2])[0];
      best.forEach((n, i) => { sum[i] += n; });
      return '';
    }).replace(/:where\((?:[^()]|\([^()]*\))*\)/g, '');
    sum[0] += (s.match(/#[\w-]+/g) ?? []).length;
    sum[1] += (s.match(/\.[\w-]+|\[[^\]]*\]|:(?!:)[\w-]+/g) ?? []).length;
    sum[2] += (s.match(/(^|[\s>+~])[a-z][\w-]*/gi) ?? []).length + (s.match(/::[\w-]+/g) ?? []).length;
    return sum;
  };
  type Decl = { spec: number[]; order: number; important: boolean; value: string };
  const sheets = [css, style];
  const displayOf = (el: Element) => {
    let best: Decl | null = null;
    let order = 0;
    sheets.forEach((sheet, si) => {
      for (const r of rulesMatching(sheet, () => true)) {
        order++;
        if (!r.media.every(mediaHolds)) continue;
        const d = r.body.match(/(?:^|;)\s*display:\s*([^;!]+?)\s*(!important)?\s*(?:;|$)/);
        if (!d) continue;
        for (const raw of splitTop(r.selector)) {
          if (/:global|::/.test(raw)) continue;
          let hit = false;
          try { hit = el.matches(raw); } catch { continue; }
          if (!hit) continue;
          const spec = specificity(raw);
          // Svelte scopes each compound selector of a component rule with a
          // class: one extra class per compound.
          if (si === 1) spec[1] += raw.split(/[\s>+~]+/).filter(Boolean).length;
          const dec: Decl = { spec, order, important: !!d[2], value: d[1].trim() };
          const wins = !best
            || (dec.important !== best.important ? dec.important
              : (dec.spec[0] - best.spec[0] || dec.spec[1] - best.spec[1] || dec.spec[2] - best.spec[2] || dec.order - best.order) >= 0);
          if (wins) best = dec;
        }
      }
    });
    return best ? (best as Decl).value : 'initial';
  };
  const strip = (bodyClass: string) => {
    document.body.className = 'reader-page';
    document.body.innerHTML = `<div class="${bodyClass}"><div class="reader-controls">
      <span class="rc-context">Book 9</span>
      <div class="rc-cite"><span class="rc-greek">Allen 1931</span></div>
      <div class="rc-controls"><button type="button" class="posture-btn">Reading Mode</button></div>
    </div></div>
    <aside class="settings-sidebar"><div class="settings-body">
      <div class="settings-section settings-trans settings-ed"><select class="settings-select settings-ed-select" aria-label="Greek text"><option>Allen</option></select></div>
    </div></aside>`;
    return document.querySelector('.settings-ed-select')!;
  };

  // John, 2026-12-11: "why is this edition picker still on the page below
  // the book band?" The Greek text is chosen in the Settings sheet on a
  // phone, as the translation is, and the strip holds no select at any size.
  it('the strip above the columns holds no select', () => {
    const cite = reader.slice(reader.indexOf('<div class="rc-cite">'), reader.indexOf('<div class="rc-controls">'));
    expect(cite.length).toBeGreaterThan(100);
    expect(cite).not.toMatch(/<select/);
    expect(reader).not.toMatch(/rc-ed-select|rc-ed-sep/);
    expect(css).not.toMatch(/rc-ed-select|rc-ed-sep|ed-choice/);
    expect(reader).not.toMatch(/ed-choice/);
  });

  it('the Settings sheet carries the Greek text choice, above Translation, where the Translation row shows', () => {
    const sheet = reader.slice(reader.indexOf('<div class="settings-body">'));
    const ed = sheet.indexOf('class="settings-section settings-trans settings-ed"');
    expect(ed).toBeGreaterThan(-1);
    expect(sheet.indexOf('<div class="settings-section-label">Greek text</div>')).toBeGreaterThan(ed);
    expect(ed).toBeLessThan(sheet.indexOf('<div class="settings-section-label">Translation</div>'));
    expect(sheet).toMatch(/<select class="settings-select settings-ed-select"[^>]*aria-label="Greek text"/);
  });

  it('is displayed at 390px in the sheet', () => {
    const select = strip('reader-body view-greek');
    for (const el of [select, select.parentElement!]) expect(displayOf(el), el.className).not.toBe('none');
  });

  it('leaves the strip hidden on a phone in every view', () => {
    for (const cls of ['reader-body view-greek', 'reader-body view-both', 'reader-body view-english', 'reader-body view-greek reading-mode']) {
      strip(cls);
      expect(displayOf(document.querySelector('.reader-controls')!), cls).toBe('none');
    }
  });
});
