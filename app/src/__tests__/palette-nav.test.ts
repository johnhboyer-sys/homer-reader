// Go to's page list against the site header (moved from shared/__tests__/palette.test.ts:
// shared CI installs no app packages, so it cannot import app modules).
import { describe, expect, it } from 'vitest';
import { SITE_PAGES } from '@shared/lib/palette';
import { ALL_NAV_PATHS } from '../lib/site-nav';

describe('SITE_PAGES', () => {
  it('offers only pages the site header links, at the same paths', () => {
    for (const page of SITE_PAGES) expect(ALL_NAV_PATHS, page.label).toContain(page.path);
  });
});
