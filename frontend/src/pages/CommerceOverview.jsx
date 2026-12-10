// Commerce overview page: sales, monthly orders and leading categories.
import { useEffect, useState } from 'react'

import { read } from '../api.js'

const number = new Intl.NumberFormat('en-US')
const money = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'BRL' })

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

export default function CommerceOverview({ year }) {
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
