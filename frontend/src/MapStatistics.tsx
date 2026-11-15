import { useState } from 'react';
import { FruitIcon } from './FruitIcon';
import type { Summary } from './types';

const colors = ['#e15d61', '#e99832', '#d9aa24', '#b88643', '#84a76d', '#95639f', '#3f7c6d', '#ba725c'];
const categoryColors: Record<string, string> = { 苹果: '#e15d61', 柑橘: '#e99832', 梨: '#d9aa24', 柿: '#c58b40', 猕猴桃: '#84a76d', 葡萄: '#95639f', 枣: '#a96157', 草莓: '#d95f71', 石榴: '#ae5963' };
export default function MapStatistics({ summary, month, onCategory }: { summary: Summary | null | undefined; month: string; onCategory: (value: string) => void }) {
  const [all, setAll] = useState(false);
  if (!summary) return <aside className="map-statistics" aria-label="当前筛选统计"><p>正在汇总…</p></aside>;
  const distribution = all ? summary.distribution : summary.distribution.slice(0, 6);
  const maximum = Math.max(1, ...summary.distribution.map(item => item.count));
  return <aside className="map-statistics" aria-label="当前筛选统计">
    <section className="statistics-totals">
      <h2>当前筛选结果 <small>{month}</small></h2>
      <dl className="statistics-grid">
        {[[summary.total, '条水果记录'], [summary.categories, '类水果'], [summary.counties, '个县域'], [summary.estimated, '条月份估算']].map(([value, label]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
      </dl>
    </section>
    <section className="statistics-distribution">
      <header><h2>水果类目分布</h2>{summary.distribution.length > 6 && <button className="text-link" onClick={() => setAll(!all)}>{all ? '收起' : '查看全部'}</button>}</header>
      <ul>{distribution.map((item, index) => <li key={item.category}><button onClick={() => onCategory(item.category)} aria-label={`筛选${item.category}，${item.count}条记录`}><FruitIcon category={item.category} /><span>{item.category}</span><span className="distribution-track"><i style={{ width: `${item.count / maximum * 100}%`, background: categoryColors[item.category] || colors[index % colors.length] }} /></span><strong>{item.count}</strong></button></li>)}</ul>
    </section>
  </aside>;
}
