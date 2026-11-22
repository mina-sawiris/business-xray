import { useEffect, useState } from 'react'

export default function App() {
  const [totalOrders, setTotalOrders] = useState(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    async function loadOrders() {
      try {
        const response = await fetch('/api/overview')
        if (!response.ok) throw new Error('Request failed')

        const data = await response.json()
        setTotalOrders(data.total_orders)
      } catch {
        setError(true)
      }
    }

    loadOrders()
  }, [])

  return (
    <main>
      <h1>Business X-Ray</h1>
      <section>
        <h2>Total Orders</h2>
        <p>
          {error
            ? 'Could not load orders.'
            : totalOrders?.toLocaleString('en-US') ?? 'Loading…'}
        </p>
      </section>
    </main>
  )
}