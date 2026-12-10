import { useEffect, useState } from 'react'

import AiChat from './AiChat.jsx'
import Complaints from './Complaints.jsx'
import './delivery.css'

const number = new Intl.NumberFormat('en-US')
const percent = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 2 })
const score = value => value == null ? '—' : value.toFixed(2) + ' / 5'
const rate1 = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 1 })
const share = (part, whole) => whole ? part / whole : null
const pct = value => value == null ? '—' : rate1.format(value)
const days = value => value == null ? '—' : value.toFixed(1) + ' days'
const SMALL_SAMPLE = 100

// Opens the delivery assistant (AiChat) with a question ready to send.
const askAi = question => window.dispatchEvent(new CustomEvent('xray:investigate', { detail: { page: 'delivery', question } }))
const Spark = () => <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
  strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" /></svg>
const AskAi = ({ question, children }) =>
  <button type="button" className="deliveryAsk" onClick={() => askAi(question)}><Spark />{children}</button>

async function read(path, signal) {
  const response = await fetch(path, { signal })
  if (!response.ok) throw new Error('Could not load dashboard')
  return response.json()
}

function MonthlyOrders({ months }) {
  const [activeMonth, setActiveMonth] = useState(null)
  const active = months.find(row => row.month === activeMonth) ?? months.at(-1)
  const peak = Math.max(1, ...months.map(row => row.total_orders))
  return (
    <section className="panel">
      <h2>Monthly orders</h2>
      {active ? <>
        <p aria-live="polite">{active.month} · {number.format(active.total_orders)} orders</p>
        <div className="trend" role="group" aria-label="Select a month to see its order count">
          {months.map(row => (
            <button key={row.month} type="button" aria-pressed={row.month === active.month}
              aria-label={row.month + ', ' + number.format(row.total_orders) + ' orders'}
              onMouseEnter={() => setActiveMonth(row.month)} onFocus={() => setActiveMonth(row.month)}
              onClick={() => setActiveMonth(row.month)}>
              <i style={{ height: (100 * row.total_orders / peak) + '%' }} />
            </button>
          ))}
        </div>
        <div className="axis"><span>{months[0].month}</span><span>{months.at(-1).month}</span></div>
      </> : <p>No orders in this period.</p>}
    </section>
  )
}

function DeliveryCards({ summary: s }) {
  const other = s.unknown - s.in_progress - s.canceled
  return <>
    <div className="cards deliveryCards">
      <section><h2>Late delivery rate</h2><b>{pct(share(s.late, s.known))}</b>
        <p>{number.format(s.late)} of {number.format(s.known)} delivered orders arrived after the promised date</p></section>
      <section><h2>Median delivery time</h2><b>{days(s.median_days)}</b>
        <p>From purchase to delivery at the customer</p></section>
      <section><h2>Average delay when late</h2><b>{days(s.avg_days_late)}</b>
        <p>Past the promised delivery date</p></section>
      <section><h2>Late seller handoff</h2><b>{pct(share(s.handoff_late, s.handoff_checked))}</b>
        <p>{number.format(s.handoff_late)} of {number.format(s.handoff_checked)} orders reached the carrier after the seller's deadline</p></section>
    </div>
    {s.unknown > 0 && <p className="salesNote">{number.format(s.unknown)} orders have no delivery outcome
      ({number.format(s.in_progress)} still in progress, {number.format(s.canceled)} canceled or unavailable{other > 0 ? `, ${number.format(other)} with missing or conflicting dates` : ''}) and are left out of every rate.</p>}
  </>
}

function LateTrend({ months, range }) {
  const [activeMonth, setActiveMonth] = useState(null)
  const rows = months.map(row => ({ ...row, rate: share(row.late, row.known) }))
  const active = rows.find(row => row.month === activeMonth) ?? rows.reduce((top, row) => (row.rate > (top?.rate ?? -1) ? row : top), null)
  const peak = Math.max(0.0001, ...rows.map(row => row.rate))
  return <section className="panel">
    <h2>Late delivery rate by month</h2>
    <p>By purchase month · complete months only ({range[0]} to {range[1]})</p>
    {active ? <>
      <div className="trendHead"><p aria-live="polite"><strong>{active.month}</strong> · {pct(active.rate)} late ({number.format(active.late)} of {number.format(active.known)} delivered)</p>
        <AskAi question={`What drove late deliveries for orders bought in ${active.month}? Compare it with other months and break it down by route and seller.`}>Ask AI about {active.month}</AskAi></div>
      <div className="trend lateTrend" role="group" aria-label="Select a month to see its late delivery rate">
        {rows.map(row => <button key={row.month} type="button" aria-pressed={row.month === active.month}
          aria-label={`${row.month}, ${pct(row.rate)} late`} onMouseEnter={() => setActiveMonth(row.month)}
          onFocus={() => setActiveMonth(row.month)} onClick={() => setActiveMonth(row.month)}>
          <i style={{ height: (100 * row.rate / peak) + '%' }} /></button>)}
      </div>
      <div className="axis"><span>{rows[0].month}</span><span>{rows.at(-1).month}</span></div>
    </> : <p>No complete months in this period.</p>}
  </section>
}

