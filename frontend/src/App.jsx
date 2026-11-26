import { useEffect, useMemo, useState } from 'react'
import dashboardUrl from '../../data/dashboard_data.json?url'
import './App.css'

const navItems = [
  { id: 'overview', label: 'Overview', icon: 'grid' },
  { id: 'markets', label: 'Markets', icon: 'globe' },
  { id: 'pairs', label: 'Product pairs', icon: 'layers' },
  { id: 'actions', label: 'Recommendations', icon: 'spark' },
]

const money = new Intl.NumberFormat('en-IE', {
  style: 'currency',
  currency: 'EUR',
  maximumFractionDigits: 0,
})

const compactMoney = new Intl.NumberFormat('en-IE', {
  style: 'currency',
  currency: 'EUR',
  notation: 'compact',
  maximumFractionDigits: 1,
})

function formatMoney(value, compact = false) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return '—'
  }
  return (compact ? compactMoney : money).format(value)
}

function formatPercent(value) {
  return value === null || value === undefined || !Number.isFinite(Number(value))
    ? '—'
    : `${Number(value).toFixed(1)}%`
}

function Icon({ name, size = 18 }) {
  const paths = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
    globe: <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18" /></>,
    layers: <><path d="m12 3 9 5-9 5-9-5 9-5Z" /><path d="m3 12 9 5 9-5M3 16l9 5 9-5" /></>,
    spark: <><path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3Z" /><path d="m19 15 .9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z" /></>,
    arrow: <><path d="M7 17 17 7M7 7h10v10" /></>,
    search: <><circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 4.5 4.5" /></>,
    chevron: <path d="m7 10 5 5 5-5" />,
    pulse: <><path d="M3 12h4l3-8 4 16 3-8h4" /></>,
    warning: <><path d="M12 3 2.8 19h18.4L12 3Z" /><path d="M12 9v4m0 3h.01" /></>,
    check: <><path d="m5 12 4 4L19 6" /></>,
    download: <><path d="M12 3v12m-5-5 5 5 5-5" /><path d="M5 18v3h14v-3" /></>,
  }
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {paths[name] || paths.grid}
    </svg>
  )
}

function Header({ page, market, setMarket, marketData }) {
  const titles = {
    overview: ['Executive overview', 'A clear view of spend against sales-adjusted allowance.'],
    markets: ['Market performance', 'Compare annual results across complete-year pairs.'],
    pairs: ['Product-country pairs', 'Explore spend deviations and statistical evidence.'],
    actions: ['Recommended actions', 'Evidence-based follow-ups for finance and marketing teams.'],
  }
  const [title, subtitle] = titles[page]
  return (
    <header className="topbar">
      <div>
        <div className="breadcrumb">BUSINESS INTELLIGENCE <span>/</span> {title.toUpperCase()}</div>
        <h1>{title}</h1>
        <p className="page-subtitle">{subtitle}</p>
      </div>
      <div className="topbar-controls">
        <label className="market-select-label" htmlFor="market-filter">Market</label>
        <div className="select-wrap">
          <select
            id="market-filter"
            value={market}
            onChange={(event) => setMarket(event.target.value)}
          >
            <option value="all">All markets</option>
            {marketData.map((item) => (
              <option key={item.market} value={item.market}>{item.market}</option>
            ))}
          </select>
          <Icon name="chevron" size={15} />
        </div>
        <div className="period-chip"><span className="period-dot" /> 12-month view</div>
      </div>
    </header>
  )
}

