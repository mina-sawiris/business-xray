import { useEffect, useState } from 'react'

const number = new Intl.NumberFormat('en-US')
const percent = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 2 })
const score = value => value == null ? '—' : value.toFixed(2) + ' / 5'

async function read(path, signal) {
  const response = await fetch(path, { signal })
  if (!response.ok) throw new Error('Could not load dashboard')
  return response.json()
}

function MonthlyOrders({ months }) {
  const peak = Math.max(1, ...months.map(row => row.total_orders))
  return (
    <section className="panel">
      <h2>Monthly orders</h2>
      {months.length ? (
        <div className="scroll" role="region" aria-label="Monthly order counts" tabIndex={0}>
          <div className="columns">
            {months.map(({ month, total_orders }) => (
              <div className="column" key={month}>
                <div className="plot"><i style={{ height: (total_orders / peak * 100) + '%' }} /></div>
                <span>{month}</span><strong>{number.format(total_orders)}</strong>
              </div>
            ))}
          </div>
        </div>
      ) : <p>No orders in this period.</p>}
    </section>
  )
}

function DeliveryReviews({ reviews }) {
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
    </section>
  )
}

function Dashboard({ year }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    const query = year ? '?year=' + year : ''
    Promise.all(['/api/overview', '/api/orders/monthly', '/api/reviews/by-delivery']
      .map(path => read(path + query, controller.signal)))
      .then(([overview, months, reviews]) => {
        if (!controller.signal.aborted) setData({ overview, months, reviews })
      })
      .catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [year])

  if (error) return <p role="alert">Could not load this period. Refresh to retry.</p>
  if (!data) return <p role="status">Loading dashboard…</p>
  const { overview, months, reviews } = data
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
      <MonthlyOrders months={months} />
      <DeliveryReviews reviews={reviews} />
    </>
  )
}

export default function App() {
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
      <header><h1>Business X-Ray</h1>
        <label>Purchase year
          <select value={year} onChange={event => setYear(event.target.value)}>
            <option value="">All years</option>
            {years.map(value => <option key={value} value={value}>{value}</option>)}
          </select>
        </label>
      </header>
      {yearError && <p role="alert">Year options could not be loaded. Refresh to retry.</p>}
      <Dashboard key={year} year={year} />
    </main>
  )
}
