import { useEffect, useMemo, useRef, useState, type PointerEvent } from 'react';
import { Maximize2, Minus, Plus, Globe2 } from 'lucide-react';
import { ErrorState } from './components';
import { useResource } from './hooks';
import ProvinceBubbleLayer from './ProvinceBubbleLayer';
import { makeProvinceBubbles, provinceTierScale, type ProvinceBubble } from './provinceBubbles';
import { FruitIcon, fruitIconUrl } from './FruitIcon';
import {
  createBoundaryProjection,
  defaultMapView,
  geometryPath,
  type BoundaryCollection,
} from './datavGeometry';
import type { MapConfig, MapPoint, MapPoints } from './types';

type MapView = { scale: number; x: number; y: number };

export default function DataVMap({
  points,
  province,
  county,
  onProvince,
  onSelect,
}: {
  config: MapConfig;
  points: MapPoints | null;
  province: string;
  county: string;
  onProvince?: (name: string) => void;
  onSelect: (point: MapPoint) => void;
}) {
  const boundary = useResource<BoundaryCollection>('/api/map-boundary');
  const svg = useRef<SVGSVGElement>(null);
  const [adjustedView, setAdjustedView] = useState<MapView | null>(null);
  const drag = useRef<{
    x: number;
    y: number;
    startX: number;
    startY: number;
    moved: boolean;
  } | null>(null);
  const ignoreClick = useRef(false);
  const projection = useMemo(
    () => (boundary.data ? createBoundaryProjection(boundary.data) : null),
    [boundary.data],
  );
  const paths = useMemo(
    () =>
      boundary.data && projection
        ? boundary.data.features.map((feature) => ({
            feature,
            path: geometryPath(feature.geometry, projection),
          }))
        : [],
    [boundary.data, projection],
  );
  const homeView = useMemo(
    () => (projection ? defaultMapView(projection) : { scale: 1, x: 0, y: 0 }),
    [projection],
  );
  const view = adjustedView ?? homeView;
  const detailMode = Boolean(province) || view.scale >= 2.8;
  const [hoveredPoint, setHoveredPoint] = useState<string | null>(null);
  const [pinnedPoint, setPinnedPoint] = useState<string | null>(null);
  const hoverClose = useRef<ReturnType<typeof setTimeout> | null>(null);
  function keepHover() {
    if (hoverClose.current) clearTimeout(hoverClose.current);
  }
  function leaveHover() {
    keepHover();
    hoverClose.current = setTimeout(() => {
      setHoveredPoint(null);
      setHoveredProvince(null);
    }, 220);
  }
  useEffect(() => () => keepHover(), []);
  const localities = points?.administrative_points ?? [];
  const activePoint = detailMode
    ? localities.find((point) => point.county_code === (pinnedPoint ?? hoveredPoint))
    : null;
  function setView(next: MapView | ((old: MapView) => MapView)) {
    setAdjustedView((old) => (typeof next === 'function' ? next(old ?? homeView) : next));
  }
  const [hoveredProvince, setHoveredProvince] = useState<ProvinceBubble | null>(null);
  const bubbles = useMemo(
    () =>
      boundary.data ? makeProvinceBubbles(boundary.data, points?.province_aggregates || []) : [],
    [boundary.data, points],
  );
  const coveredCount = bubbles.reduce((total, bubble) => total + bubble.record_count, 0);
  const tiers = provinceTierScale(bubbles);
  const totalCount = points?.total_count ?? coveredCount;
  const activeTooltip =
    !detailMode &&
    hoveredProvince &&
    bubbles.find((bubble) => bubble.province === hoveredProvince.province);
  const markers = useMemo(() => {
    if (!projection) return [];
    const positions = localities.map((point) => {
      const [px, py] = projection([point.longitude, point.latitude]);
      return { point, x: px * view.scale + view.x, y: py * view.scale + view.y };
    });
    return positions
      .map((marker) => {
        const nearest = positions.reduce(
          (distance, other) =>
            other === marker
              ? distance
              : Math.min(distance, Math.hypot(marker.x - other.x, marker.y - other.y)),
          Infinity,
        );
        const desired =
          marker.point.record_count === 1
            ? 13
            : Math.min(19, 10 + Math.log2(marker.point.record_count + 1) * 2);
        return { ...marker, radius: Math.max(8, Math.min(desired, nearest * 0.43)) };
      })
      .filter((marker) => marker.x >= -25 && marker.x <= 925 && marker.y >= -25 && marker.y <= 675);
  }, [localities, projection, view]);

  useEffect(() => {
    setPinnedPoint(null);
    setHoveredPoint(null);
    if (!projection || !province || !boundary.data) return;
    const feature = boundary.data.features.find((item) => item.properties.name === province);
    if (!feature) return;
    const positions: [number, number][] = [];
    function collect(value: unknown) {
      if (!Array.isArray(value)) return;
      if (typeof value[0] === 'number' && typeof value[1] === 'number')
        positions.push(projection!([value[0], value[1]]));
      else value.forEach(collect);
    }
    collect(feature.geometry.coordinates);
    if (!positions.length) return;
    const xs = positions.map((p) => p[0]),
      ys = positions.map((p) => p[1]);
    const minX = Math.min(...xs),
      maxX = Math.max(...xs),
      minY = Math.min(...ys),
      maxY = Math.max(...ys);
    const scale = Math.min(
      8,
      Math.max(2, Math.min(650 / Math.max(1, maxX - minX), 430 / Math.max(1, maxY - minY))),
    );
    setAdjustedView({
      scale,
      x: 450 - ((minX + maxX) / 2) * scale,
      y: 320 - ((minY + maxY) / 2) * scale,
    });
  }, [province, projection, boundary.data]);

  function zoom(factor: number, anchor = { x: 450, y: 325 }) {
    setView((old) => {
      const scale = Math.max(1, Math.min(8, old.scale * factor));
      if (scale === 1) return { scale: 1, x: 0, y: 0 };
      return {
        scale,
        x: anchor.x - ((anchor.x - old.x) * scale) / old.scale,
        y: anchor.y - ((anchor.y - old.y) * scale) / old.scale,
      };
    });
  }
  useEffect(() => {
    const node = svg.current;
    if (!node) return;
    const wheel = (event: WheelEvent) => {
      event.preventDefault();
      const rect = node.getBoundingClientRect();
      const matrix = node.getScreenCTM();
      if (matrix) {
        const anchor = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
        zoom(event.deltaY < 0 ? 1.15 : 1 / 1.15, anchor);
      } else
        zoom(event.deltaY < 0 ? 1.15 : 1 / 1.15, {
          x: ((event.clientX - rect.left) * 900) / rect.width,
          y: ((event.clientY - rect.top) * 650) / rect.height,
        });
    };
    node.addEventListener('wheel', wheel, { passive: false });
    return () => node.removeEventListener('wheel', wheel);
  }, [boundary.data]);
  function pointerMove(event: PointerEvent<SVGSVGElement>) {
    const current = drag.current;
    if (!current) return;
    const matrix = event.currentTarget.getScreenCTM();
    if (!matrix) return;
    const start = new DOMPoint(current.x, current.y).matrixTransform(matrix.inverse());
    const end = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    if (Math.abs(event.clientX - current.x) + Math.abs(event.clientY - current.y) > 4) {
      current.moved = true;
      ignoreClick.current = true;
      event.currentTarget.setPointerCapture(event.pointerId);
      setView((old) => ({
        ...old,
        x: current.startX + end.x - start.x,
        y: current.startY + end.y - start.y,
      }));
    }
  }
  function selectProvince(name?: string) {
    if (name && !ignoreClick.current) onProvince?.(name);
  }

  if (boundary.error)
    return (
      <div className="map-unconfigured">
        <ErrorState message={boundary.error} retry={boundary.retry} />
      </div>
    );
  if (!boundary.data || !projection)
    return (
      <div className="map-unconfigured">
        <p>正在加载 DataV 底图…</p>
      </div>
    );
  return (
    <>
      <svg
        ref={svg}
        className="datav-svg"
        viewBox="0 0 900 650"
        aria-label="DataV 中国省级边界地图"
        onPointerDown={(event) => {
          if (event.button === 0) {
            ignoreClick.current = false;
            drag.current = {
              x: event.clientX,
              y: event.clientY,
              startX: view.x,
              startY: view.y,
              moved: false,
            };
          }
        }}
        onPointerMove={pointerMove}
        onPointerUp={() => {
          drag.current = null;
        }}
        onPointerCancel={() => {
          drag.current = null;
        }}
      >
        <g transform={`translate(${view.x} ${view.y}) scale(${view.scale})`}>
          {paths.map(({ feature, path }, index) => (
            <path
              key={feature.properties.adcode ?? index}
              d={path}
              className={`datav-province ${feature.properties.name && province === feature.properties.name ? 'selected' : ''}`}
              fillRule="evenodd"
              vectorEffect="non-scaling-stroke"
              role={feature.properties.name ? 'button' : undefined}
              tabIndex={feature.properties.name ? 0 : undefined}
              aria-label={feature.properties.name ? `筛选${feature.properties.name}` : undefined}
              onClick={() => selectProvince(feature.properties.name)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault();
                  selectProvince(feature.properties.name);
                }
              }}
            >
              <title>{feature.properties.name || 'DataV 原始未命名几何'}</title>
            </path>
          ))}
          {paths.map(({ feature }, index) => {
            const center = feature.properties.centroid || feature.properties.center;
            if (!center || !feature.properties.name) return null;
            const [x, y] = projection(center);
            return (
              <text key={index} x={x} y={y} className="datav-label" fontSize={12 / view.scale}>
                {feature.properties.name.replace(
                  /(?:省|市|(?:壮族|维吾尔|回族)?自治区|特别行政区)$/,
                  '',
                )}
              </text>
            );
          })}
        </g>
        {!detailMode && (
          <ProvinceBubbleLayer
            bubbles={bubbles}
            project={projection}
            view={view}
            selected={province}
            onSelect={selectProvince}
            onHover={(bubble) => {
              if (bubble) {
                keepHover();
                setHoveredProvince(bubble);
              } else leaveHover();
            }}
          />
        )}
        {detailMode && (
          <g className="locality-points" aria-label="市县产区散点">
            {markers.map(({ point, x, y, radius }) => {
              const active =
                point.county === county || point.county_code === (pinnedPoint ?? hoveredPoint);
              const palette = ['#3f7c6d', '#6b9b7c', '#9caf70', '#b69a49', '#558c80'];
              const colorIndex =
                [...(point.distribution?.[0]?.category || point.county)].reduce(
                  (n, c) => n + c.charCodeAt(0),
                  0,
                ) % palette.length;
              const icon =
                point.record_count === 1
                  ? fruitIconUrl(point.distribution?.[0]?.category || '')
                  : undefined;
              return (
                <g
                  key={point.county_code}
                  className={`locality-point ${icon ? 'with-fruit' : ''} ${active ? 'selected' : ''}`}
                  transform={`translate(${x} ${y})`}
                  role="button"
                  tabIndex={0}
                  data-level={point.level || 'county'}
                  aria-label={`${point.county}，${point.record_count}条水果记录`}
                  onPointerDown={(e) => e.stopPropagation()}
                  onClick={(e) => {
                    e.stopPropagation();
                    keepHover();
                    setPinnedPoint(point.county_code);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      keepHover();
                      setPinnedPoint(point.county_code);
                    }
                  }}
                  onMouseEnter={() => {
                    keepHover();
                    setPinnedPoint(null);
                    setHoveredPoint(point.county_code);
                  }}
                  onMouseLeave={leaveHover}
                  onFocus={() => {
                    keepHover();
                    setHoveredPoint(point.county_code);
                  }}
                  onBlur={leaveHover}
                >
                  <circle r={radius + 5} fill="transparent" />
                  <circle
                    className="locality-dot"
                    r={radius}
                    fill={active ? '#e4ad3b' : icon ? '#fffdf8' : palette[colorIndex]}
                  />
                  {icon ? (
                    <image
                      className="locality-fruit-icon"
                      href={icon}
                      x={-radius * 0.78}
                      y={-radius * 0.78}
                      width={radius * 1.56}
                      height={radius * 1.56}
                      aria-hidden="true"
                    />
                  ) : (
                    <text
                      textAnchor="middle"
                      dominantBaseline="central"
                      fill={active ? '#493608' : '#fff'}
                      fontSize={point.record_count >= 100 ? '9' : '11'}
                    >
                      {point.record_count}
                    </text>
                  )}
                  <title>
                    {point.county} · {point.record_count}条记录
                  </title>
                </g>
              );
            })}
          </g>
        )}
      </svg>
      <div className="map-controls glass">
        <button aria-label="放大地图" onClick={() => zoom(1.4)}>
          <Plus size={17} />
        </button>
        <button aria-label="缩小地图" onClick={() => zoom(1 / 1.4)}>
          <Minus size={17} />
        </button>
        <button
          aria-label="恢复默认视角"
          title="恢复默认视角"
          onClick={() => setView(defaultMapView(projection))}
        >
          <Maximize2 size={16} />
        </button>
        <button
          aria-label="查看完整全国地图"
          title="查看完整全国地图"
          onClick={() => setView({ scale: 1, x: 0, y: 0 })}
        >
          <Globe2 size={16} />
        </button>
      </div>
      <button
        className="map-overview glass"
        aria-label="查看全国全貌"
        onClick={() => setView({ scale: 1, x: 0, y: 0 })}
      >
        <svg viewBox="0 0 900 650" aria-hidden="true">
          {paths.map(({ feature, path }, index) => (
            <path
              key={index}
              d={path}
              fillRule="evenodd"
              className={feature.properties.name === province ? 'selected' : ''}
            />
          ))}
        </svg>
        <span>全国全貌</span>
      </button>
      <span className="province-bubble-mode">{detailMode ? '市县产区散点' : '按省汇总'}</span>
      <div className="province-bubble-coverage">
        {detailMode
          ? `已定位 ${localities.reduce((n, p) => n + p.record_count, 0)} / ${totalCount} 条${points?.administrative_unmatched_count ? ` · ${points.administrative_unmatched_count} 条待匹配` : ''}`
          : points && !points.province_aggregates
            ? '请重启后端以加载省级气泡'
            : `已汇总 ${coveredCount} / ${totalCount} 条${totalCount > coveredCount ? ` · ${totalCount - coveredCount} 条产区待归属` : ''}`}
      </div>
      {!detailMode && tiers.maximum > 0 && (
        <div className="province-tier-legend" aria-label="省级记录数量分档">
          <span>
            <i className="tier-t1" />
            T1 {tiers.middleMax < tiers.maximum ? `${tiers.middleMax + 1}–${tiers.maximum}` : '—'}
          </span>
          <span>
            <i className="tier-t2" />
            T2 {tiers.lowMax < tiers.middleMax ? `${tiers.lowMax + 1}–${tiers.middleMax}` : '—'}
          </span>
          <span>
            <i className="tier-t3" />
            T3 1–{tiers.lowMax}
          </span>
        </div>
      )}
      {activeTooltip && (
        <div
          className="province-bubble-tooltip region-hover-card glass"
          role="dialog"
          aria-label={`${activeTooltip.province}产区统计`}
          onMouseEnter={keepHover}
          onMouseLeave={leaveHover}
        >
          <h3 className="popup-place">{activeTooltip.province}</h3>
          <PopupStatistics point={activeTooltip} />
          <button className="primary" onClick={() => onProvince?.(activeTooltip.province)}>
            查看该省水果
          </button>
        </div>
      )}
      {activePoint && (
        <div
          className="province-bubble-tooltip locality-tooltip glass"
          role="dialog"
          aria-label={`${activePoint.county}产区统计`}
          onMouseEnter={keepHover}
          onMouseLeave={leaveHover}
        >
          <button
            className="popup-close"
            aria-label="关闭产区统计"
            onClick={() => {
              setPinnedPoint(null);
              setHoveredPoint(null);
            }}
          >
            ×
          </button>
          <h3 className="popup-place">{activePoint.county}</h3>
          <p className="popup-region">
            {[
              activePoint.province,
              activePoint.city && activePoint.city !== activePoint.county ? activePoint.city : '',
            ]
              .filter(Boolean)
              .join(' · ')}
          </p>
          <PopupStatistics point={activePoint} />
          <button
            className="primary"
            onClick={() => {
              onSelect(activePoint);
              setPinnedPoint(null);
              setHoveredPoint(null);
            }}
          >
            查看该{activePoint.level === 'city' ? '市' : '县域'}水果
          </button>
        </div>
      )}
    </>
  );
}

function PopupStatistics({
  point,
}: {
  point: {
    record_count: number;
    categories?: number;
    estimated_count: number;
    distribution?: { category: string; count: number }[];
  };
}) {
  return (
    <section className="popup-statistics">
      <div className="popup-numbers">
        <span>
          <strong>{point.categories ?? point.distribution?.length ?? '—'}</strong> 类水果
        </span>
        <span>
          <strong>{point.record_count}</strong> 条记录
        </span>
      </div>
      {point.distribution && (
        <ul>
          {point.distribution.slice(0, 4).map((item) => (
            <li key={item.category}>
              <FruitIcon category={item.category} />
              <span>{item.category}</span>
              <strong>{item.count}</strong>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