function Sidebar({ page, setPage, recommendationCount }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">P</div>
        <div className="brand-copy">
          <strong>PHILIPS</strong>
          <span>FINANCE INSIGHTS</span>
        </div>
      </div>

      <div className="nav-caption">WORKSPACE</div>
      <nav className="main-nav" aria-label="Main navigation">
        {navItems.map((item) => (
          <button
            className={`nav-item ${page === item.id ? 'active' : ''}`}
            key={item.id}
            onClick={() => setPage(item.id)}
            type="button"
          >
            <Icon name={item.icon} />
            <span>{item.label}</span>
            {item.id === 'actions' && (
              <span className="nav-count">{recommendationCount}</span>
            )}
          </button>
        ))}
      </nav>

      <div className="sidebar-spacer" />
      <div className="sidebar-note">
        <div className="note-icon"><Icon name="pulse" size={16} /></div>
        <strong>How to read this</strong>
        <p>Real overspend compares actual A&amp;P with the allowance justified by sales.</p>
        <button type="button" onClick={() => setPage('pairs')}>Explore the data <Icon name="arrow" size={14} /></button>
      </div>
      <div className="sidebar-footer">
        <span className="status-dot" /> Data pipeline complete
        <span className="footer-version">EUR · FY analysis</span>
      </div>
    </aside>
  )
}

function MetricCard({ label, value, note, icon, tone = 'default', secondary }) {
  return (
    <article className={`metric-card metric-${tone}`}>
      <div className="metric-top">
        <span className="metric-label">{label}</span>
        <span className="metric-icon"><Icon name={icon} size={17} /></span>
      </div>
      <div className="metric-value">{value}</div>
      <div className="metric-bottom">
        <span>{note}</span>
        {secondary && <strong>{secondary}</strong>}
      </div>
    </article>
  )
}

function marketTotals(market, marketData, executive) {
  if (market !== 'all') return marketData.find((item) => item.market === market)
  const overall = executive.overall_spending_performance
  return {
    annual_actual_ap_spend_eur: overall.annual_actual_ap_spend_eur,
    annual_budget_ap_spend_eur: marketData.reduce(
      (total, item) => total + (item.annual_budget_ap_spend_eur || 0), 0,
    ),
    annual_sales_adjusted_allowance_eur: overall.annual_sales_adjusted_allowance_eur,
    annual_real_overspend_eur: overall.annual_real_overspend_eur,
    positive_deviation_pair_count: overall.positive_deviation_pair_count,
    negative_deviation_pair_count: overall.negative_deviation_pair_count,
    statistically_flagged_pair_count: marketData.reduce(
      (total, item) => total + item.statistically_flagged_pair_count, 0,
    ),
    complete_pair_count: executive.coverage.complete_product_country_pairs,
  }
}

function Metrics({ totals }) {
  const deviation = totals.annual_real_overspend_eur
  const allowance = totals.annual_sales_adjusted_allowance_eur
  const deviationPct = allowance ? (deviation / allowance) * 100 : null
  const direction = deviation > 0 ? 'above' : deviation < 0 ? 'below' : 'on'
  return (
    <section className="metrics-grid" aria-label="Key performance indicators">
      <MetricCard
        label="Actual A&P spend"
        value={formatMoney(totals.annual_actual_ap_spend_eur, true)}
        note="Complete-year pairs"
        icon="layers"
        tone="blue"
      />
      <MetricCard
        label="Sales-adjusted allowance"
        value={formatMoney(totals.annual_sales_adjusted_allowance_eur, true)}
        note="Allowance justified by sales"
        icon="pulse"
      />
      <MetricCard
        label="Real overspend"
        value={formatMoney(deviation, true)}
        note={`${Math.abs(deviationPct || 0).toFixed(1)}% ${direction} allowance`}
        icon={deviation > 0 ? 'arrow' : 'check'}
        tone={deviation > 0 ? 'alert' : 'positive'}
      />
      <MetricCard
        label="Statistical outliers"
        value={totals.statistically_flagged_pair_count ?? '—'}
        note="Pairs flagged for review"
        icon="warning"
        tone="violet"
        secondary={`${totals.complete_pair_count} pairs`}
      />
    </section>
  )
}

function SectionTitle({ eyebrow, title, action, onAction }) {
  return (
    <div className="section-title">
      <div>
        {eyebrow && <div className="section-eyebrow">{eyebrow}</div>}
        <h2>{title}</h2>
      </div>
      {action && (
        <button className="text-action" type="button" onClick={onAction}>
          {action} <Icon name="arrow" size={14} />
        </button>
      )}
    </div>
  )
}

