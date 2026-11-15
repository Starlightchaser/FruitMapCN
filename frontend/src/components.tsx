import { useEffect, useRef, type ReactNode } from 'react';
import {
  Check,
  Clock3,
  ExternalLink,
  ShieldCheck,
  X,
  RefreshCw,
  ArrowUpRight,
  ArrowLeft,
  ArrowRight,
  MapPin,
} from 'lucide-react';
import { FruitIcon } from './FruitIcon';
import { safeSource } from './api';
import { useResource } from './hooks';
import { statusLabels, type FruitRecord, type FruitDetail, type MonthStatus } from './types';

export function StatusBadge({ status }: { status: MonthStatus }) {
  return (
    <span className={`badge ${status}`}>
      {status === 'verified' ? (
        <Check size={13} />
      ) : status === 'sourced' ? (
        <ShieldCheck size={13} />
      ) : status === 'pending' ? (
        <Clock3 size={13} />
      ) : (
        <span aria-hidden>≈</span>
      )}
      {statusLabels[status]}
    </span>
  );
}
export function ErrorState({ message, retry }: { message: string; retry: () => void }) {
  return (
    <div className="error-state" role="alert">
      <p>{message}</p>
      <button className="quiet" onClick={retry}>
        <RefreshCw size={14} />
        重试
      </button>
    </div>
  );
}
export function FruitCard({ record, onClick }: { record: FruitRecord; onClick: () => void }) {
  return (
    <div className="fruit-card-stack">
      <button
        className="fruit-card"
        data-record-id={record.id}
        aria-describedby={`origin-${record.id}`}
        onClick={onClick}
        aria-label={`查看${record.product_name}详情`}
      >
        <div className="fruit-row-copy">
          <div className="fruit-row-head">
            <div className="fruit-title-group">
              <h3>{record.product_name}</h3>
              <span className="category-label">{record.category}</span>
            </div>
            <ArrowUpRight size={17} aria-hidden />
          </div>
          <div className="fruit-meta">
            <p className="origin" id={`origin-${record.id}`}>
              <MapPin size={14} aria-hidden />
              <span>{record.full_origin}</span>
            </p>
            <span className="season">
              {record.month_range_label}
              {record.month_status === 'estimated' && (
                <span className="season-note" title="月份估算" aria-label="月份估算">
                  {' '}
                  ≈
                </span>
              )}
            </span>
          </div>
          <p className="fruit-description">{record.description || '\u00a0'}</p>
        </div>
      </button>
    </div>
  );
}

