import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { fireEvent, render, screen, within } from '@testing-library/svelte';
import { expect, it } from 'vitest';
import Search from '../components/Search.svelte';

async function open() {
  const page = render(Search);
  await fireEvent.input(screen.getByLabelText('Greek'), { target: { value: 'μῆνιν ἄειδε' } });
  return page;
}

it('keeps the Accents and Lemma switch tracks visible at phone widths and exposes each state', async () => {
  const source = readFileSync(resolve(dirname(fileURLToPath(import.meta.url)), '../components/Search.svelte'), 'utf8');
  // The page stylesheet hides these tracks at narrow widths. happy-dom
  // cannot check responsive layout, so check the component's override here.
  expect(source).toMatch(/@media \(max-width: 960\.98px\)\s*\{[^@]*\.opt-switch \.sw\s*\{\s*display:\s*block/);

  const { container } = await open();
  const accents = screen.getByRole('button', { name: 'Accents', pressed: false });
  const lemma = screen.getByRole('button', { name: 'Lemma', pressed: false });
  for (const button of [accents, lemma]) {
    expect(button.querySelector('.sw')).toHaveAttribute('aria-hidden', 'true');
    await fireEvent.click(button);
    expect(button).toHaveAttribute('aria-pressed', 'true');
    if (button === accents) {
      expect(container.querySelector('input[name="matchmode"][value="form"]')).toBeChecked();
    } else {
      expect(screen.queryByRole('radiogroup', { name: 'Greek Forms:' })).toBeNull();
    }
    await fireEvent.click(button);
    expect(button).toHaveAttribute('aria-pressed', 'false');
  }
});

it('labels both sets of choices and keeps the desktop and phone selections in sync', async () => {
  const { container } = await open();
  await fireEvent.input(screen.getByLabelText('English'), { target: { value: 'sing goddess' } });

  for (const [language, matchField, formsField] of [
    ['Greek', 'grkmode', 'matchmode'],
    ['English', 'engmode', 'engforms'],
  ]) {
    for (const [label, field, choices] of [
      ['Match', matchField, ['all words', 'any word', 'exact phrase']],
      ['Forms', formsField, ['any form', 'exact form']],
    ] as const) {
      const group = screen.getByRole('radiogroup', { name: `${language} ${label}:` });
      const radios = within(group).getAllByRole('radio');
      expect(radios.map(radio => radio.textContent)).toEqual(choices);
      const phoneOptions = [...container.querySelectorAll<HTMLInputElement>(`input[name="${field}"]`)];
      expect(phoneOptions.map(radio => radio.labels?.[0]?.textContent)).toEqual(choices);

      const current = within(group).getByRole('radio', { checked: true });
      current.focus();
      await fireEvent.keyDown(current, { key: 'End' });
      expect(radios.at(-1)).toHaveFocus();
      expect(radios.at(-1)).toHaveAttribute('aria-checked', 'true');
      expect(phoneOptions.at(-1)).toBeChecked();
    }
  }
});