function MarketComparison({ markets }) {
  const max = Math.max(
    1,
    ...markets.flatMap((item) => [
      item.annual_actual_ap_spend_eur || 0,
      item.annual_sales_adjusted_allowance_eur || 0,
    ]),
  )
  return (
    <div className="comparison-list">
      {markets.map((item) => {
        const actualWidth = ((item.annual_actual_ap_spend_eur || 0) / max) * 100
        const allowanceWidth = ((item.annual_sales_adjusted_allowance_eur || 0) / max) * 100
        const deviation = item.annual_real_overspend_eur || 0
        return (
          <div className="comparison-row" key={item.market}>
            <div className="comparison-label">
              <span>{item.market}</span>
              <strong className={deviation > 0 ? 'text-danger' : 'text-good'}>
                {formatMoney(deviation, true)}
              </strong>
            </div>
            <div className="comparison-bars">
              <div className="comparison-bar-line">
                <span>Actual</span>
                <div className="bar-track">
                  <div className="bar-fill actual-bar" style={{ width: `${actualWidth}%` }} />
                </div>
              </div>
              <div className="comparison-bar-line">
                <span>Allowance</span>
                <div className="bar-track">
                  <div className="bar-fill allowance-bar" style={{ width: `${allowanceWidth}%` }} />
                </div>
              </div>
            </div>
          </div>
        )
      })}
      <div className="chart-legend">
        <span><i className="legend-swatch actual-swatch" /> Actual A&amp;P</span>
        <span><i className="legend-swatch allowance-swatch" /> Sales-adjusted allowance</span>
        <span className="legend-note">Right label shows real overspend</span>
      </div>
    </div>
  )
}

function DeviationChart({ markets }) {
  const scale = Math.max(1, ...markets.map((item) => Math.abs(item.annual_real_overspend_eur || 0)))
  return (
    <div className="deviation-chart">
      {markets.map((item) => {
        const value = item.annual_real_overspend_eur || 0
        const width = Math.max(1, (Math.abs(value) / scale) * 47)
        const positive = value >= 0
        return (
          <div className="deviation-row" key={item.market}>
            <span className="deviation-market">{item.market}</span>
            <div className="deviation-track">
              <span className="zero-line" />
              <span
                className={`deviation-bar ${positive ? 'bar-positive' : 'bar-negative'}`}
                style={positive
                  ? { left: '50%', width: `${width}%` }
                  : { left: `${50 - width}%`, width: `${width}%` }}
              />
            </div>
            <strong className={positive ? 'text-danger' : 'text-good'}>
              {formatMoney(value, true)}
            </strong>
          </div>
        )
      })}
      <div className="deviation-axis"><span>Below allowance</span><span>Above allowance</span></div>
    </div>
  )
}

function PriorityCard({ items, setPage }) {
  const high = items.filter((item) => item.priority === 'high').slice(0, 3)
  const visible = high.length ? high : items.slice(0, 3)
  return (
    <div className="priority-list">
      {visible.length ? visible.map((item, index) => (
        <article className="priority-item" key={`${item.product_unit_code}-${item.rule}-${index}`}>
          <div className="priority-rank">{String(index + 1).padStart(2, '0')}</div>
          <div className="priority-copy">
            <div className="priority-product">{item.product_unit_name} <span>·</span> {item.country_name}</div>
            <p>{item.recommended_action}</p>
          </div>
          <span className={`priority-tag ${item.priority}`}>{item.priority}</span>
        </article>
      )) : (
        <div className="empty-state">No recommendations match this market.</div>
      )}
      <button className="priority-footer" type="button" onClick={() => setPage('actions')}>
        View all recommendations <Icon name="arrow" size={14} />
      </button>
    </div>
  )
}

