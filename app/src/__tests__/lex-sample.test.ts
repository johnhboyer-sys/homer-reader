// The home page's lexicon sample shows a real entry, not two empty tabs.
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { excerptBeforeCf, greekRuns } from '../lib/lex-sample';

const home = readFileSync(path.resolve(process.cwd(), 'src/pages/index.astro'), 'utf-8');

describe('excerptBeforeCf', () => {
  it('strips tags and stops before the first Cf.', () => {
    expect(excerptBeforeCf('<div>μῆνις ἡ. 1 Wrath : <a href="#">Il. 1.1</a>. Cf. <a>Il. 1.75</a></div>')).toBe(
      'μῆνις ἡ. 1 Wrath : Il. 1.1.',
    );
  });
  it('keeps a sense with no Cf.', () => {
    expect(excerptBeforeCf('<b>x</b>  y &amp; z')).toBe('x y & z');
  });
  it('decodes entities once and keeps blocks apart', () => {
    expect(excerptBeforeCf('<div>a&nbsp;&quot;b&#x27;&#39;</div><div>c &amp;lt;</div>')).toBe('a "b\'\' c &lt;');
  });

  it('on the real Cunliffe: μῆνις, wrath, the Iliad opening', (ctx) => {
    const f = path.resolve(process.cwd(), 'public/data/cunliffe/m.json');
    if (!existsSync(f)) ctx.skip();
    const entry = JSON.parse(readFileSync(f, 'utf-8'))['mh=nis'];
    expect(excerptBeforeCf(entry.html)).toBe('μῆνις ἡ. 1 Wrath, ire : μῆνιν ἄειδε Ἀχιλῆος Il. 1.1.');
  });
});

describe('greekRuns', () => {
  it('splits Greek from English, keeping spaces inside a Greek phrase', () => {
    expect(greekRuns('μῆνις ἡ. 1 Wrath : μῆνιν ἄειδε Il. 1.1.')).toEqual([
      { greek: true, text: 'μῆνις ἡ' },
      { greek: false, text: '. 1 Wrath : ' },
      { greek: true, text: 'μῆνιν ἄειδε' },
      { greek: false, text: ' Il. 1.1.' },
    ]);
  });
});

describe('home page lexicon sample', () => {
  it('shows the entry under the tabs, Cunliffe selected', () => {
    expect(home).toContain('excerptBeforeCf(');
    expect(home).toContain('class="mini-lex-entry"');
    expect(home).toMatch(/<span class="active">Cunliffe<\/span>/);
  });
});