function Handoff({ summary: s }) {
  const groups = [
    ['Seller handed over late', s.late_after_late_handoff, s.known_after_late_handoff],
    ['Seller handed over on time', s.late_after_on_time_handoff, s.known_after_on_time_handoff],
  ].map(([label, late, known]) => ({ label, late, known, rate: share(late, known) }))
  const peak = Math.max(0.0001, ...groups.map(group => group.rate ?? 0))
  const [late, onTime] = groups
  const ratio = late.rate && onTime.rate ? late.rate / onTime.rate : null
  return <section className="panel">
    <h2>Seller or carrier: where the delay starts</h2>
    <p>Late delivery rate by whether the seller handed the order to the carrier before its shipping deadline. Checked for orders with one seller.</p>
    {groups.map(group => <div className="comparison" key={group.label}>
      <div><strong>{group.label}</strong><span>{number.format(group.known)} delivered orders</span></div>
      <div className="track" aria-hidden="true"><i className="late" style={{ width: (100 * (group.rate ?? 0) / peak) + '%' }} /></div>
      <b>{pct(group.rate)}</b>
    </div>)}
    {ratio != null && s.late > 0 && <p className="finding">Orders handed over late were <strong>{ratio.toFixed(1)}× as likely</strong> to arrive late.
      Of all late deliveries, {pct(share(s.late_after_late_handoff, s.late))} started with a late seller handoff and {pct(share(s.late_after_on_time_handoff, s.late))} were
      handed over on time, so their delay came after the carrier took them.</p>}
    <AskAi question="Which sellers hand orders to the carrier late most often, and how late do those orders reach customers?">Which sellers hand over late?</AskAi>
  </section>
}

function DelaySeverity({ rows }) {
  const known = rows.reduce((sum, row) => sum + row.orders, 0)
  const onTime = rows.find(row => row.bucket === 'On time / early')
  const worst = rows.find(row => row.bucket === '8+ days late')
  return <section className="panel">
    <h2>Customer rating by delay</h2>
    <p>Average review score out of 5, by how many days after the promised date the order arrived.</p>
    {rows.map(row => <div className="comparison" key={row.bucket}>
      <div><strong>{row.bucket}</strong><span>{number.format(row.orders)} orders · {pct(share(row.orders, known))}</span></div>
      <div className="track" aria-hidden="true"><i className={row.bucket === 'On time / early' ? 'on_time' : 'late'} style={{ width: ((row.avg_score ?? 0) * 20) + '%' }} /></div>
      <b>{score(row.avg_score)}</b>
    </div>)}
    {onTime?.avg_score != null && worst?.avg_score != null && <p className="finding">Orders 8 or more days late averaged <strong>{worst.avg_score.toFixed(2)} stars</strong>,
      against {onTime.avg_score.toFixed(2)} for orders on time or early.</p>}
  </section>
}