function Exceptions({ pairs, setPage }) {
  const selected = pairs
    .filter((pair) => pair.ranking_eligible && pair.high_statistical_outlier)
    .sort((a, b) => b.annual_real_overspend_eur - a.annual_real_overspend_eur)
    .slice(0, 4)
  return (
    <div className="exception-list">
      {selected.length ? selected.map((pair) => (
        <div className="exception-row" key={`${pair.assigned_market}-${pair.country_code}-${pair.product_unit_code}`}>
          <span className="exception-indicator" />
          <div className="exception-copy">
            <strong>{pair.product_unit_name}</strong>
            <span>{pair.country_name} · {pair.assigned_market}</span>
          </div>
          <div className="exception-value">
            <strong>{formatMoney(pair.annual_real_overspend_eur)}</strong>
            <span>{pair.statistical_evidence}</span>
          </div>
        </div>
      )) : <div className="empty-state">No positive high outliers to highlight.</div>}
      <button className="priority-footer" type="button" onClick={() => setPage('pairs')}>
        Explore all product pairs <Icon name="arrow" size={14} />
      </button>
    </div>
  )
}

function DeviationBreakdown({ pairs, netDeviation, market }) {
  const completePairs = pairs.filter((pair) => pair.ranking_eligible)
  const abovePairs = completePairs
    .filter((pair) => pair.annual_real_overspend_eur > 0)
    .sort((a, b) => b.annual_real_overspend_eur - a.annual_real_overspend_eur)
  const belowPairs = completePairs
    .filter((pair) => pair.annual_real_overspend_eur < 0)
    .sort((a, b) => a.annual_real_overspend_eur - b.annual_real_overspend_eur)
  const aboveTotal = abovePairs.reduce(
    (total, pair) => total + pair.annual_real_overspend_eur, 0,
  )
  const belowTotal = belowPairs.reduce(
    (total, pair) => total + Math.abs(pair.annual_real_overspend_eur), 0,
  )
  const maxDeviation = Math.max(
    1,
    ...completePairs.map((pair) => Math.abs(pair.annual_real_overspend_eur)),
  )
  const renderPairs = (items) => items.slice(0, 3).map((pair) => {
    const value = pair.annual_real_overspend_eur
    return (
      <div className="contribution-row" key={`${pair.assigned_market}-${pair.country_code}-${pair.product_unit_code}`}>
        <div className="contribution-label">
          <strong>{pair.product_unit_name}</strong>
          <span>{pair.country_name}</span>
          <b className={value > 0 ? 'text-danger' : 'text-good'}>{formatMoney(value)}</b>
        </div>
        <div className="contribution-track">
          <span
            className={`contribution-fill ${value > 0 ? 'contribution-up' : 'contribution-down'}`}
            style={{ width: `${Math.max(2, Math.abs(value) / maxDeviation * 100)}%` }}
          />
        </div>
      </div>
    )
  })

  return (
    <section className="panel breakdown-panel">
      <SectionTitle
        eyebrow="PAIR-LEVEL DECOMPOSITION"
        title={`Where ${market === 'all' ? 'the company' : market} deviation comes from`}
      />
      <div className="breakdown-summary">
        <div>
          <span>Above-allowance pairs</span>
          <strong className="text-danger">+{formatMoney(aboveTotal)}</strong>
          <small>{abovePairs.length} pairs adding to the total</small>
        </div>
        <div>
          <span>Below-allowance offsets</span>
          <strong className="text-good">−{formatMoney(belowTotal)}</strong>
          <small>{belowPairs.length} pairs reducing the total</small>
        </div>
        <div>
          <span>Net real overspend</span>
          <strong className={netDeviation > 0 ? 'text-danger' : 'text-good'}>
            {formatMoney(netDeviation)}
          </strong>
          <small>Sum of complete-year pair deviations</small>
        </div>
      </div>
      <div className="contribution-columns">
        <div>
          <h3><span className="rank-dot bad-dot" /> Largest above-allowance pairs</h3>
          {abovePairs.length ? renderPairs(abovePairs) : <p className="breakdown-empty">No positive deviations in this selection.</p>}
        </div>
        <div>
          <h3><span className="rank-dot good-dot" /> Largest below-allowance offsets</h3>
          {belowPairs.length ? renderPairs(belowPairs) : <p className="breakdown-empty">No negative deviations in this selection.</p>}
        </div>
      </div>
      <p className="breakdown-caveat">
        This is an arithmetic breakdown across product-country pairs, not a causal explanation of campaign performance.
      </p>
    </section>
  )
}

