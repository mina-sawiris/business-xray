import { useEffect, useState } from 'react'

import Complaints from './Complaints.jsx'

const number = new Intl.NumberFormat('en-US')
const percent = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 2 })
const score = value => value == null ? '—' : value.toFixed(2) + ' / 5'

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

function DeliveryReviews({ reviews }) {
  const onTime = reviews.find(row => row.delivery === 'on_time')
  const late = reviews.find(row => row.delivery === 'late')
  const gap = onTime && late ? onTime.avg_score - late.avg_score : null
  return (
    <section className="panel">
      <h2>Customer ratings by delivery</h2>
      <p>Average score out of 5 for reviewed deliveries.</p>
      {['on_time', 'late'].map(group => {
        const row = reviews.find(item => item.delivery === group)
        return (
          <div className="comparison" key={group}>
            <div><strong>{group === 'late' ? 'Late' : 'On time or early'}</strong>
              <span>{number.format(row?.reviewed_orders ?? 0)} reviewed orders</span>
            </div>
            <div className="track" aria-hidden="true">
              <i className={group} style={{ width: ((row?.avg_score ?? 0) * 20) + '%' }} />
            </div>
            <b>{score(row?.avg_score)}</b>
          </div>
        )
      })}
      {gap != null && <p className="finding">Late deliveries averaged <strong>{Math.abs(gap).toFixed(2)} points {gap >= 0 ? 'lower' : 'higher'}</strong> than on-time deliveries.</p>}
    </section>
  )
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
    Promise.all(['/api/overview', '/api/orders/monthly', '/api/reviews/by-delivery', '/api/categories/performance', '/api/reviews/examples']
      .map(path => read(path + query, controller.signal)))
      .then(([overview, months, reviews, categories, examples]) => {
        if (!controller.signal.aborted) setData({ overview, months, reviews, categories, examples })
      })
      .catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [year])

  if (error) return <p role="alert">Could not load this period. Refresh to retry.</p>
  if (!data) return <p role="status">Loading dashboard…</p>
  const { overview, months, reviews, categories, examples } = data
  return (
    <>
      <div className="cards">
        <section><h2>Total Orders</h2><b>{number.format(overview.total_orders)}</b></section>
        <section><h2>Average Review Score</h2><b>{score(overview.avg_review_score)}</b></section>
        <section><h2>On-Time Delivery Rate</h2>
          <b>{overview.on_time_rate == null ? '—' : percent.format(overview.on_time_rate)}</b>
          <p>{number.format(overview.on_time_orders)} of {number.format(overview.eligible_orders)} eligible deliveries</p>
        </section>
      </div>
      <div className="charts"><MonthlyOrders months={months} />
        <DeliveryReviews reviews={reviews} /></div>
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
