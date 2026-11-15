import { useEffect, useRef, useState, type FormEvent } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  ChevronRight,
  Info,
  LogOut,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react';
import { request } from './api';
import { useResource } from './hooks';
import { useCatalog } from './useCatalog';
import { useAtlasLocation } from './atlasState';
import { Detail, ErrorState, FruitCard, Modal } from './components';
import { FruitIcon } from './FruitIcon';
import { MapPanel } from './MapPanel';
import MapStatistics from './MapStatistics';
import {
  emptyFilters,
  statusLabels,
  type FilterState,
  type FilterOptions,
  type PublicConfig,
} from './types';

function LoginScreen({ onLogin }: { onLogin: () => void }) {
  const [password, setPassword] = useState(''),
    [error, setError] = useState(''),
    [busy, setBusy] = useState(false);
  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      await request('/api/auth/login', undefined, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ password }),
      });
      onLogin();
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="login-page">
      <form className="login-panel panel" onSubmit={submit}>
        <FruitIcon category="桃" className="atlas-brand-fruit" />
        <h1>国产水果赏味地图</h1>
        <p>输入访问密码，继续探索产地与时令。</p>
        <label htmlFor="password">访问密码</label>
        <input
          id="password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy}>
          {busy ? '正在登录…' : '进入地图'}
        </button>
      </form>
    </main>
  );
}

