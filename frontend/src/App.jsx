import { useEffect, useState } from 'react'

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
    </main>
  )
}