function StateTable({ rows }) {
  const [sort, setSort] = useState('late')
  const states = rows.map(row => ({ ...row, rate: share(row.late, row.known) }))
  const sorted = [...states].sort((a, b) => sort === 'days' ? (b.median_days ?? -1) - (a.median_days ?? -1)
    : sort === 'orders' ? b.known - a.known : (b.rate ?? -1) - (a.rate ?? -1))
  const peak = Math.max(0.0001, ...states.map(row => row.rate ?? 0))
  const small = states.some(row => row.known < SMALL_SAMPLE)
  return <section className="panel">
    <div className="sectionHead"><h2>Late deliveries by customer state</h2>
      <label>Sort by<select value={sort} onChange={event => setSort(event.target.value)}>
        <option value="late">Highest late rate</option><option value="days">Slowest delivery</option>
        <option value="orders">Most orders</option></select></label>
    </div>
    <p>Where the customer lives. Rates use delivered orders with a known outcome.</p>
    {rows.length ? <div className="stateScroll"><table className="stateTable">
      <thead><tr><th scope="col">State</th><th scope="col">Delivered</th><th scope="col">Late rate</th><th scope="col">Median time</th>
        <th scope="col"><span className="visuallyHidden">Ask AI</span></th></tr></thead>
      <tbody>{sorted.map(row => <tr key={row.state} className={row.known < SMALL_SAMPLE ? 'smallSample' : undefined}>
        <th scope="row">{row.state}{row.known < SMALL_SAMPLE && <sup aria-label="small sample">*</sup>}</th>
        <td>{number.format(row.known)}</td>
        <td><span className="rateCell"><span className="rankTrack" aria-hidden="true"><i style={{ width: (100 * (row.rate ?? 0) / peak) + '%' }} /></span>{pct(row.rate)}</span></td>
        <td>{days(row.median_days)}</td>
        <td><button type="button" className="rowAsk" title={`Ask AI about ${row.state}`} aria-label={`Ask AI about deliveries to ${row.state}`}
          onClick={() => askAi(`Why are ${pct(row.rate)} of deliveries to ${row.state} late? Which routes, sellers and categories drive it?`)}><Spark /></button></td>
      </tr>)}</tbody>
    </table></div> : <p>No delivered orders in this period.</p>}
    {small && <p className="tableNote">* Fewer than {SMALL_SAMPLE} delivered orders: the rate is unstable.</p>}
  </section>
}

function CategoryTable({ rows }) {
  const [sort, setSort] = useState('orders')
  const rate = row => row.eligible_orders ? row.late_orders / row.eligible_orders : null
  const sorted = [...rows].sort((a, b) => {
    if (sort === 'late') return (rate(b) ?? -1) - (rate(a) ?? -1)
    if (sort === 'score') return (a.avg_score ?? Infinity) - (b.avg_score ?? Infinity)
    return b.orders - a.orders
  })
  return (
    <section className="panel">
      <div className="sectionHead"><h2>Category performance</h2>
        <label>Sort by<select value={sort} onChange={event => setSort(event.target.value)}>
          <option value="orders">Most orders</option><option value="late">Highest late rate</option>
          <option value="score">Lowest rating</option>
        </select></label>
      </div>
      <p>Top 10 categories by order count. An order can appear in more than one category.</p>
      {rows.length ? <div className="scroll"><table>
        <thead><tr><th scope="col">Product category</th><th scope="col">Orders</th>
          <th scope="col">Late deliveries</th><th scope="col">Avg. rating</th></tr></thead>
        <tbody>{sorted.map(row => <tr key={row.category}>
          <th scope="row">{(row.category ?? 'Uncategorized').replaceAll('_', ' ')}</th>
          <td>{number.format(row.orders)}</td><td>{rate(row) == null ? '—' : percent.format(rate(row))}</td>
          <td>{score(row.avg_score)}</td></tr>)}</tbody>
      </table></div> : <p>No categories for this period.</p>}
    </section>
  )
}

function ReviewExamples({ rows }) {
  return (
    <section className="panel">
      <h2>Reviews from late deliveries</h2>
      <p>Reviews translated from Portuguese to English, from the most recent late orders in the selected period with a translation available.</p>
      <div className="quotes">{rows.map((row, index) => (
        <article key={index}><strong>{row.review_score} / 5</strong>
          <small>{row.month} · {row.delay_days} {row.delay_days === 1 ? 'day' : 'days'} late</small>
          <blockquote lang="en">{row.excerpt}{row.excerpt.length === 240 ? '…' : ''}</blockquote>
        </article>
      ))}</div>
      {!rows.length && <p>No translated reviews from late deliveries in this period.</p>}
    </section>
  )
}

function Dashboard({ year }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    const query = year ? '?year=' + year : ''
    Promise.all(['/api/delivery', '/api/categories/performance', '/api/reviews/examples']
      .map(path => read(path + query, controller.signal)))
      .then(([delivery, categories, examples]) => {
        if (!controller.signal.aborted) setData({ delivery, categories, examples })
      })
      .catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [year])

  if (error) return <p role="alert">Could not load this period. Refresh to retry.</p>
  if (!data) return <p role="status">Loading dashboard…</p>
  const { delivery, categories, examples } = data
  return (
    <>
      <DeliveryCards summary={delivery.summary} />
      <div className="charts"><LateTrend months={delivery.monthly} range={delivery.trend_months} />
        <Handoff summary={delivery.summary} /></div>
      <div className="charts"><DelaySeverity rows={delivery.severity} />
        <StateTable rows={delivery.states} /></div>
      <CategoryTable rows={categories} />
      <ReviewExamples rows={examples} />
    </>
  )
}


