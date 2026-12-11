// John (2026-12-06): the reader's map button and panel say "Atlas", the header menu's name.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';

const shell = readFileSync(path.resolve(process.cwd(), 'src/components/ReaderShell.astro'), 'utf-8');
const reader = readFileSync(path.resolve(process.cwd(), '../shared/components/Reader.svelte'), 'utf-8');

describe('reader map control is named Atlas', () => {
  // John, 2026-12-11: in the header "A2, Atlas left" the button is its
  // compass alone; the name is in its label and tooltip.
  it('names the toolbar button Atlas, with a tooltip saying what it opens', () => {
    expect(shell).not.toContain('nav-chart-room-label');
    expect(shell).toContain('title="Atlas: maps for this scene"');
    expect(shell).toContain('aria-label="Atlas: maps for this scene"');
    expect(shell).not.toMatch(/aria-label="Chart Room"|title="Chart Room"/);
  });
  it('titles the rail and the phone sheet Atlas', () => {
    expect(reader).toContain('<span>Atlas</span>');
    expect(reader).toContain('<div class="scene-context-sheet-label">Atlas</div>');
    expect(reader).toContain('aria-label="Close Atlas"');
    expect(reader).toContain('aria-label="Atlas: maps for this scene"');
    expect(reader).not.toMatch(/aria-label="[^"]*Chart Room[^"]*"/);
  });
  it('shows no visible "Chart Room" text in either', () => {
    const visible = (src: string) => src.replace(/<!--[\s\S]*?-->/g, '').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
    expect(visible(shell)).not.toMatch(/>\s*Chart Room\s*</);
    expect(visible(reader)).not.toMatch(/>\s*Chart Room\s*</);
  });
});
