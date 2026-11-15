import { describe, expect, it } from 'vitest';
import { atlasSearch, readAtlasLocation } from './atlasState';

describe('restorable atlas links', () => {
  it('sanitizes unsupported API values and a county with no province', () => {
    const state = readAtlasLocation(
      '?month=99&page=-2&page_size=999&sort=bad&month_status=bad&taste=bad&county=甲县&detail=NaN',
    );
    expect(state.filters.month).toBe(new Date().getMonth() + 1);
    expect(state.filters.month_status).toBe('');
    expect(state.filters.taste).toBe('');
    expect(state.filters.county).toBe('');
    expect(state.page).toBe(1);
    expect(state.pageSize).toBe(12);
    expect(state.sort).toBe('discovery');
    expect(state.detail).toBeNull();
  });
  it('round-trips explicit all-year selection, Unicode search, page size, and detail', () => {
    const state = readAtlasLocation(
      '?month=all&province=陕西省&county=洛川县&q=苹果%26梨&page=2&page_size=30&sort=name&detail=12',
    );
    expect(readAtlasLocation(atlasSearch(state))).toEqual(state);
    expect(state.filters.month).toBeNull();
    expect(state.filters.q).toBe('苹果&梨');
    expect(state.pageSize).toBe(30);
    expect(atlasSearch(state)).toContain('month=all');
  });
});
