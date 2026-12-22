// The enjambment page's list (EnjambmentIndex.svelte): what it counts is what
// it shows, and every occurrence opens its line in the reader.
import axe from 'axe-core';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/svelte';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import EnjambmentIndex from '../components/EnjambmentIndex.svelte';
import type { EnjambmentData, EnjambmentRow, PackedPlace } from '@shared/lib/enjambment';

const { api } = vi.hoisted(() => ({ api: { list: null as unknown as () => Promise<unknown>, verses: null as unknown as () => Promise<unknown> } }));
vi.mock('@shared/lib/data', async (original) => ({
  ...(await original<typeof import('@shared/lib/data')>()),
  fetchEnjambment: () => api.list(),
  fetchEnjambmentVerses: () => api.verses(),
}));

// Real places: τε καὶ inside Il. 2.1, across 2.676/677 (running on) and across
// 9.498/499 (a full stop); 45 more inside to pass the short list's limit.
const inside: PackedPlace[] = Array.from({ length: 45 }, (_, i) => [3, i + 1, 0]);
const TE_KAI: EnjambmentRow = {
  k: 'te kai', t: 'τε / καὶ',
  p: { iliad: [[2, 1, 0], [2, 676, 1, 45, 3], ...inside, [9, 498, 2, 37, 3]], odyssey: [[10, 455, 1, 33, 6, 457]] },
};
const EOS: EnjambmentRow = { k: 'hws kai', t: 'Ἠώς / καὶ', p: { odyssey: [1, 2, 3, 4, 5].map((n): PackedPlace => [5, n, 1, 0, 3]) } };
const RARE: EnjambmentRow = { k: 'men oun', t: 'μὲν / οὖν', p: { iliad: [[1, 1, 1, 0, 3], [1, 5, 1, 0, 3]] } };
const DATA: EnjambmentData = { totals: { phrases: 9, crossing: 3 }, rows: [EOS, RARE, TE_KAI] };
const VERSES = {
  iliad: {
    '2.676': "Οἳ δ' ἄρα Νίσυρόν τ' εἶχον Κράπαθόν τε Κάσον τε",
    '2.677': 'καὶ Κῶν Εὐρυπύλοιο πόλιν νήσους τε Καλύδνας,',
  },
  odyssey: {},
};

const rowNames = () => screen.getAllByRole('button', { expanded: false }).map((b) => b.querySelector('.enj-phrase')?.textContent);
const show = (props = {}) => render(EnjambmentIndex, { initialRows: [EOS, TE_KAI], initialCount: 2, base: '/r', ...props });

describe('EnjambmentIndex', () => {
  beforeEach(() => { api.list = async () => DATA; api.verses = async () => VERSES; });
  afterEach(cleanup);

  it('puts the highest share first and leaves rare phrases out until the count is lowered', async () => {
    show();
    const note = await screen.findByText(/^2 phrases cross/);
    expect(note.textContent!.trim()).toBe('2 phrases cross a verse end, of those found 5 or more times in the two poems. A crossing where the sentence ends is counted only under In all.');
    expect(rowNames()).toEqual(['Ἠώς / καὶ', 'τε / καὶ']);
    await fireEvent.change(screen.getByLabelText('Lowest count'), { target: { value: '2' } });
    expect(rowNames()).toEqual(['Ἠώς / καὶ', 'μὲν / οὖν', 'τε / καὶ']);
  });

  it('opens a row to as many places as it counts, each a link to its line', async () => {
    show();
    const row = screen.getByRole('button', { name: /τε/ });
    expect(row.textContent!.replace(/\s+/g, ' ')).toContain('In all 49 Inside 46 Across 2 Share 4%');
    await fireEvent.click(row);
    const open = document.getElementById(row.getAttribute('aria-controls')!)!;
    const heads = within(open).getAllByRole('heading').map((h) => h.textContent);
    expect(heads).toEqual(['Across a verse end, the sentence running on 2', 'Across a verse end where the sentence ends 1', 'Inside one verse 46']);
    await fireEvent.click(within(open).getByRole('button', { name: 'Show all 46' }));
    expect(within(open).getAllByRole('link')).toHaveLength(49);
    expect(within(open).getByRole('link', { name: 'Il. 2.676–677' })).toHaveAttribute('href', '/r/iliad/book/2?loc=2.676');
    // The Odyssey has no 10.456.
    expect(within(open).getByRole('link', { name: 'Od. 10.455–457' })).toHaveAttribute('href', '/r/odyssey/book/10?loc=10.455');
  });

  it('prints the two verses with the phrase, and nothing else, marked', async () => {
    show();
    const row = screen.getByRole('button', { name: /τε/ });
    await fireEvent.click(row);
    const item = (await screen.findByText(/Κῶν Εὐρυπύλοιο/)).closest('.enj-verses')!;
    expect([...item.querySelectorAll('b')].map((b) => b.textContent)).toEqual(['τε', 'καὶ']);
  });

  it('counts every verse end when asked', async () => {
    show();
    await screen.findByText(/^2 phrases cross/);
    await fireEvent.click(screen.getByRole('button', { name: 'At every verse end' }));
    expect(screen.getByRole('button', { name: /τε/ }).textContent!.replace(/\s+/g, ' ')).toContain('Across 3 Share 6%');
  });

  it('counts one poem alone, in the row and in what it opens to', async () => {
    show();
    await screen.findByText(/^2 phrases cross/);
    await fireEvent.click(screen.getByRole('button', { name: 'Iliad' }));
    expect(rowNames()).toEqual(['τε / καὶ']);
    const row = screen.getByRole('button', { name: /τε/ });
    expect(row.textContent!.replace(/\s+/g, ' ')).toContain('In all 48 Inside 46 Across 1');
    await fireEvent.click(row);
    expect(screen.queryByRole('link', { name: /^Od\./ })).toBeNull();
  });

  it('says it is loading rather than filter the first screen as if it were the whole list', async () => {
    api.list = () => new Promise(() => {});
    show();
    await fireEvent.click(screen.getByRole('button', { name: 'Iliad' }));
    expect(screen.getByText('Loading the full list…')).toBeInTheDocument();
    expect(document.querySelectorAll('.enj-row')).toHaveLength(0);
  });

  it('keeps the first screen when the list fails, and loads it on a second try', async () => {
    api.list = async () => { throw new Error('HTTP 503'); };
    show();
    await screen.findByText(/could not load/);
    expect(rowNames()).toHaveLength(2);
    api.list = async () => DATA;
    await fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    await vi.waitFor(() => expect(screen.queryByText(/could not load/)).toBeNull());
  });

  it('has no axe violations with a row open', async () => {
    const { container } = show();
    await fireEvent.click(screen.getByRole('button', { name: /τε/ }));
    // Colour is checked in a browser; happy-dom lays nothing out.
    const { violations } = await axe.run(container, { rules: { 'color-contrast': { enabled: false } } });
    expect(violations.map((v) => `${v.id}: ${v.nodes[0].html}`)).toEqual([]);
  });
});
