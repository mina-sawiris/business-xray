import { useEffect, useState } from 'react'
import './complaints.css'

const number = new Intl.NumberFormat('en-US')
const percent = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 1 })
const pct = value => value == null ? '—' : percent.format(value)

function useResult(read, path) {
  const [state, setState] = useState(null)
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    read(path, controller.signal)
      .then(data => { if (!controller.signal.aborted) setState({ path, data }) })
      .catch(() => { if (!controller.signal.aborted) setState({ path, error: true }) })
    return () => controller.abort()
  }, [path, read])
  return path && state?.path === path ? state : null
}

// The chatbot (Mina) listens for this event. The payload is documented in docs/complaints_api_contract.md.
function investigate(filters, selection, question) {
  window.dispatchEvent(new CustomEvent('xray:investigate', {
    detail: { page: 'complaints', filters, selection, question,
      scope: 'Written reviews rated 1-2 stars; topic -1 (Unclassified) excluded from rankings; counts approximate.' },
  }))
}

function Ask({ filters, selection, question, children }) {
  return <button type="button" className="askButton" onClick={() => investigate(filters, selection, question)}>
    {children ?? 'Investigate with AI'}
  </button>
}

function FilterBar({ filters, setFilters, options }) {
  const set = key => event => setFilters({ ...filters, [key]: event.target.value })
  return <form className="filterBar" aria-label="Complaint filters" onSubmit={event => event.preventDefault()}>
    <label>Purchase year<select value={filters.year} onChange={set('year')}>
      <option value="">All years</option>{options.years.map(y => <option key={y}>{y}</option>)}</select></label>
    <label>Rating<select value={filters.score} onChange={set('score')}>
      <option value="">1 and 2 stars</option><option value="1">1 star</option><option value="2">2 stars</option></select></label>
    <label>Delivery<select value={filters.delivery} onChange={set('delivery')}>
      <option value="">Any outcome</option><option value="late">Late</option>
      <option value="on_time">On time</option><option value="unknown">Unknown</option></select></label>
    <label>Customer state<select value={filters.state} onChange={set('state')}>
      <option value="">All states</option>{options.states.map(s => <option key={s}>{s}</option>)}</select></label>
    <button type="button" onClick={() => setFilters({ year: '', score: '', delivery: '', state: '' })}>Reset</button>
  </form>
}

function Funnel({ data }) {
  const steps = [
    ['Reviews rated 1–2 stars', data.low_star_reviews],
    ['With usable written comment (analysed)', data.analyzed],
    ['Assigned to a topic', data.analyzed - data.unclassified],
    ['Named complaint', data.named],
  ]
  const peak = Math.max(1, data.low_star_reviews)
  return <section className="panel" aria-label="How many reviews are covered">
    <h2>What the analysis covers</h2>
    <p>Only reviews with written text can be grouped by topic.</p>
    {steps.map(([label, value]) => <div className="funnelRow" key={label}>
      <span>{label}</span><div className="track" aria-hidden="true"><i className="on_time" style={{ width: (100 * value / peak) + '%' }} /></div>
      <b>{number.format(value)}</b></div>)}
    <p className="finding">{number.format(data.no_comment + data.too_short)} low-star reviews have no usable text, {number.format(data.unclassified)} could not be assigned
      a topic (−1), and {number.format(data.mixed_or_unspecific)} sit in mixed or unspecific topics. Only {pct(data.named_share_of_analyzed)} of analysed reviews
      are in a named complaint, so rankings describe that part only.</p>
  </section>
}

function Trend({ months, label }) {
  const [active, setActive] = useState(null)
  const peak = Math.max(1, ...months.map(m => m.orders))
  const current = months.find(m => m.month === active) ?? months.at(-1)
  return <section className="panel">
    <h2>Complaints per month</h2>
    <p>{label} · by review creation month</p>
    {current ? <>
      <p aria-live="polite">{current.month} · {number.format(current.orders)} complaints</p>
      <div className="trend" role="group" aria-label="Select a month">
        {months.map(m => <button key={m.month} type="button" aria-pressed={m.month === current.month}
          aria-label={m.month + ', ' + m.orders + ' complaints'} onMouseEnter={() => setActive(m.month)}
          onFocus={() => setActive(m.month)} onClick={() => setActive(m.month)}><i style={{ height: (100 * m.orders / peak) + '%' }} /></button>)}
      </div>
      <div className="axis"><span>{months[0].month}</span><span>{months.at(-1).month}</span></div>
    </> : <p>No complaints in this selection.</p>}
  </section>
}

