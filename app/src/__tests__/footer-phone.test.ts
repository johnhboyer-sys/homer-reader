// Footer on a phone (design review 2026-12-05): no item breaks mid-name, no dot left at a line's end.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';

const footer = readFileSync(path.resolve(process.cwd(), 'src/components/SiteFooter.astro'), 'utf-8');

describe('site footer on a phone', () => {
  it('keeps each bracketed licence and each link on one line', () => {
    expect(footer).toContain('<span class="nb">{part}</span>');
    expect(footer).toMatch(/\.site-footer a, \.site-footer \.nb, \.home-foot a, \.home-foot button \{ white-space: nowrap; \}/);
  });
  it('drops the separator dots and stacks the items at <= 600px', () => {
    expect(footer).toMatch(/@media \(max-width: 600px\) \{[^}]*\.site-footer \.footer-sep, \.site-footer br, \.home-foot \.foot-dot \{ display: none; \}/);
    expect(footer).toMatch(/\.site-footer > span, \.site-footer > a \{ display: block;/);
    expect((footer.match(/class="foot-dot"/g) ?? []).length).toBe(4);
  });
});
