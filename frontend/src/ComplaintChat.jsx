import { useEffect, useRef, useState } from 'react'

export default function ComplaintChat({ filters, selection }) {
  const [open, setOpen] = useState(false)
  const [question, setQuestion] = useState('')
  const [history, setHistory] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const request = useRef(null)
  const field = useRef(null)
  useEffect(() => {
    const investigate = ({ detail }) => {
      setOpen(true)
      setQuestion(detail.question)
      requestAnimationFrame(() => field.current?.focus())
    }
    window.addEventListener('xray:investigate', investigate)
    return () => {
      window.removeEventListener('xray:investigate', investigate)
      request.current?.abort()
    }
  }, [])
  if (!open) return null

  async function send(event) {
    event.preventDefault()
    const message = question.trim()
    if (!message || request.current) return
    const controller = new AbortController()
    request.current = controller
    setBusy(true)
    setError('')
    try {
      const scope = Object.fromEntries(Object.entries({ ...filters, ...selection }).filter(([, value]) => value))
      const response = await fetch('/api/chat', {
        method: 'POST', signal: controller.signal,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({message, filters: scope, history: history.slice(-10).map(turn => ({...turn, content: turn.content.slice(0, 4000)}))}),
      })
      if (response.status === 503) {
        const failure = await response.json().catch(() => ({}))
        throw new Error(typeof failure.detail === 'string' ? failure.detail : 'The reporting service is unavailable.')
      }
      if (!response.ok) throw new Error(response.status === 429 ? 'Please wait a minute and try again.' : 'The assistant could not answer. Please retry.')
      const data = await response.json()
      if (!data.answer) throw new Error('The assistant returned an empty answer.')
      setHistory([...history, {role: 'user', content: message}, {role: 'assistant', content: data.answer}])
      setQuestion('')
    } catch (err) {
      if (!controller.signal.aborted) setError(err.message)
    } finally {
      request.current = null
      if (!controller.signal.aborted) setBusy(false)
    }
  }
  return <section className="panel" aria-label="Complaints assistant">
    <h2>Ask about customer complaints</h2>
    <div aria-live="polite">{history.map((turn, i) => <p key={i} dir="auto" style={{whiteSpace:'pre-wrap', marginBlock:12}}>
      <strong>{turn.role === 'user' ? 'You' : 'Business X-Ray'}</strong><br/>{turn.content}</p>)}</div>
    <form onSubmit={send}><label>Your question<textarea ref={field} value={question} maxLength={2000}
      rows={3} dir="auto" onChange={e => setQuestion(e.target.value)} disabled={busy} /></label>
      <button type="submit" disabled={busy || !question.trim()}>{busy ? 'Checking the data…' : 'Send question'}</button>
    </form>{error && <p role="alert">{error}</p>}
  </section>
}