function Evidence({ group, query, read, filters }) {
  const [pages, setPages] = useState([''])
  const [strong, setStrong] = useState(false)
  const [original, setOriginal] = useState(false)
  const params = new URLSearchParams(query)
  params.set('category', group.category)
  if (group.problem) params.set('problem', group.problem)
  if (strong) params.set('strong_only', 'true')
  params.set('after', pages.at(-1))
  const result = useResult(read, '/api/complaints/reviews?' + params)
  return <section className="panel" aria-label="Customer evidence">
    <div className="sectionHead"><h2>{group.problem ?? group.category}</h2>
      <Ask filters={filters} selection={group} question={`Investigate the ${group.problem ?? group.category} complaints: what is going on and what is the evidence?`} /></div>
    <p>{group.category}{group.problem ? ' · ' + group.problem : ''} · English text is machine-translated from Portuguese</p>
    <div className="evidenceTools">
      <label><input type="checkbox" checked={strong} onChange={e => { setStrong(e.target.checked); setPages(['']) }} /> Strong topic matches only</label>
      <label><input type="checkbox" checked={original} onChange={e => setOriginal(e.target.checked)} /> Show original Portuguese</label>
    </div>
    {result?.error ? <p role="alert">Reviews could not be loaded. Refresh to retry.</p> :
      !result ? <p role="status">Loading reviews…</p> : <>
        {result.data.reviews.length === 0 && <p>No reviews in this selection.</p>}
        {result.data.reviews.map(row => <article className="reviewEntry" key={row.order_id}>
          <strong>{row.review_score} / 5{row.title && ' · ' + row.title}</strong>
          {row.comment && <blockquote>{row.comment}</blockquote>}
          {original && row.original && <blockquote lang="pt" className="original">{row.original}</blockquote>}
          <small>Topic: {row.problem_name} · match {row.topic_probability == null ? '—' : Math.round(row.topic_probability * 100) + '%'} · Reviewed {row.reviewed ?? '—'}</small>
<<<<<<< HEAD
          <small>Order {row.order_id} · Expected {row.promised ?? 'unknown'} · Delivered {row.delivered ?? 'unknown'}
=======
          <small>Order {row.order_id}</small>
          <small>Purchased {row.purchased ?? 'unknown'} · Expected delivery {row.promised ?? 'unknown'} · Delivered {row.delivered ?? 'unknown'}
>>>>>>> 146d4734d780d2d90325f8b941b4f46d088ddbd9
            {row.delivery_outcome && <span className={'badge ' + row.delivery_outcome}>{row.delivery_outcome.replace('_', ' ')}</span>}</small>
        </article>)}
        <div className="reviewPages">
          <button disabled={pages.length === 1} onClick={() => setPages(pages.slice(0, -1))}>Previous</button>
          <span>Page {pages.length}</span>
          <button disabled={!result.data.next} onClick={() => setPages([...pages, result.data.next])}>Next</button>
        </div>
      </>}
  </section>
}

