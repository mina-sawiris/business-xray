import { useEffect, useState } from 'react'

function MonthlyOrders() {
  const [months, setMonths] = useState(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    const controller = new AbortController()

    async function loadMonths() {
      try {
        const response = await fetch('/api/orders/monthly', { signal: controller.signal })
        if (!response.ok) throw new Error('Could not load monthly orders')
        setMonths(await response.json())
      } catch {
        if (!controller.signal.aborted) setError(true)
      }
    }

    loadMonths()
    return () => controller.abort()
  }, [])

  let content = <p>Loading…</p>
  if (error) {
    content = <p>Could not load monthly orders.</p>
  } else if (months?.length === 0) {
    content = <p>No monthly orders available.</p>
  } else if (months) {
    const peak = Math.max(1, ...months.map(row => row.total_orders))
    content = (
      <div style={{ overflowX: 'auto' }} tabIndex={0} aria-label="Monthly order counts" role="region">
        <div style={{ display: 'flex', gap: 12, width: 'max-content', margin: '0 auto' }}>
          {months.map(({ month, total_orders }) => (
            <div key={month} style={{ width: 66, fontSize: 13 }}>
              <div style={{ height: 160, display: 'flex', alignItems: 'end', justifyContent: 'center' }}>
                <div aria-hidden="true" style={{
                  width: 32, height: `${100 * total_orders / peak}%`,
                  background: 'var(--accent)', borderRadius: '4px 4px 0 0',
                }} />
              </div>
              <div style={{ borderTop: '1px solid var(--border)' }}>{month}</div>
              <strong>{total_orders.toLocaleString('en-US')}</strong>
            </div>
          ))}
        </div>
      </div>
    )
  }

  return (
    <section style={{ margin: '32px 16px' }}>
      <h2>Monthly Orders</h2>
      {content}
    </section>
  )
}

export default function App() {
  const [overview, setOverview] = useState(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    async function loadOverview() {
      try {
        const response = await fetch('/api/overview')
        if (!response.ok) throw new Error('Could not load dashboard')

        const data = await response.json()
        setOverview(data)
      } catch {
        setError(true)
      }
    }

    loadOverview()
  }, [])

  if (error) return <p>Could not load dashboard.</p>
  if (!overview) return <p>Loading…</p>

  return (
    <main>
      <h1>Business X-Ray</h1>

      <section>
        <h2>Total Orders</h2>
        <p>{overview.total_orders.toLocaleString('en-US')}</p>
      </section>

      <section>
        <h2>Average Review Score</h2>
        <p>
          {overview.avg_review_score == null
            ? 'No score available'
            : `${overview.avg_review_score.toFixed(2)} / 5`}
        </p>
      </section>
      <MonthlyOrders />
    </main>
  )
}
