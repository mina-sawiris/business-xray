import { useEffect, useState } from 'react'

const number = new Intl.NumberFormat('en-US')
const percent = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 1 })

function useResult(read, path) {
  const [state, setState] = useState(null)
  useEffect(() => {
    const controller = new AbortController()
    read(path, controller.signal)
      .then(data => { if (!controller.signal.aborted) setState({ path, data }) })
      .catch(() => { if (!controller.signal.aborted) setState({ path, error: true }) })
    return () => controller.abort()
  }, [path, read])
  return state?.path === path ? state : null
}

function Reviews({ group, read }) {
  const [pages, setPages] = useState([''])
  const params = new URLSearchParams({ category: group.category, problem: group.problem_name, after: pages.at(-1) })
  const result = useResult(read, '/api/complaints/reviews?' + params)
  return <section className="panel" aria-label="Customer evidence">
    <h2>{group.problem_name}</h2>
    <p>{group.category} · {number.format(group.orders)} orders · English translations</p>
    {result?.error ? <p role="alert">Reviews could not be loaded. Refresh to retry.</p> :
      !result ? <p role="status">Loading reviews…</p> : <>
        {result.data.reviews.length === 0 && <p>No reviews in this group.</p>}
        {result.data.reviews.map(row => <article className="reviewEntry" key={row.order_id}>
          <strong>{row.review_score} / 5{row.title && ' · ' + row.title}</strong>
          {row.comment && <blockquote>{row.comment}</blockquote>}
          <small>Order {row.order_id}</small>
          <small>Expected {row.promised ?? 'unknown'} · Delivered {row.delivered ?? 'unknown'}</small>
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
  const result = useResult(read, '/api/complaints')
  const [selected, setSelected] = useState(null)
  const data = result?.data
  const group = selected ?? data?.groups[0]
  return <main>
    <header><div><p className="brand">Business X-Ray</p><h1>Customer complaints</h1>
      <p>Mina’s analysis of written reviews rated 1 or 2 stars · All purchase years</p></div></header>
    {result?.error ? <p role="alert">Complaint data could not be loaded. Refresh to retry.</p> :
      !data ? <p role="status">Loading complaint data…</p> : <>
        <div className="cards">
          <section><h2>Reviews analyzed</h2><b>{number.format(data.analyzed)}</b></section>
          <section><h2>Unclassified and excluded</h2><b>{data.analyzed ? percent.format(data.unclassified / data.analyzed) : '—'}</b>
            <p>{number.format(data.unclassified)} of {number.format(data.analyzed)} analyzed reviews had topic −1: the model could not assign a topic. These reviews are excluded from the complaint ranking.</p></section>
          <section><h2>Assigned to named complaints</h2><b>{number.format(data.analyzed - data.unclassified - data.unresolved)}</b>
            <p>{number.format(data.unresolved)} other reviews belong to mixed topics or give no specific issue.</p></section>
        </div>
        <p className="methodNote">Complaint counts are approximate. BERTopic grouped reviews by text similarity, and sample reviews were used to name each group. Each order counts once under its assigned complaint; a review may mention other issues.</p>
        <div className="complaintGrid">
          <section className="panel"><h2>Complaints by order count</h2>
            {data.groups.length === 0 && <p>No named complaints available.</p>}
            <ul className="issueList">{data.groups.map(item => <li key={JSON.stringify([item.category, item.problem_name])}>
              <button aria-pressed={group === item} onClick={() => setSelected(item)}>
                <span>{item.problem_name}<small>{item.category}</small></span><strong>{number.format(item.orders)}</strong>
              </button></li>)}</ul>
          </section>
          {group && <Reviews key={JSON.stringify([group.category, group.problem_name])} group={group} read={read} />}
        </div>
      </>}
  </main>
}