export default function Complaints({ read }) {
  const [filters, setFilters] = useState({ year: '', score: '', delivery: '', state: '' })
  const [category, setCategory] = useState(null)
  const [problem, setProblem] = useState(null)
  const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString()
  const q = query ? '?' + query : ''
  const sep = query ? '&' : '?'
  const options = useResult(read, '/api/complaints/filters')?.data ?? { years: [], states: [] }
  const summary = useResult(read, '/api/complaints/summary' + q)
  const cats = useResult(read, '/api/complaints/categories' + q)
  const topics = useResult(read, category ? '/api/complaints/topics' + q + sep + 'category=' + encodeURIComponent(category) : null)
  const trend = useResult(read, '/api/complaints/trend' + q + (category ? sep + 'category=' + encodeURIComponent(category) : ''))
  const data = summary?.data
  const rows = cats?.data ?? []
  const peak = Math.max(1, ...rows.map(r => r.orders))
  const changeFilters = next => { setFilters(next); setProblem(null) }
  const selection = { category, problem }
  const failed = summary?.error || cats?.error
  return <main>
    <header><div><p className="brand">Business X-Ray</p><h1>Customer complaints</h1>
      <p>Written reviews rated 1 or 2 stars · grouped by topic with BERTopic</p></div>
      <Ask filters={filters} selection={selection} question="Give me an overview of the main customer complaints and what drives them." >Ask AI about this page</Ask></header>
    <FilterBar filters={filters} setFilters={changeFilters} options={options} />
    {failed ? <p role="alert">Complaint data could not be loaded. Refresh to retry.</p> :
      !data || !cats ? <p role="status">Loading complaint data…</p> : <>
        <div className="cards">
          <section><h2>1–2 star reviews</h2><b>{number.format(data.low_star_reviews)}</b>
            <p>{number.format(data.analyzed)} have analysable text</p></section>
          <section><h2>In named complaints</h2><b>{pct(data.named_share_of_analyzed)}</b>
            <p>{number.format(data.named)} of {number.format(data.analyzed)} analysed reviews</p></section>
          <section><h2>Unclassified (−1)</h2><b>{pct(data.unclassified_share_of_analyzed)}</b>
            <p>{number.format(data.unclassified)} reviews the model could not assign</p></section>
          <section><h2>Average rating</h2><b>{data.avg_score == null ? '—' : data.avg_score.toFixed(2)}</b>
            <p>{pct(data.one_star_share)} are 1 star</p></section>
          <section><h2>Delivered late</h2><b>{pct(data.named_late_share)}</b>
            <p>of named complaints with a known delivery outcome ({number.format(data.named_known_delivery)})</p></section>
        </div>
        <p className="methodNote">Counts are approximate: reviews were machine-translated and grouped by text similarity, and group names were written by hand
          from samples. Each order counts once, under its assigned topic. Reviews of 3–5 stars and reviews without text are not analysed.</p>
        <Funnel data={data} />
        <div className="complaintGrid">
          <section className="panel"><h2>Named complaints by orders</h2>
            {rows.length === 0 ? <p>No named complaints for this selection.</p> : <>
              <p>Choose a category to see its topics, monthly trend and reviews.</p>
              <ul className="issueList">{rows.map(row => <li key={row.category}>
                <button aria-pressed={category === row.category} onClick={() => { setCategory(category === row.category ? null : row.category); setProblem(null) }}>
                  <span>{row.category}<small>{row.topics} {row.topics === 1 ? 'topic' : 'topics'} · {pct(row.one_star_share)} 1-star · {row.known_delivery_orders ? pct(row.late_orders / row.known_delivery_orders) + ' late' : 'late n/a'}</small>
                    <div className="track" aria-hidden="true"><i className="late" style={{ width: (100 * row.orders / peak) + '%' }} /></div></span>
                  <strong>{number.format(row.orders)}</strong>
                </button>
                {category === row.category && <ul className="topicList" aria-label={row.category + ' topics'}>
                  {!topics ? <li>Loading topics…</li> : topics.error ? <li role="alert">Topics could not be loaded.</li> :
                    topics.data.map(t => <li key={t.problem_name}><button aria-pressed={problem === t.problem_name} onClick={() => setProblem(problem === t.problem_name ? null : t.problem_name)}>
                      <span>{t.problem_name}</span><strong>{number.format(t.orders)}</strong></button></li>)}
                </ul>}
              </li>)}</ul></>}
          </section>
          <div>
            {trend?.data && <Trend months={trend.data} label={category ?? 'All named complaints'} />}
            {category && <Evidence key={JSON.stringify([category, problem, query])} group={{ category, problem }} query={query} read={read} filters={filters} />}
          </div>
        </div>
      </>}
  </main>
}