function Overview({ markets, pairs, recommendations, totals, market, executive, setPage }) {
  const overallDeviation = totals.annual_real_overspend_eur
  const totalAllowance = totals.annual_sales_adjusted_allowance_eur
  const completePairs = pairs.filter((pair) => pair.ranking_eligible)
  const abovePairs = completePairs.filter(
    (pair) => pair.annual_real_overspend_eur > 0,
  )
  const belowPairs = completePairs.filter(
    (pair) => pair.annual_real_overspend_eur < 0,
  )
  const aboveTotal = abovePairs.reduce(
    (total, pair) => total + pair.annual_real_overspend_eur, 0,
  )
  const belowTotal = belowPairs.reduce(
    (total, pair) => total + Math.abs(pair.annual_real_overspend_eur), 0,
  )
  const marketWithHighestDeviation = [...markets].sort(
    (a, b) => b.annual_real_overspend_eur - a.annual_real_overspend_eur,
  )[0]
  const scopeText = market === 'all'
    ? `${executive.coverage.complete_product_country_pairs} complete pairs · ${executive.coverage.markets} markets`
    : `${marketWithHighestDeviation.complete_pair_count} complete pairs · ${market}`
  return (
    <>
      <div className="insight-banner">
        <div className="insight-icon"><Icon name="spark" size={20} /></div>
        <div className="insight-copy">
          <span className="insight-kicker">EXECUTIVE TAKEAWAY</span>
          <p>
            {market === 'all' ? 'Across complete-year pairs, ' : `In ${market}, `}
            spend was <strong>{formatMoney(Math.abs(overallDeviation))}</strong>
            {' '}{overallDeviation <= 0 ? 'below' : 'above'} the sales-adjusted allowance
            {' '}({formatPercent(totalAllowance ? overallDeviation / totalAllowance * 100 : null)}).
            {' '}{market === 'all'
              ? <><strong>{marketWithHighestDeviation.market}</strong> has the highest market-level real overspend.</>
              : 'Market comparison is limited to complete-year pairs.'}
          </p>
          <div className="insight-breakdown">
            {abovePairs.length} above-allowance pairs added {formatMoney(aboveTotal)};
            {' '}{belowPairs.length} below-allowance pairs offset {formatMoney(belowTotal)}.
          </div>
        </div>
        <span className="insight-scope">{scopeText}</span>
      </div>

      <DeviationBreakdown
        pairs={pairs}
        netDeviation={overallDeviation}
        market={market}
      />

      <div className="dashboard-grid">
        <section className="panel market-panel">
          <SectionTitle
            eyebrow="SPEND vs. ALLOWANCE"
            title="Market spend comparison"
            action="All markets"
            onAction={() => setPage('markets')}
          />
          <MarketComparison markets={markets} />
        </section>
        <section className="panel deviation-panel">
          <SectionTitle eyebrow="SALES-ADJUSTED VARIANCE" title="Real overspend by market" />
          <DeviationChart markets={markets} />
          <div className="chart-footnote">Positive values are above allowance; negative values are below.</div>
        </section>
        <section className="panel exceptions-panel">
          <SectionTitle
            eyebrow="STATISTICAL SIGNALS"
            title="Pairs to investigate"
            action="View pairs"
            onAction={() => setPage('pairs')}
          />
          <Exceptions pairs={pairs} setPage={setPage} />
        </section>
        <section className="panel actions-panel">
          <SectionTitle
            eyebrow="NEXT BEST ACTIONS"
            title="Priority recommendations"
            action="See all"
            onAction={() => setPage('actions')}
          />
          <PriorityCard items={recommendations} setPage={setPage} />
        </section>
      </div>
      <div className="method-note">
        <Icon name="warning" size={15} />
        Statistical flags are investigation signals, not proof of cause. Lower real overspend is not evidence of higher advertising ROI.
      </div>
    </>
  )
}

