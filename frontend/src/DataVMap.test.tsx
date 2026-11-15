import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import DataVMap from './DataVMap';
import { createBoundaryProjection, geometryPath, type BoundaryCollection } from './datavGeometry';
import type { MapPoints } from './types';

const boundary: BoundaryCollection = {
  type: 'FeatureCollection',
  features: [
    {
      type: 'Feature',
      properties: { name: '陕西省', adcode: 610000, center: [108, 35] },
      geometry: {
        type: 'Polygon',
        coordinates: [
          [
            [105, 32],
            [111, 32],
            [111, 37],
            [105, 37],
            [105, 32],
          ],
        ],
      },
    },
    {
      type: 'Feature',
      properties: { name: '台湾省', adcode: 710000, center: [121, 24] },
      geometry: {
        type: 'MultiPolygon',
        coordinates: [
          [
            [
              [120, 22],
              [122, 22],
              [122, 25],
              [120, 25],
              [120, 22],
            ],
          ],
        ],
      },
    },
    {
      type: 'Feature',
      properties: {},
      geometry: {
        type: 'MultiPolygon',
        coordinates: [
          [
            [
              [110, 3.4],
              [111, 3.4],
              [111, 5],
              [110, 5],
              [110, 3.4],
            ],
          ],
        ],
      },
    },
  ],
};
const config = {
  provider: 'datav' as const,
  configured: true,
  js_key: '',
  attribution: 'DataV',
  review_number: '',
  publication_approved: false,
};
beforeEach(() =>
  vi.stubGlobal(
    'fetch',
    vi.fn(
      async () =>
        new Response(JSON.stringify(boundary), {
          status: 200,
          headers: { 'Content-Type': 'application/geo+json' },
        }),
    ),
  ),
);
afterEach(() => {
  vi.useRealTimers();
  cleanup();
  vi.unstubAllGlobals();
});

it('renders DataV without a key and selects a province', async () => {
  const onProvince = vi.fn();
  render(
    <DataVMap
      config={config}
      points={{ points: [], unresolved_count: 441 }}
      province=""
      county=""
      onProvince={onProvince}
      onSelect={() => {}}
    />,
  );
  const shaanxi = await screen.findByRole('button', { name: '筛选陕西省' });
  expect(screen.getByRole('button', { name: '筛选台湾省' })).toBeTruthy();
  fireEvent.click(shaanxi);
  expect(onProvince).toHaveBeenCalledWith('陕西省');
  expect(fetch).toHaveBeenCalledWith('/api/map-boundary', expect.anything());
  const group = document.querySelector('svg.datav-svg > g')!;
  const initial = group.getAttribute('transform');
  expect(initial).toContain('scale(1.65)');
  fireEvent.click(screen.getByRole('button', { name: '放大地图' }));
  expect(group.getAttribute('transform')).not.toBe(initial);
  fireEvent.click(screen.getByRole('button', { name: '恢复默认视角' }));
  expect(group.getAttribute('transform')).toBe(initial);
  fireEvent.click(screen.getByRole('button', { name: '查看完整全国地图' }));
  expect(group.getAttribute('transform')).toBe('translate(0 0) scale(1)');
  expect(document.querySelectorAll('path.datav-province')).toHaveLength(3);
  expect(document.querySelectorAll('.map-overview path')).toHaveLength(3);
});

it('fits all geometry including the unnamed southern feature without modifying coordinates', () => {
  const original = JSON.stringify(boundary);
  const project = createBoundaryProjection(boundary);
  for (const point of [
    [105, 37],
    [122, 25],
    [110, 3.4],
  ] as [number, number][]) {
    const [x, y] = project(point);
    expect(x).toBeGreaterThanOrEqual(0);
    expect(x).toBeLessThanOrEqual(900);
    expect(y).toBeGreaterThanOrEqual(0);
    expect(y).toBeLessThanOrEqual(650);
  }
  expect(geometryPath(boundary.features[1].geometry, project)).toMatch(/^M.*Z$/);
  expect(JSON.stringify(boundary)).toBe(original);
});