const money = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'BRL' })

function Commerce({ year }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    const query = year ? '?year=' + year : ''
    Promise.all(['/api/commerce', '/api/orders/monthly', '/api/categories/performance']
      .map(path => read(path + query, controller.signal)))
      .then(([summary, months, categories]) => {
        if (!controller.signal.aborted) setData({ summary, months, categories })
      })
      .catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [year])
  if (error) return <p role="alert">Commerce data could not be loaded. Refresh to retry.</p>
  if (!data) return <p role="status">Loading commerce data…</p>
  const { summary, months, categories } = data
  return <>
    <div className="cards commerceCards">
      <section><h2>Gross item sales</h2><b>{money.format(summary.sales)}</b><p>Merchandise value before freight</p></section>
      <section><h2>Orders placed</h2><b>{number.format(summary.orders)}</b><p>Across all order statuses</p></section>
      <section><h2>Average order value</h2><b>{summary.average_order_value == null ? '—' : money.format(summary.average_order_value)}</b><p>Merchandise value per sale</p></section>
    </div>
    <p className="salesNote">Sales include orders with items and exclude canceled and unavailable orders. All amounts are in Brazilian reais.</p>
    <div className="marketGrid">
      <MonthlyOrders months={months} />
      <section className="panel"><h2>Leading product categories</h2><p>Ranked by distinct orders. An order can include several categories.</p>
        <ol className="categoryRanks">{categories.slice(0,5).map(row => <li key={row.category ?? 'Uncategorized'}>
          <div><span>{(row.category ?? 'Uncategorized').replaceAll('_', ' ')}</span><strong>{number.format(row.orders)}</strong></div>
          <div className="rankTrack"><i style={{width: (100 * row.orders / categories[0].orders) + '%'}} /></div>
        </li>)}</ol>
        {!categories.length && <p>No categories in this period.</p>}
      </section>
    </div>
    <section className="panel footprint"><h2>Inside the database</h2>
      <p>Each order links a buyer to order items, products and sellers. Reviews link back to the same order, so you can trace a business trend to customer feedback.</p>
      <dl>{[['Distinct buyers', summary.customers], ['Products ordered', summary.products], ['Sellers on orders', summary.sellers], ['Rated orders', summary.rated_orders]].map(([label, value]) =>
        <div key={label}><dt>{label}</dt><dd>{number.format(value)}</dd></div>)}</dl>
    </section>
  </>
}

function Overview({ delivery }) {
  const [year, setYear] = useState('')
  const [years, setYears] = useState([])
  const [yearError, setYearError] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    read('/api/years', controller.signal).then(setYears)
      .catch(() => { if (!controller.signal.aborted) setYearError(true) })
    return () => controller.abort()
  }, [])
  return (
    <main>
      <header className="overviewHero"><div><p className="brand">Business X-Ray</p>
        <h1>{delivery ? 'Delivery analytics' : 'Commerce overview'}</h1>
        <p className="intro">{delivery ? 'Explore delivery timing and how customer ratings vary with the delivery outcome.' : 'Business X-Ray connects orders, products and customer reviews from Brazil’s Olist marketplace to show what sells, who buys and what customers experience.'}</p></div>
        <label>Purchase year
          <select value={year} onChange={event => setYear(event.target.value)}>
            <option value="">All years</option>
            {years.map(value => <option key={value} value={value}>{value}</option>)}
          </select>
        </label>
      </header>
      {yearError && <p role="alert">Year options could not be loaded. Refresh to retry.</p>}
      {delivery ? <Dashboard key={year} year={year} /> : <Commerce key={year} year={year} />}
      {delivery && <AiChat page="delivery" filters={{ year }} />}
    </main>
  )
}


export default function App() {
  const [page, setPage] = useState(window.location.hash)
  useEffect(() => {
    const navigate = () => setPage(window.location.hash)
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])
  const complaints = page === '#complaints'
  const delivery = page === '#delivery'
  return <>
    <nav className="pageNav" aria-label="Dashboard pages">
      <a href="#overview" aria-current={complaints || delivery ? undefined : 'page'}>Commerce overview</a>
      <a href="#complaints" aria-current={complaints ? 'page' : undefined}>Customer complaints</a>
      <a href="#delivery" aria-current={delivery ? 'page' : undefined}>Delivery analytics</a>
    </nav>
    {complaints ? <Complaints read={read} /> : <Overview delivery={delivery} />}
  </>
}