function MarketPage({ markets, rankings }) {
  return (
    <div className="market-cards">
      {markets.map((market) => {
        const rows = rankings.filter((row) => row.assigned_market === market.market)
        const best = rows.filter((row) => row.ranking_type === 'Best').sort((a, b) => a.rank_within_type - b.rank_within_type)
        const worst = rows.filter((row) => row.ranking_type === 'Worst').sort((a, b) => a.rank_within_type - b.rank_within_type)
        const overspend = market.annual_real_overspend_eur || 0
        const relation = overspend > 0 ? 'above' : overspend < 0 ? 'below' : 'at'
        const observation = market.complete_pair_count
          ? `Across ${market.complete_pair_count} complete-year pairs, aggregate A&P spend was ${formatMoney(market.annual_actual_ap_spend_eur)} against a ${formatMoney(market.annual_sales_adjusted_allowance_eur)} sales-adjusted allowance, ${relation} it by ${formatMoney(Math.abs(overspend))}. This does not establish advertising ROI or a causal explanation.`
          : market.overall_business_observation
        return (
          <article className="panel market-detail-card" key={market.market}>
            <div className="market-detail-head">
              <div><span className="section-eyebrow">MARKET</span><h2>{market.market}</h2></div>
              <span className={`deviation-pill ${market.annual_real_overspend_eur > 0 ? 'pill-over' : 'pill-under'}`}>
                {formatMoney(market.annual_real_overspend_eur)} {market.annual_real_overspend_eur > 0 ? 'over' : 'under'}
              </span>
            </div>
            <p className="market-observation">{observation}</p>
            <div className="market-mini-metrics">
              <div><span>Actual A&amp;P</span><strong>{formatMoney(market.annual_actual_ap_spend_eur, true)}</strong></div>
              <div><span>Adjusted allowance</span><strong>{formatMoney(market.annual_sales_adjusted_allowance_eur, true)}</strong></div>
              <div><span>Outlier pairs</span><strong>{market.statistically_flagged_pair_count}</strong></div>
            </div>
            <div className="market-ranks">
              <div>
                <h3><span className="rank-dot good-dot" /> Lowest deviations</h3>
                {best.map((row) => <RankLine row={row} key={`${row.ranking_type}-${row.rank_within_type}`} />)}
              </div>
              <div>
                <h3><span className="rank-dot bad-dot" /> Highest deviations</h3>
                {worst.map((row) => <RankLine row={row} key={`${row.ranking_type}-${row.rank_within_type}`} />)}
              </div>
            </div>
            {market.complete_pair_count < 3 && (
              <div className="ranking-note">{market.ranking_coverage_note}</div>
            )}
          </article>
        )
      })}
    </div>
  )
}

function RankLine({ row }) {
  return (
    <div className="rank-line">
      <span className="rank-number">{row.rank_within_type}</span>
      <span className="rank-name">{row.product_unit_name}<small>{row.country_name}</small></span>
      <strong className={row.annual_real_overspend_eur > 0 ? 'text-danger' : 'text-good'}>
        {formatMoney(row.annual_real_overspend_eur)}
      </strong>
    </div>
  )
}

function SearchBox({ value, onChange, placeholder }) {
  return (
    <label className="search-box">
      <Icon name="search" size={17} />
      <input value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} />
    </label>
  )
}

