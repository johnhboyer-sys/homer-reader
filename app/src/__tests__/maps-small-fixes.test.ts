// Design review 2026-12-05: DRAFT showed twice on the Trojan Plain tab, and the
// place lists read "Troy (Ilios)(certain)" with no space before the tier.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';

const page = readFileSync(path.resolve(process.cwd(), 'src/components/MapsPage.svelte'), 'utf-8');
const panel = readFileSync(path.resolve(process.cwd(), 'src/components/maps/PlatePanel.svelte'), 'utf-8');

describe('Maps page small fixes', () => {
  it('shows the plate panel draft badge only when the page has none', () => {
    expect(panel).toContain('{#if status === \'ready\' && isDraft && showDraftBadge}');
    expect((page.match(/<PlatePanel [^>]*showDraftBadge=\{!isDraft\}/g) ?? []).length).toBe(2);
    expect((page.match(/<PlatePanel /g) ?? []).length).toBe(2);
  });
  it('puts a space between a place name and its tier', () => {
    expect((panel.match(/\{p\.name\}\{#if p\.certainty\}\{' '\}<span class="pp-tier-word">/g) ?? []).length).toBe(3);
    expect(panel).not.toMatch(/\{#if p\.certainty\} <span class="pp-tier-word">/);
  });
});