function Atlas({ privateMode, onLogout }: { privateMode: boolean; onLogout: () => void }) {
  const { filters, page, pageSize, sort, detail, navigate, updateFilters } = useAtlasLocation();
  const [search, setSearch] = useState(filters.q);
  const [more, setMore] = useState(false);
  const [info, setInfo] = useState<'about' | 'help' | null>(null);
  const options = useResource<FilterOptions>('/api/filters');
  const config = useResource<PublicConfig>('/api/config');
  const catalog = useCatalog(filters, page, pageSize, sort);
  const snapshot = catalog.snapshot;
  const list = snapshot?.list;
  const summary = snapshot?.summary;
  const points = snapshot?.points;
  const displayed = snapshot?.filters || filters;
  const scope = displayed.county || displayed.province || '全国';
  const monthLabel = displayed.month ? `${displayed.month}月` : '全年';
  const resultScroll = useRef<HTMLDivElement>(null);
  const returnFocus = useRef<number | null>(null);
  const resultKey = JSON.stringify({ filters, page, pageSize, sort });
  const previousResults = useRef(resultKey);
  const counties =
    options.data?.counties.filter((c) => !filters.province || c.province === filters.province) ||
    [];
  const selected = list?.items.findIndex((record) => record.id === detail) ?? -1;
  const pageCount = list?.total_pages || 0;
  const extraCount =
    Number(!!filters.category) +
    Number(!!filters.province) +
    Number(!!filters.county) +
    Number(!!filters.month_status) +
    Number(!!filters.taste);
  const active = !!(
    filters.category ||
    filters.province ||
    filters.county ||
    filters.month_status ||
    filters.q ||
    filters.taste
  );
  const chips: { key: keyof FilterState; label: string }[] = [
    ...(filters.category ? [{ key: 'category' as const, label: `水果：${filters.category}` }] : []),
    ...(filters.province ? [{ key: 'province' as const, label: `产区：${filters.province}` }] : []),
    ...(filters.county ? [{ key: 'county' as const, label: `县域：${filters.county}` }] : []),
    ...(filters.q ? [{ key: 'q' as const, label: `搜索：${filters.q}` }] : []),
    ...(filters.month_status
      ? [{ key: 'month_status' as const, label: statusLabels[filters.month_status] }]
      : []),
    ...(filters.taste ? [{ key: 'taste' as const, label: `已有口味条件：${filters.taste}` }] : []),
  ];
  useEffect(() => {
    setSearch(filters.q);
  }, [filters.q]);
  useEffect(() => {
    const timer = setTimeout(() => {
      if (search.trim() !== filters.q) updateFilters({ q: search.trim() }, true);
    }, 300);
    return () => clearTimeout(timer);
  }, [search, filters.q, updateFilters]);
  useEffect(() => {
    if (previousResults.current !== resultKey && resultScroll.current)
      resultScroll.current.scrollTop = 0;
    previousResults.current = resultKey;
  }, [resultKey]);
  useEffect(() => {
    if (
      !catalog.loading &&
      snapshot?.page === page &&
      list &&
      page > Math.max(1, list.total_pages)
    ) {
      navigate({ page: Math.max(1, list.total_pages), detail: null }, true);
    }
  }, [catalog.loading, snapshot?.page, list, page, navigate]);
  useEffect(() => {
    if (detail === null && returnFocus.current !== null) {
      const id = returnFocus.current;
      returnFocus.current = null;
      requestAnimationFrame(() =>
        document
          .querySelector<HTMLButtonElement>(`[data-record-id="${id}"]`)
          ?.focus({ preventScroll: true }),
      );
    }
  }, [detail]);
  useEffect(() => {
    document.documentElement.dataset.theme = 'white';
  }, []);
  function remove(key: keyof FilterState) {
    if (key === 'q') setSearch('');
    updateFilters({ [key]: '' });
  }
  function clearOther() {
    setSearch('');
    navigate({ filters: { ...emptyFilters, month: filters.month }, page: 1, detail: null });
  }
  function closeDetail() {
    returnFocus.current = detail;
    navigate({ detail: null }, true);
  }
  function chooseRecord(id: number) {
    returnFocus.current = id;
    navigate({ detail: id });
  }
  return (
    <div className="app-shell atlas-app">
      <header className="page-header">
        <div className="brand">
          <FruitIcon category="桃" className="atlas-brand-fruit" />
          <div>
            <h1>国产水果赏味地图</h1>
            <p>跟随月份与产区，发现不同地方的水果</p>
          </div>
        </div>
        <nav aria-label="页面帮助">
          <button className="quiet" onClick={() => setInfo('about')}>
            <Info size={16} />
            资料说明
          </button>
          <button
            className="icon-button"
            aria-label="使用说明"
            title="使用说明"
            onClick={() => setInfo('help')}
          >
            <BookOpen size={17} />
          </button>
          {privateMode && (
            <button
              className="quiet"
              onClick={async () => {
                await request('/api/auth/logout', undefined, { method: 'POST' });
                onLogout();
              }}
            >
              <LogOut size={16} />
              退出
            </button>
          )}
        </nav>
      </header>
      <section className="filter-panel" aria-label="水果筛选">
        <div className="month-row">
          <div className="months" role="group" aria-label="上市月份">
            {[0, ...Array.from({ length: 12 }, (_, i) => i + 1)].map((month) => (
              <button
                key={month}
                className={(filters.month || 0) === month ? 'active' : ''}
                aria-pressed={(filters.month || 0) === month}
                onClick={() => updateFilters({ month: month || null })}
              >
                {month ? `${month}月` : '全年'}
              </button>
            ))}
          </div>
          <button
            className="text-link current-month"
            onClick={() => updateFilters({ month: new Date().getMonth() + 1 })}
          >
            回到本月
          </button>
        </div>
        <div className="filter-row">
          <label className="search-label">
            <span className="visually-hidden">关键词</span>
            <span className="search-box">
              <Search size={17} aria-hidden />
              <input
                type="search"
                aria-label="搜索水果或产地"
                placeholder="搜索水果、品种或产地"
                value={search}
                maxLength={120}
                onChange={(e) => setSearch(e.target.value)}
              />
            </span>
          </label>
          <button
            className={`filter-more ${more || extraCount ? 'selected' : ''}`}
            aria-label="更多筛选"
            aria-expanded={more}
            onClick={() => setMore((value) => !value)}
          >
            <SlidersHorizontal size={16} />
            更多条件{extraCount > 0 && <span className="condition-count">{extraCount}</span>}
          </button>
        </div>
        {more && (
          <div className="advanced">
            <label>
              水果
              <select
                aria-label="水果类目"
                value={filters.category}
                onChange={(e) => updateFilters({ category: e.target.value })}
              >
                <option value="">全部水果</option>
                {options.data?.categories.map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </label>
            <label>
              产区
              <select
                aria-label="省份或产区"
                value={filters.province}
                onChange={(e) => updateFilters({ province: e.target.value, county: '' })}
              >
                <option value="">全国产区</option>
                {options.data?.provinces.map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </label>
            <label className="county-control">
              县域
              <select
                aria-label="县域"
                value={filters.county ? JSON.stringify([filters.province, filters.county]) : ''}
                onChange={(e) => {
                  if (e.target.value) {
                    const [province, county] = JSON.parse(e.target.value);
                    updateFilters({ province, county });
                  } else updateFilters({ county: '' });
                }}
              >
                <option value="">全部县域</option>
                {counties.map((c) => (
                  <option
                    key={JSON.stringify([c.province, c.county])}
                    value={JSON.stringify([c.province, c.county])}
                  >
                    {c.county} · {c.province}
                  </option>
                ))}
              </select>
            </label>
            <div className="status-filters" role="group" aria-label="月份状态">
              <span>月份依据</span>
              {(['', 'verified', 'sourced', 'estimated', 'pending'] as const).map((status) => (
                <button
                  key={status}
                  aria-pressed={filters.month_status === status}
                  className={filters.month_status === status ? 'active' : ''}
                  onClick={() => updateFilters({ month_status: status })}
                >
                  {status ? statusLabels[status] : '全部状态'}
                </button>
              ))}
            </div>
            <p>县域由已有地域资料初步解析；估算月份仅作时令线索。</p>
          </div>
        )}
        {options.error && <ErrorState message="筛选选项未能加载" retry={options.retry} />}
      </section>
      <div className="atlas-context">
        <div className="filter-chips" aria-label="当前筛选条件">
          <span className="scope-label">当前条件</span>
          <span className="month-chip">{filters.month ? `${filters.month}月` : '全年'}</span>
          {chips.length ? (
            chips.map((chip) => (
              <button
                key={chip.key}
                onClick={() => remove(chip.key)}
                aria-label={`移除${chip.label}`}
              >
                {chip.label}
                <X size={13} aria-hidden />
              </button>
            ))
          ) : (
            <span className="muted">全国产区 · 全部水果</span>
          )}
          {active && (
            <button className="clear-conditions" onClick={clearOther}>
              清除其他条件
            </button>
          )}
        </div>
        <span className="update-status" role="status">
          {catalog.loading
            ? snapshot
              ? '正在更新条件，暂显示上次结果…'
              : '正在查找产区与水果…'
            : ''}
        </span>
      </div>
      <main
        className={`atlas-workspace ${catalog.loading ? 'is-updating' : ''}`}
        aria-busy={catalog.loading}
      >
        <div className="map-workspace">
          <div className="map-interaction" inert={catalog.loading || undefined}>
            <MapPanel
              config={config.data?.map || null}
              points={points || null}
              month={displayed.month}
              total={list?.total ?? summary?.total}
              county={displayed.county}
              province={displayed.province}
              onProvince={(province) => updateFilters({ province, county: '' })}
              onSelect={(point) =>
                updateFilters(
                  point.level === 'city'
                    ? { province: point.province, county: '', q: point.county }
                    : { province: point.province, county: point.county },
                )
              }
              error={catalog.errors.points || config.error}
              retry={() => {
                catalog.retry();
                config.retry();
              }}
            />
          </div>
          <MapStatistics
            summary={summary}
            month={monthLabel}
            onCategory={(category) => updateFilters({ category })}
          />
          <div className="map-scope-note">
            <span>
              <strong>{scope}</strong>
              <ChevronRight size={13} />
              {monthLabel}
            </span>
          </div>
        </div>
        <aside className="result-workspace" aria-label="水果结果">
          <section className="results-view" hidden={detail !== null}>
            <header className="results-header">
              <div>
                <h2>{scope === '全国' ? '沿着产区，发现水果' : `${scope}的水果`}</h2>
                <p>
                  {monthLabel} · {list ? `${list.total} 条产品与产地关联` : '正在查询'}
                </p>
              </div>
              <label>
                <span className="visually-hidden">排序</span>
                <select
                  aria-label="排序"
                  value={sort}
                  onChange={(e) => navigate({ sort: e.target.value, page: 1, detail: null })}
                >
                  <option value="discovery">品种交错</option>
                  <option value="default">按类目</option>
                  <option value="name">按名称</option>
                  <option value="status">按月份依据</option>
                  <option value="updated">最近更新</option>
                </select>
              </label>
            </header>
            <div className="compact-summary">
              {catalog.errors.summary ? (
                <button className="text-link" onClick={catalog.retry}>
                  汇总未能更新，重试
                </button>
              ) : summary ? (
                <>
                  <span>收录 {summary.categories} 类水果</span>
                  <details>
                    <summary>月份依据分布</summary>
                    <div className="summary-popover">
                      <span>已核验 {summary.verified}</span>
                      <span>有来源 {summary.sourced}</span>
                      <span>估算 {summary.estimated}</span>
                      <span>待补 {summary.pending}</span>
                      <p>数量表示当前结果的关联记录，不是品种数或产量。</p>
                    </div>
                  </details>
                </>
              ) : (
                <span>正在汇总…</span>
              )}
            </div>
            <div
              ref={resultScroll}
              className="results-scroll"
              tabIndex={0}
              aria-label="水果结果列表"
              inert={catalog.loading || undefined}
            >
              {catalog.errors.list && !catalog.loading ? (
                <ErrorState message={catalog.errors.list} retry={catalog.retry} />
              ) : !snapshot ? (
                <div className="list-skeleton" aria-label="正在加载水果记录">
                  {[0, 1, 2].map((i) => (
                    <div className="skeleton" key={i} />
                  ))}
                </div>
              ) : list?.items.length ? (
                <div className="fruit-list">
                  {list.items.map((record) => (
                    <FruitCard
                      key={record.id}
                      record={record}
                      onClick={() => chooseRecord(record.id)}
                    />
                  ))}
                </div>
              ) : (
                <div className="empty-state">
                  <Search size={26} />
                  <h3>当前条件没有匹配记录</h3>
                  <p>已保留你的查询条件，可以逐项放宽。</p>
                  {filters.month !== null && (
                    <button className="quiet" onClick={() => updateFilters({ month: null })}>
                      查看全年同条件结果
                    </button>
                  )}
                  {filters.q && (
                    <button className="quiet" onClick={() => remove('q')}>
                      取消关键词
                    </button>
                  )}
                  {active && (
                    <button className="text-link" onClick={clearOther}>
                      清除其他条件，保留月份
                    </button>
                  )}
                </div>
              )}
            </div>
            <footer className="results-pagination">
              <div className="pagination-controls">
                <button
                  className="icon-button"
                  aria-label="上一页"
                  disabled={page <= 1 || catalog.loading}
                  onClick={() => navigate({ page: page - 1, detail: null })}
                >
                  <ArrowLeft size={16} />
                </button>
                <span>
                  第 {page} / {Math.max(1, pageCount)} 页
                </span>
                <button
                  className="icon-button"
                  aria-label="下一页"
                  disabled={page >= pageCount || catalog.loading}
                  onClick={() => navigate({ page: page + 1, detail: null })}
                >
                  <ArrowRight size={16} />
                </button>
              </div>
              <label>
                <span className="visually-hidden">每页记录数</span>
                <select
                  aria-label="每页记录数"
                  value={pageSize}
                  onChange={(e) =>
                    navigate({ pageSize: Number(e.target.value), page: 1, detail: null }, true)
                  }
                >
                  <option value={12}>每页12条</option>
                  <option value={24}>每页24条</option>
                  <option value={30}>每页30条</option>
                </select>
              </label>
            </footer>
          </section>
          {detail !== null && (
            <Detail
              id={detail}
              inline
              onClose={closeDetail}
              previous={selected > 0}
              next={selected >= 0 && selected < (list?.items.length || 0) - 1}
              onPrevious={() => {
                if (list && selected > 0) chooseRecord(list.items[selected - 1].id);
              }}
              onNext={() => {
                if (list && selected >= 0 && selected < list.items.length - 1)
                  chooseRecord(list.items[selected + 1].id);
              }}
            />
          )}
        </aside>
      </main>
      <footer className="atlas-footer">
        <span>月份为资料收录区间，实际时令会因天气、品种和栽培方式变化。</span>
        <button className="text-link" onClick={() => setInfo('about')}>
          如何理解资料依据
          <ChevronRight size={14} />
        </button>
      </footer>
      {info && (
        <Modal title={info === 'about' ? '资料说明' : '使用说明'} onClose={() => setInfo(null)}>
          {info === 'about' ? (
            <div className="prose">
              <p>每条记录表示水果产品或品种与一个产地的关联。多条记录不等于同样数量的水果品种。</p>
              <h3>月份依据</h3>
              <p>
                已核验、有来源、估算与待补分别标注。有来源不自动等于已人工核验；上市区间不表示现在一定可买到，也不表示最佳赏味期。
              </p>
              <h3>地图与地域</h3>
              <p>
                当前地图按省汇总，气泡数字为筛选结果的记录数；位置来自底图省级中心，不代表果园。未可靠归属到省份的记录仍在列表中保留。
              </p>
              <h3>产品与补充资料</h3>
              <p>
                地方产品名不等于具体品种。品种及已有口味描述保留各自来源与适用范围，缺少依据的字段继续留空。
              </p>
              <h3>水果图标</h3>
              <p>
                常见类目采用 Twemoji 图形（Twitter, Inc. 及其他贡献者，CC BY
                4.0），其余为本项目绘制的类目示意。图标不代表具体品种或果实批次的照片。
                <a
                  href="https://github.com/jdecked/twemoji"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  图标来源与许可
                </a>
              </p>
            </div>
          ) : (
            <div className="prose">
              <p>打开后默认查看本月。选择月份、水果或产区，地图与结果会一起更新。</p>
              <p>点击省级气泡或省份可筛选产区。拖动、缩放和复位只改变地图视角。</p>
              <p>
                当前条件会显示在工具栏下方，可逐项移除。“清除其他条件”保留月份，“全年”只切换月份。
              </p>
              <p>
                点击水果后在右栏阅读详情；上下箭头查看当前页相邻记录，返回后继续原位置。按 Escape
                可回到结果。
              </p>
              <p>
                筛选、排序和页码保存在当前网址中，可刷新、后退或复制网址继续查询。搜索输入不会为每个字新增历史记录。
              </p>
            </div>
          )}
        </Modal>
      )}
    </div>
  );
}

export default function App() {
  const auth = useResource<{ private_mode: boolean; authenticated: boolean }>('/api/auth/status');
  useEffect(() => {
    const handler = () => auth.retry();
    window.addEventListener('fruitmap:unauthorized', handler);
    return () => window.removeEventListener('fruitmap:unauthorized', handler);
  }, [auth.retry]);
  if (auth.loading)
    return (
      <div className="startup">
        <FruitIcon category="桃" className="atlas-brand-fruit" />
        <p>正在打开水果地图…</p>
      </div>
    );
  if (auth.error)
    return (
      <div className="startup">
        <ErrorState message={auth.error} retry={auth.retry} />
      </div>
    );
  if (!auth.data?.authenticated) return <LoginScreen onLogin={auth.retry} />;
  return <Atlas privateMode={auth.data.private_mode} onLogout={auth.retry} />;
}