function PairExplorer({ pairs, market }) {
  const [search, setSearch] = useState('')
  const [coverage, setCoverage] = useState('all')
  const [evidence, setEvidence] = useState('all')
  const filtered = useMemo(() => pairs.filter((pair) => {
    const text = `${pair.product_unit_name} ${pair.country_name} ${pair.assigned_market}`.toLowerCase()
    if (market !== 'all' && pair.assigned_market !== market) return false
    if (search && !text.includes(search.toLowerCase())) return false
    if (coverage === 'full' && !pair.ranking_eligible) return false
    if (coverage === 'partial' && pair.ranking_eligible) return false
    if (evidence === 'outlier' && !pair.statistical_outlier) return false
    if (evidence === 'normal' && pair.statistical_outlier) return false
    return true
  }), [pairs, market, search, coverage, evidence])

  return (
    <section className="panel data-panel">
      <div className="table-heading">
        <div>
          <SectionTitle eyebrow="PAIR-LEVEL DETAIL" title="Product-country analysis" />
          <p className="table-subtitle">Annual comparisons include only pairs with 12 valid months.</p>
        </div>
        <div className="table-controls">
          <SearchBox value={search} onChange={setSearch} placeholder="Search product or country" />
          <select className="filter-select" value={coverage} onChange={(event) => setCoverage(event.target.value)}>
            <option value="all">All coverage</option>
            <option value="full">Complete year</option>
            <option value="partial">Partial year</option>
          </select>
          <select className="filter-select" value={evidence} onChange={(event) => setEvidence(event.target.value)}>
            <option value="all">All evidence</option>
            <option value="outlier">Statistical outliers</option>
            <option value="normal">No outlier</option>
          </select>
        </div>
      </div>
      <div className="table-wrap">
        <table>
          <thead><tr>
            <th>Product / country</th><th>Market</th><th>Coverage</th>
            <th>Actual A&amp;P</th><th>Adjusted allowance</th><th>Real overspend</th><th>Deviation</th><th>Statistical evidence</th>
          </tr></thead>
          <tbody>
            {filtered.map((pair) => {
              const overspend = pair.ranking_eligible
                ? pair.annual_real_overspend_eur
                : pair.observed_period_real_overspend_eur
              const allowance = pair.ranking_eligible
                ? pair.annual_sales_adjusted_allowance_eur
                : pair.observed_period_sales_adjusted_allowance_eur
              const actual = pair.ranking_eligible
                ? pair.annual_actual_ap_spend_eur
                : pair.observed_period_actual_ap_spend_eur
              return (
                <tr key={`${pair.assigned_market}-${pair.country_code}-${pair.product_unit_code}`}>
                  <td><strong className="table-product">{pair.product_unit_name}</strong><span className="table-secondary">{pair.country_name}</span></td>
                  <td>{pair.assigned_market}</td>
                  <td><span className={`coverage-tag ${pair.ranking_eligible ? 'complete' : 'partial'}`}>{pair.valid_months}/12 months</span></td>
                  <td>{formatMoney(actual)}</td>
                  <td>{formatMoney(allowance)}</td>
                  <td className={overspend > 0 ? 'text-danger' : 'text-good'}>{formatMoney(overspend)}</td>
                  <td>{formatPercent(pair.ranking_eligible ? pair.annual_deviation_pct : pair.observed_period_deviation_pct)}</td>
                  <td><span className={`evidence-tag ${pair.statistical_outlier ? 'flagged' : ''}`}>{pair.statistical_classification}</span></td>
                </tr>
              )
            })}
            {!filtered.length && <tr><td className="empty-table" colSpan="8">No product-country pairs match these filters.</td></tr>}
          </tbody>
        </table>
      </div>
      <div className="table-footer">{filtered.length} pairs shown <span>Source: Module 2 statistical results</span></div>
    </section>
  )
}

function RecommendationPage({ items, market }) {
  const [search, setSearch] = useState('')
  const [priority, setPriority] = useState('all')
  const filtered = useMemo(() => items.filter((item) => {
    if (market !== 'all' && item.assigned_market !== market) return false
    if (priority !== 'all' && item.priority !== priority) return false
    const text = `${item.product_unit_name} ${item.country_name} ${item.recommended_action}`.toLowerCase()
    return !search || text.includes(search.toLowerCase())
  }), [items, market, priority, search])
  return (
    <section className="panel data-panel">
      <div className="table-heading">
        <div>
          <SectionTitle eyebrow="EVIDENCE-BASED FOLLOW-UP" title="Strategic recommendations" />
          <p className="table-subtitle">Recommendations are rule-based and tied to calculated financial or statistical evidence.</p>
        </div>
        <div className="table-controls">
          <SearchBox value={search} onChange={setSearch} placeholder="Search recommendations" />
          <select className="filter-select" value={priority} onChange={(event) => setPriority(event.target.value)}>
            <option value="all">All priorities</option><option value="high">High priority</option>
            <option value="medium">Monitor</option><option value="review">Review</option>
          </select>
        </div>
      </div>
      <div className="recommendation-list">
        {filtered.map((item, index) => (
          <article className="recommendation-row" key={`${item.assigned_market}-${item.product_unit_code}-${item.rule}-${index}`}>
            <div className={`recommendation-icon ${item.priority}`}><Icon name={item.priority === 'high' ? 'warning' : 'pulse'} size={17} /></div>
            <div className="recommendation-main">
              <div className="recommendation-title">
                <strong>{item.product_unit_name}</strong><span>·</span>{item.country_name}
                <span className="recommendation-market">{item.assigned_market}</span>
              </div>
              <p>{item.recommended_action}</p>
              <div className="recommendation-evidence"><span>Evidence</span> {item.evidence}</div>
            </div>
            <span className={`priority-tag ${item.priority}`}>{item.priority}</span>
          </article>
        ))}
        {!filtered.length && <div className="empty-state">No recommendations match these filters.</div>}
      </div>
      <div className="table-footer">{filtered.length} recommendations shown <span>Rule-based · No causal claims</span></div>
    </section>
  )
}

