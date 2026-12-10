import { useEffect, useState } from 'react'

import { read } from './api.js'
import AiChat from './components/AiChat.jsx'
import CommerceOverview from './pages/CommerceOverview.jsx'
import Complaints from './pages/Complaints.jsx'
import DeliveryAnalytics from './pages/DeliveryAnalytics.jsx'

// Commerce and delivery pages share the purchase-year filter.
function YearPage({ delivery }) {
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
      {delivery ? <DeliveryAnalytics key={year} year={year} /> : <CommerceOverview key={year} year={year} />}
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
    {complaints ? <Complaints read={read} /> : <YearPage delivery={delivery} />}
  </>
}
