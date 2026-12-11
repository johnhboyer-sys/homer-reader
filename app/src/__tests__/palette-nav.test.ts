// Go to's page list against the site header (moved from shared/__tests__/palette.test.ts:
// shared CI installs no app packages, so it cannot import app modules).
import { describe, expect, it } from 'vitest';
import { SITE_PAGES, rankNames } from '@shared/lib/palette';
import { ALL_NAV_PATHS } from '../lib/site-nav';

describe('SITE_PAGES', () => {
  // The art page is in Go to and the footer, and not in the header (John, 2026-12-11).
  const OFF_HEADER = ['/art/'];

  it('offers only pages the site header links, at the same paths, and the art page', () => {
    for (const page of SITE_PAGES) expect([...ALL_NAV_PATHS, ...OFF_HEADER], page.label).toContain(page.path);
    for (const path of OFF_HEADER) expect(SITE_PAGES.map((p) => p.path)).toContain(path);
  });

  it('finds the art page by "art", "plates" and "Flaxman"', () => {
    for (const q of ['art', 'plates', 'Flaxman', 'flax']) expect(rankNames(q, SITE_PAGES)[0]?.path, q).toBe('/art/');
  });
});