function App() {
  const [page, setPage] = useState('overview')
  const [market, setMarket] = useState('all')
  const [dashboard, setDashboard] = useState(null)
  const [loadError, setLoadError] = useState('')

  useEffect(() => {
    let active = true
    fetch(dashboardUrl)
      .then((response) => {
        if (!response.ok) throw new Error(`Dashboard data request failed (${response.status}).`)
        return response.json()
      })
      .then((data) => {
        if (!data.commentary?.market_summaries) {
          throw new Error('Dashboard data is missing Module 3 commentary results.')
        }
        if (active) setDashboard(data)
      })
      .catch((error) => {
        if (active) setLoadError(error.message)
      })
    return () => { active = false }
  }, [])

  if (loadError) {
    return (
      <div className="load-state">
        <div className="load-card">
          <div className="brand-mark">P</div>
          <h1>Dashboard data unavailable</h1>
          <p>{loadError}</p>
          <span>Run the Python analysis pipeline, then reload this page.</span>
        </div>
      </div>
    )
  }
  if (!dashboard) {
    return (
      <div className="load-state">
        <div className="load-card">
          <div className="loading-spinner" />
          <h1>Loading finance insights</h1>
          <p>Reading the latest dashboard results…</p>
        </div>
      </div>
    )
  }

  const commentary = dashboard.commentary
  const marketData = commentary.market_summaries
  const pairData = commentary.pair_commentaries
  const rankingData = commentary.ranking_commentaries
  const recommendationData = commentary.strategic_recommendations
  const executive = commentary.executive_summary
  const totals = marketTotals(market, marketData, executive)
  const visibleMarkets = market === 'all'
    ? marketData
    : marketData.filter((item) => item.market === market)
  const visiblePairs = market === 'all'
    ? pairData
    : pairData.filter((item) => item.assigned_market === market)
  const visibleRecommendations = market === 'all'
    ? recommendationData
    : recommendationData.filter((item) => item.assigned_market === market)

  return (
    <div className="app-shell">
      <Sidebar
        page={page}
        setPage={setPage}
        recommendationCount={recommendationData.length}
      />
      <main className="main-content">
        <Header
          page={page}
          market={market}
          setMarket={setMarket}
          marketData={marketData}
        />
        <div className="content-area">
          <Metrics totals={totals} />
          {page === 'overview' && (
            <Overview
              markets={visibleMarkets}
              pairs={visiblePairs}
              recommendations={visibleRecommendations}
              totals={totals}
              market={market}
              executive={executive}
              setPage={setPage}
            />
          )}
          {page === 'markets' && <MarketPage markets={visibleMarkets} rankings={rankingData} />}
          {page === 'pairs' && <PairExplorer pairs={pairData} market={market} />}
          {page === 'actions' && <RecommendationPage items={recommendationData} market={market} />}
          <footer className="app-footer">
            <span>Philips Business Deviation Analysis</span>
            <span>EUR reporting · 12-month eligible pairs · Statistical flags are investigation signals</span>
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
