import { useCallback, useEffect, useState } from 'react';
import { query, request } from './api';
import type { FilterState, MapPoints, RecordPage, Summary } from './types';

type Snapshot = {
  key: string;
  page: number;
  filters: FilterState;
  list: RecordPage | null;
  summary: Summary | null;
  points: MapPoints | null;
};
type Errors = { list: string; summary: string; points: string };
// Commit one filter generation together. A failed map never hides successful fruit results.
export function useCatalog(filters: FilterState, page: number, pageSize: number, sort: string) {
  const [state, setState] = useState<{
    snapshot: Snapshot | null;
    loading: boolean;
    errors: Errors;
  }>({
    snapshot: null,
    loading: true,
    errors: { list: '', summary: '', points: '' },
  });
  const [revision, setRevision] = useState(0);
  const retry = useCallback(() => setRevision((value) => value + 1), []);
  const filterQuery = query(filters);
  const listQuery = query(filters, { page, page_size: pageSize, sort });
  useEffect(() => {
    const controller = new AbortController();
    setState((old) => ({ ...old, loading: true }));
    Promise.allSettled([
      request<RecordPage>('/api/records?' + listQuery, controller.signal),
      request<Summary>('/api/summary?' + filterQuery, controller.signal),
      request<MapPoints>('/api/map-points?' + filterQuery, controller.signal),
    ]).then(([list, summary, points]) => {
      if (controller.signal.aborted) return;
      const error = (value: PromiseSettledResult<unknown>) =>
        value.status === 'rejected'
          ? value.reason instanceof Error
            ? value.reason.message
            : '暂时无法加载，请重试。'
          : '';
      setState({
        loading: false,
        snapshot: {
          key: listQuery,
          page,
          filters: { ...filters },
          list: list.status === 'fulfilled' ? list.value : null,
          summary: summary.status === 'fulfilled' ? summary.value : null,
          points: points.status === 'fulfilled' ? points.value : null,
        },
        errors: { list: error(list), summary: error(summary), points: error(points) },
      });
    });
    return () => controller.abort();
  }, [filterQuery, listQuery, revision]);
  return { ...state, loading: state.loading || state.snapshot?.key !== listQuery, retry };
}