export function Modal({
  title,
  onClose,
  children,
  wide = false,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
  wide?: boolean;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const node = dialog.current;
    node?.showModal();
    return () => node?.close();
  }, []);
  return (
    <dialog
      ref={dialog}
      className={`modal ${wide ? 'wide' : ''}`}
      onCancel={onClose}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          const r = event.currentTarget.getBoundingClientRect();
          if (
            event.clientX < r.left ||
            event.clientX > r.right ||
            event.clientY < r.top ||
            event.clientY > r.bottom
          )
            onClose();
        }
      }}
    >
      <div className="modal-header">
        <h2>{title}</h2>
        <button className="icon-button" aria-label="关闭" onClick={onClose}>
          <X size={18} />
        </button>
      </div>
      <div className="modal-body">{children}</div>
    </dialog>
  );
}
function SourceLink({ label, name, url }: { label: string; name: string; url: string }) {
  const safe = safeSource(url);
  return (
    <div className="detail-field">
      <dt>{label}</dt>
      <dd>
        {safe ? (
          <a href={safe} target="_blank" rel="noopener noreferrer">
            {name || '查看来源'}
            <ExternalLink size={13} />
          </a>
        ) : (
          name || '暂无独立来源'
        )}
      </dd>
    </div>
  );
}
export function Detail({
  id,
  onClose,
  inline = false,
  previous,
  next,
  onPrevious,
  onNext,
}: {
  id: number;
  onClose: () => void;
  inline?: boolean;
  previous?: boolean;
  next?: boolean;
  onPrevious?: () => void;
  onNext?: () => void;
}) {
  const { data, loading, error, retry } = useResource<FruitDetail>(`/api/records/${id}`);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (inline) heading.current?.focus({ preventScroll: true });
  }, [id, inline]);
  const body = loading ? (
    <div className="skeleton detail-skeleton" aria-label="正在加载水果详情" />
  ) : error ? (
    <ErrorState message={error} retry={retry} />
  ) : (
    data && (
      <>
        <div className="detail-intro">
          <FruitIcon category={data.category} className="detail-fruit-symbol" />
          <span className="category-label">{data.category}</span>
          <div className="detail-season">{data.month_range_label}</div>
          {data.month_status === 'estimated' && <span className="season-note">月份估算</span>}
        </div>
        {data.description && <p className="detail-description">{data.description}</p>}
        <dl className="detail-list">
          <div className="detail-field">
            <dt>完整产地</dt>
            <dd>{data.full_origin}</dd>
          </div>
          <div className="detail-field">
            <dt>品种</dt>
            <dd>
              {data.variety_name || '暂无明确品种资料'}
              {data.variety_name && (
                <small className="field-note">
                  {data.variety_scope === '原始名称'
                    ? '由原始产品名称提取，未作为外部核验结论。'
                    : data.variety_scope}
                </small>
              )}
            </dd>
          </div>
        </dl>
        <details className="record-context source-context">
          <summary>来源与月份依据</summary>
          <dl className="detail-list">
            {data.description && (
              <SourceLink
                label="简介来源"
                name={data.description_source_name || ''}
                url={data.description_source_url || ''}
              />
            )}
            <div className="detail-field">
              <dt>月份说明</dt>
              <dd>{data.month_note || '暂无独立说明'}</dd>
            </div>
            <SourceLink
              label="产地来源"
              name={data.origin_source_name}
              url={data.origin_source_url}
            />
            <SourceLink
              label="月份来源"
              name={data.month_source_name}
              url={data.month_source_url}
            />
            {data.variety_name && (
              <SourceLink
                label="品种依据"
                name={data.variety_source_name || ''}
                url={data.variety_source_url || ''}
              />
            )}
            {data.taste_profile && (
              <>
                <div className="detail-field">
                  <dt>已有口味资料</dt>
                  <dd>
                    {data.taste_profile}
                    <small className="field-note">
                      {data.taste_scope}。资料描述，非具体批次实测。
                    </small>
                  </dd>
                </div>
                <SourceLink
                  label="口味依据"
                  name={data.taste_source_name || ''}
                  url={data.taste_source_url || ''}
                />
              </>
            )}
            {data.checked_at && (
              <div className="detail-field">
                <dt>资料核对日期</dt>
                <dd>{data.checked_at}</dd>
              </div>
            )}
          </dl>
        </details>
        <details className="record-context">
          <summary>资料范围与记录说明</summary>
          <dl className="detail-list">
            <div className="detail-field">
              <dt>地域范围</dt>
              <dd>
                {[data.province, data.city, data.county].filter(Boolean).join(' · ') || '待细分'}
              </dd>
            </div>
            {(data.merged_count || 1) > 1 && (
              <div className="detail-field">
                <dt>合并说明</dt>
                <dd>合并 {data.merged_count} 条同镇、同产品且月份依据一致的来源记录。</dd>
              </div>
            )}
            <div className="detail-field">
              <dt>地图位置</dt>
              <dd>
                {data.geo_status === 'resolved'
                  ? '已匹配经核验县域中心点'
                  : '省级汇总使用底图自带中心，不代表果园位置。'}
              </dd>
            </div>
            {data.source_status && (
              <div className="detail-field">
                <dt>原始记录状态</dt>
                <dd>{data.source_status}</dd>
              </div>
            )}
            {data.source_note && (
              <div className="detail-field">
                <dt>底稿历史备注</dt>
                <dd>
                  {data.source_note}
                  <small className="field-note">描述原始资料导入情况，不代表当前补充状态。</small>
                </dd>
              </div>
            )}
          </dl>
        </details>
        <p className="footnote">
          月份是收录区间，实际时令可能因天气、品种和栽培变化。地方产品名不等于具体品种；产地、月份及补充资料分别保留依据。
        </p>
      </>
    )
  );
  if (!inline)
    return (
      <Modal title={data?.product_name || '水果详情'} onClose={onClose}>
        {body}
      </Modal>
    );
  return (
    <section
      className="inline-detail"
      aria-label="水果详情"
      onKeyDown={(e) => {
        if (e.key === 'Escape') {
          e.preventDefault();
          onClose();
        }
      }}
    >
      <div className="detail-navigation">
        <button className="quiet" onClick={onClose}>
          <ArrowLeft size={16} />
          返回水果结果
        </button>
        <div>
          <button
            className="icon-button"
            aria-label="上一条水果"
            disabled={!previous}
            onClick={onPrevious}
          >
            <ArrowLeft size={16} />
          </button>
          <button className="icon-button" aria-label="下一条水果" disabled={!next} onClick={onNext}>
            <ArrowRight size={16} />
          </button>
        </div>
      </div>
      <h2 className="inline-detail-title" ref={heading} tabIndex={-1}>
        {loading ? '水果详情' : data?.product_name || '水果详情'}
      </h2>
      <div className="detail-scroll">{body}</div>
    </section>
  );
}
