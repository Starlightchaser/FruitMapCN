import { useCallback, useEffect, useRef, useState } from 'react';
import { emptyFilters, type FilterState } from './types';

export type AtlasLocation = {
  filters: FilterState;
  page: number;
  pageSize: number;
  sort: string;
  detail: number | null;
};
const statuses = ['', 'verified', 'sourced', 'estimated', 'pending'];
const sorts = ['discovery', 'default', 'name', 'status', 'updated'];
const tastes = ['', 'documented', '清甜', '酸甜', '浓甜', '脆爽', '软糯', '浓香'];
const clean = (value: string | null) => (value || '').trim().slice(0, 120);
export function readAtlasLocation(search = window.location.search): AtlasLocation {
  const params = new URLSearchParams(search);
  const rawMonth = params.get('month');
  const month =
    rawMonth === 'all'
      ? null
      : rawMonth && /^(?:[1-9]|1[0-2])$/.test(rawMonth)
        ? Number(rawMonth)
        : new Date().getMonth() + 1;
  const province = clean(params.get('province'));
  const status = clean(params.get('month_status'));
  const taste = clean(params.get('taste'));
  const positive = (key: string, maximum: number) => {
    const raw = params.get(key) || '';
    return /^[1-9]\d*$/.test(raw) && Number(raw) <= maximum ? Number(raw) : null;
  };
  return {
    filters: {
      ...emptyFilters,
      month,
      province,
      category: clean(params.get('category')),
      county: province ? clean(params.get('county')) : '',
      q: clean(params.get('q')),
      month_status: (statuses.includes(status) ? status : '') as FilterState['month_status'],
      taste: tastes.includes(taste) ? taste : '',
    },
    page: positive('page', 100000) || 1,
    pageSize: [12, 24, 30].includes(Number(params.get('page_size')))
      ? Number(params.get('page_size'))
      : 12,
    sort: sorts.includes(params.get('sort') || '') ? params.get('sort')! : 'discovery',
    detail: positive('detail', Number.MAX_SAFE_INTEGER),
  };
}
export function atlasSearch(state: AtlasLocation): string {
  const params = new URLSearchParams();
  params.set('month', state.filters.month === null ? 'all' : String(state.filters.month));
  Object.entries(state.filters).forEach(([key, value]) => {
    if (key !== 'month' && value) params.set(key, String(value));
  });
  if (state.page > 1) params.set('page', String(state.page));
  if (state.pageSize !== 12) params.set('page_size', String(state.pageSize));
  if (state.sort !== 'discovery') params.set('sort', state.sort);
  if (state.detail !== null) params.set('detail', String(state.detail));
  return '?' + params.toString();
}
export function useAtlasLocation() {
  const [state, setState] = useState(readAtlasLocation);
  const latest = useRef(state);
  latest.current = state;
  useEffect(() => {
    const restore = () => {
      const next = readAtlasLocation();
      latest.current = next;
      setState(next);
    };
    window.addEventListener('popstate', restore);
    return () => window.removeEventListener('popstate', restore);
  }, []);
  const navigate = useCallback((change: Partial<AtlasLocation>, replace = false) => {
    const next = { ...latest.current, ...change };
    latest.current = next;
    setState(next);
    const href = window.location.pathname + atlasSearch(next) + window.location.hash;
    window.history[replace ? 'replaceState' : 'pushState'](null, '', href);
  }, []);
  const updateFilters = useCallback(
    (change: Partial<FilterState>, replace = false) => {
      const filters = { ...latest.current.filters, ...change };
      if ('province' in change && !('county' in change)) filters.county = '';
      navigate({ filters, page: 1, detail: null }, replace);
    },
    [navigate],
  );
  return { ...state, navigate, updateFilters };
}
