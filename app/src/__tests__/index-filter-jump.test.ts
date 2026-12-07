// Codex review, 2026-12-06: filter /places/ to "Ithaca" and the A-Z letters
// whose sections are hidden still took focus and changed the hash, and their
// dimmed text (--text-light at 0.45 opacity) was 2.10:1 light / 2.62:1 dark.
import { describe, it, expect, beforeEach } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { wireIndexFilter } from '../lib/index-filter';

const css = readFileSync(path.resolve(process.cwd(), 'src/styles/edition-pages.css'), 'utf-8');

describe('A-Z jump letters while filtered', () => {
  const a = () => document.querySelector<HTMLAnchorElement>('a[data-letter="A"]')!;
  const i = () => document.querySelector<HTMLAnchorElement>('a[data-letter="I"]')!;
  const find = () => document.getElementById('find') as HTMLInputElement;
  const type = (v: string) => { find().value = v; find().dispatchEvent(new Event('input', { bubbles: true })); };

  beforeEach(() => {
    document.body.innerHTML = `
      <input type="search" id="find" />
      <div class="pg-jump"><a href="#letter-A" data-letter="A">A</a><a href="#letter-I" data-letter="I">I</a></div>
      <ol id="list">
        <li class="pg-letter" data-letter="A"><h2>A</h2></li>
        <li class="pg-entry" data-id="argos" data-name="Argos" data-letter="A"></li>
        <li class="pg-letter" data-letter="I"><h2>I</h2></li>
        <li class="pg-entry" data-id="ithaca" data-name="Ithaca" data-letter="I"></li>
      </ol>`;
    wireIndexFilter({ list: 'list', input: 'find' });
  });

  it('a letter with no visible entry leaves the tab order and cannot navigate; it comes back when the filter clears', () => {
    type('Ithaca');
    expect(a().getAttribute('aria-disabled')).toBe('true');
    expect(a().tabIndex).toBe(-1);
    expect(a().hasAttribute('href')).toBe(false);
    expect(i().hasAttribute('href')).toBe(true);
    expect(i().hasAttribute('aria-disabled')).toBe(false);
    type('');
    expect(a().hasAttribute('aria-disabled')).toBe(false);
    expect(a().hasAttribute('tabindex')).toBe(false);
    expect(a().getAttribute('href')).toBe('#letter-A');
  });

  it('the unavailable look keeps full text colour (no opacity) and differs by weight (source)', () => {
    const rule = css.match(/\.pg-jump a\.is-empty \{([^}]*)\}/)![1];
    expect(rule).not.toMatch(/opacity/);
    expect(rule).toMatch(/font-weight/);
  });
});
