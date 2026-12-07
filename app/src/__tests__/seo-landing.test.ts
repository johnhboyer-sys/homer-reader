import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const root = path.resolve(process.cwd(), 'src');
const read = (f: string) => readFileSync(path.join(root, f), 'utf-8');

describe('SEO landing pages: one primary action in the hero', () => {
  const shell = read('components/SeoLanding.astro');
  const heroBlock = shell.slice(shell.indexOf('<section class="seo-hero"'), shell.indexOf('</section>'));

  it('renders the primary button inside the hero, after the h1', () => {
    expect(heroBlock).toContain('seo-hero-btn primary');
    expect(heroBlock.indexOf('<h1>')).toBeLessThan(heroBlock.indexOf('seo-hero-btn'));
  });

  it.each([
    ['read-the-iliad-online', 'Read the Iliad, Book 1'],
    ['read-the-odyssey-online', 'Read the Odyssey, Book 1'],
  ])('%s passes its own Book 1 label to the hero', (dir, label) => {
    expect(read(`pages/${dir}/index.astro`)).toMatch(new RegExp(`cta=\\{\\{ href: book1Href, label: '${label}`));
  });

  it('makes the overview link quieter than the primary', () => {
    expect(shell).toMatch(/\.seo-cta\.secondary\) \{[^}]*border-color: transparent/);
  });
});