it('switches to city/county points on zoom and opens statistics before applying a county filter', async () => {
  const onSelect = vi.fn();
  const point = {
    county_code: '610629',
    county: '洛川县',
    province: '陕西省',
    longitude: 108,
    latitude: 35,
    coordinate_system: 'DATAV_SOURCE',
    record_count: 7,
    estimated_count: 2,
    sourced_count: 5,
    verified_count: 0,
    pending_count: 0,
    categories: 2,
    distribution: [
      { category: '苹果', count: 6 },
      { category: '梨', count: 1 },
    ],
  };
  const single = {
    ...point,
    county_code: '610630',
    county: '测试县',
    longitude: 109,
    record_count: 1,
    categories: 1,
    distribution: [{ category: '梨', count: 1 }],
  };
  render(
    <DataVMap
      config={config}
      points={{
        points: [],
        unresolved_count: 8,
        administrative_points: [point, single],
        total_count: 8,
      }}
      province=""
      county=""
      onSelect={onSelect}
    />,
  );
  await screen.findByRole('button', { name: '筛选陕西省' });
  expect(screen.queryByRole('button', { name: '洛川县，7条水果记录' })).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: '放大地图' }));
  fireEvent.click(screen.getByRole('button', { name: '放大地图' }));
  expect(
    screen
      .getByRole('button', { name: '测试县，1条水果记录' })
      .querySelector('image')
      ?.getAttribute('href'),
  ).toBeTruthy();
  expect(
    screen.getByRole('button', { name: '洛川县，7条水果记录' }).querySelector('text')?.textContent,
  ).toBe('7');
  vi.useFakeTimers();
  fireEvent.mouseEnter(screen.getByRole('button', { name: '洛川县，7条水果记录' }));
  fireEvent.mouseLeave(screen.getByRole('button', { name: '洛川县，7条水果记录' }));
  fireEvent.mouseEnter(screen.getByRole('dialog', { name: '洛川县产区统计' }));
  act(() => vi.advanceTimersByTime(300));
  expect(screen.getByRole('dialog', { name: '洛川县产区统计' }).textContent).toContain('2 类水果');
  expect(screen.getByRole('dialog', { name: '洛川县产区统计' }).textContent).not.toContain('估算');
  vi.useRealTimers();
  fireEvent.click(screen.getByRole('button', { name: '洛川县，7条水果记录' }));
  expect(screen.getByRole('dialog', { name: '洛川县产区统计' }).textContent).toContain('苹果');
  expect(
    screen.getByRole('dialog', { name: '洛川县产区统计' }).querySelector('h3')?.textContent,
  ).toBe('洛川县');
  expect(
    screen.getByRole('dialog', { name: '洛川县产区统计' }).querySelector('.popup-region')
      ?.textContent,
  ).toBe('陕西省');
  expect(onSelect).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: '查看该县域水果' }));
  expect(onSelect).toHaveBeenCalledWith(point);
});

it('shows one bubble per matched province even without county coordinates and filters on click', async () => {
  const onProvince = vi.fn();
  const points: MapPoints = {
    points: [],
    unresolved_count: 12,
    total_count: 12,
    province_aggregates: [
      {
        province: '陕西省',
        record_count: 9,
        estimated_count: 5,
        sourced_count: 2,
        verified_count: 1,
        pending_count: 1,
      },
      {
        province: '台湾省',
        record_count: 2,
        estimated_count: 2,
        sourced_count: 0,
        verified_count: 0,
        pending_count: 0,
      },
      {
        province: '跨省记录',
        record_count: 1,
        estimated_count: 1,
        sourced_count: 0,
        verified_count: 0,
        pending_count: 0,
      },
    ],
  };
  const { rerender } = render(
    <DataVMap
      config={config}
      points={points}
      province=""
      county=""
      onProvince={onProvince}
      onSelect={() => {}}
    />,
  );
  const bubble = await screen.findByRole('button', { name: '陕西省省级汇总，9条水果记录' });
  expect(bubble.getAttribute('data-tier')).toBe('t1');
  expect(document.querySelectorAll('.province-bubble')).toHaveLength(2);
  expect(screen.getByText('已汇总 11 / 12 条 · 1 条产区待归属')).toBeTruthy();
  const radius = Number(bubble.querySelector('.bubble-fill')!.getAttribute('r'));
  const smaller = screen.getByRole('button', { name: '台湾省省级汇总，2条水果记录' });
  expect(smaller.getAttribute('data-tier')).toBe('t3');
  expect(radius).toBeGreaterThan(Number(smaller.querySelector('.bubble-fill')!.getAttribute('r')));
  fireEvent.mouseEnter(bubble);
  expect(screen.getByRole('dialog', { name: '陕西省产区统计' }).textContent).toContain('9 条记录');
  expect(
    screen.getByRole('dialog', { name: '陕西省产区统计' }).querySelector('h3')?.textContent,
  ).toBe('陕西省');
  expect(screen.getByRole('button', { name: '查看该省水果' })).toBeTruthy();
  fireEvent.click(bubble);
  expect(onProvince).toHaveBeenCalledWith('陕西省');
  fireEvent.mouseLeave(bubble);
  await waitFor(() => expect(screen.queryByRole('dialog', { name: '陕西省产区统计' })).toBeNull());
  fireEvent.keyDown(smaller, { key: 'Enter' });
  expect(onProvince).toHaveBeenLastCalledWith('台湾省');
  const filtered: MapPoints = {
    ...points,
    total_count: 1,
    province_aggregates: [
      {
        ...points.province_aggregates![0],
        record_count: 1,
        estimated_count: 1,
        sourced_count: 0,
        verified_count: 0,
        pending_count: 0,
      },
    ],
  };
  rerender(
    <DataVMap
      config={config}
      points={filtered}
      province="陕西省"
      county=""
      onProvince={onProvince}
      onSelect={() => {}}
    />,
  );
  expect(screen.getByText('市县产区散点')).toBeTruthy();
  expect(document.querySelectorAll('.province-bubble')).toHaveLength(0);
  expect(screen.getByText('已定位 0 / 1 条')).toBeTruthy();
});
