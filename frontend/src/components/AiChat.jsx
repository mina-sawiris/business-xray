import { Fragment, useEffect, useRef, useState } from 'react'
import '../styles/chat.css'

const LABELS = { year: 'Purchased', score: 'Rating', delivery: 'Delivery', state: 'State', category: 'Category', problem: 'Topic' }
const FORMAT = { score: v => v + (v === '1' ? ' star' : ' stars'), delivery: v => v.replace('_', ' ') }
const MAX_HISTORY = 10

const scopeOf = (filters, selection) =>
  Object.fromEntries(Object.entries({ ...filters, ...selection }).filter(([, value]) => value))
const scopeChips = scope =>
  Object.entries(scope).map(([key, value]) => ({ key, label: LABELS[key] ?? key, value: (FORMAT[key] ?? String)(value) }))
const sameScope = (a, b) => JSON.stringify(a) === JSON.stringify(b)

function complaintSuggestions({ category, problem } = {}) {
  const subject = problem ?? category
  if (subject) return [
    `What are customers saying about ${subject}?`,
    `Which sellers have the most ${subject} complaints?`,
    `Is ${subject} getting better or worse over time?`,
  ]
  return [
    'What are the top named complaint categories?',
    'Which sellers have the most named complaints?',
    'How are late deliveries linked to complaints?',
  ]
}

// What the assistant is called and offers on each dashboard page. The backend picks its focus from `page`.
const PAGES = {
  complaints: {
    title: 'Complaints assistant', subtitle: 'Answers are computed from the review database',
    base: '1–2★ written reviews', heading: 'Ask about these complaints', placeholder: 'Ask about these complaints…',
    intro: 'I answer from the marketplace database: complaints, sellers, orders, products and deliveries. I use the filters above and quote real customers as evidence.',
    suggestions: complaintSuggestions,
  },
  delivery: {
    title: 'Delivery assistant', subtitle: 'Answers are computed from promised and actual delivery dates',
    base: 'Promised vs actual dates', heading: 'Ask about deliveries', placeholder: 'Ask about deliveries…',
    intro: 'I compare when each order was promised with when it arrived, so I find late deliveries even when no customer complained. I can break them down by month, state, route, seller or product category.',
    suggestions: () => [
      'Which sellers hand orders to the carrier late most often?',
      'Which shipping routes have the highest late rate?',
      'Where is the promised delivery date too tight?',
    ],
  },
}

// Small, safe Markdown subset for model answers: headings, lists, tables, quotes, **bold** and `code`.
function inline(text) {
  const out = []
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`)/g
  let last = 0
  for (const match of text.matchAll(pattern)) {
    if (match.index > last) out.push(text.slice(last, match.index))
    const token = match[0]
    out.push(token.startsWith('**')
      ? <strong key={match.index}>{token.slice(2, -2)}</strong>
      : <code key={match.index}>{token.slice(1, -1)}</code>)
    last = match.index + token.length
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

const TABLE_ROW = /^\s*\|.*\|\s*$/
const TABLE_RULE = /^\s*\|(\s*:?-+:?\s*\|)+\s*$/
const LIST_ITEM = /^\s*([-*•]|\d+[.)])\s+(.*)$/
const HEADING = /^#{1,6}\s+(.*)$/
const QUOTE = /^>\s?(.*)$/

function Markdown({ text }) {
  const lines = text.replace(/\r/g, '').split('\n')
  const blocks = []
  let i = 0
  const cells = row => row.trim().replace(/^\||\|$/g, '').split('|').map(cell => cell.trim())
  while (i < lines.length) {
    const line = lines[i]
    const start = i
    if (!line.trim()) { i++; continue }
    const heading = line.match(HEADING)
    if (heading) {
      blocks.push(<h3 key={start}>{inline(heading[1])}</h3>)
      i++
    } else if (TABLE_ROW.test(line)) {
      const rows = []
      while (i < lines.length && TABLE_ROW.test(lines[i])) { if (!TABLE_RULE.test(lines[i])) rows.push(cells(lines[i])); i++ }
      const [head = [], ...body] = rows
      blocks.push(<div className="chatTable" key={start}><table>
        <thead><tr>{head.map((cell, j) => <th key={j} scope="col">{inline(cell)}</th>)}</tr></thead>
        <tbody>{body.map((row, k) => <tr key={k}>{row.map((cell, j) => <td key={j}>{inline(cell)}</td>)}</tr>)}</tbody>
      </table></div>)
    } else if (LIST_ITEM.test(line)) {
      const ordered = /\d/.test(line.match(LIST_ITEM)[1])
      const items = []
      while (i < lines.length && LIST_ITEM.test(lines[i])) { items.push(lines[i].match(LIST_ITEM)[2]); i++ }
      const List = ordered ? 'ol' : 'ul'
      blocks.push(<List key={start}>{items.map((item, j) => <li key={j}>{inline(item)}</li>)}</List>)
    } else if (QUOTE.test(line)) {
      const quoted = []
      while (i < lines.length && QUOTE.test(lines[i])) { quoted.push(lines[i].match(QUOTE)[1]); i++ }
      blocks.push(<blockquote key={start}>{inline(quoted.join(' '))}</blockquote>)
    } else {
      const para = []
      while (i < lines.length && lines[i].trim() && ![HEADING, TABLE_ROW, LIST_ITEM, QUOTE].some(re => re.test(lines[i]))) {
        para.push(lines[i]); i++
      }
      blocks.push(<p key={start}>{para.map((part, j) => <Fragment key={j}>{j > 0 && <br />}{inline(part)}</Fragment>)}</p>)
    }
  }
  return blocks
}

const Icon = ({ children, size = 18 }) =>
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{children}</svg>
const Spark = props => <Icon {...props}><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" /><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z" /></Icon>
const Close = () => <Icon><path d="M6 6l12 12M18 6L6 18" /></Icon>
const NewChat = () => <Icon><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z" /></Icon>
const Send = () => <Icon><path d="M5 12h14M13 6l6 6-6 6" /></Icon>

function Message({ turn }) {
  if (turn.role === 'user') return <div className="chatMsg user"><div className="bubble" dir="auto">{turn.content}</div></div>
  return <div className="chatMsg assistant">
    <span className="chatAvatar" aria-hidden="true"><Spark size={15} /></span>
    <div className="bubble" dir="auto">
      <Markdown text={turn.content} />
      {turn.lookups > 0 && <small className="chatMeta">Based on {turn.lookups} database {turn.lookups === 1 ? 'lookup' : 'lookups'}</small>}
      {turn.queries?.length > 0 && <details className="chatSql">
        <summary>Show SQL{turn.queries.length > 1 ? ` (${turn.queries.length} queries)` : ''}</summary>
        {turn.queries.map((sql, i) => <pre key={i} dir="ltr"><code>{sql}</code></pre>)}
      </details>}
    </div>
  </div>
}

export default function AiChat({ page = 'complaints', filters, selection }) {
  const config = PAGES[page]
  const [open, setOpen] = useState(false)
  const [question, setQuestion] = useState('')
  const [turns, setTurns] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const request = useRef(null)
  const field = useRef(null)
  const log = useRef(null)
  const scope = scopeOf(filters, selection)

  useEffect(() => {
    const investigate = ({ detail }) => {
      setOpen(true)
      setQuestion(detail.question ?? '')
      requestAnimationFrame(() => field.current?.focus())
    }
    window.addEventListener('xray:investigate', investigate)
    return () => {
      window.removeEventListener('xray:investigate', investigate)
      request.current?.abort()
    }
  }, [])

  useEffect(() => {
    if (!open) return
    field.current?.focus()
    const close = event => { if (event.key === 'Escape') setOpen(false) }
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [open])

  useEffect(() => {
    const box = log.current
    if (!box) return
    // Show the start of a new answer (with its question above it) rather than jumping to its end.
    const questions = box.querySelectorAll('.chatMsg.user')
    const asked = questions[questions.length - 1]
    const answered = turns.at(-1)?.role === 'assistant'
    box.scrollTop = answered && asked ? asked.offsetTop - 12 : box.scrollHeight
  }, [turns, busy, open])

  useEffect(() => {
    const box = field.current
    if (!box) return
    box.style.height = 'auto'
    box.style.height = Math.min(box.scrollHeight, 160) + 'px'
  }, [question, open])

  async function ask(text) {
    const message = text.trim()
    if (!message || request.current) return
    const controller = new AbortController()
    request.current = controller
    const asked = { role: 'user', content: message, scope }
    const history = turns.slice(-MAX_HISTORY).map(({ role, content }) => ({ role, content: content.slice(0, 4000) }))
    setTurns(previous => [...previous, asked])
    setQuestion('')
    setBusy(true)
    setError('')
    try {
      const response = await fetch('/api/chat', {
        method: 'POST', signal: controller.signal,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ page, message, filters: scope, history }),
      })
      if (response.status === 503) {
        const failure = await response.json().catch(() => ({}))
        throw new Error(typeof failure.detail === 'string' ? failure.detail : 'The reporting service is unavailable.')
      }
      if (!response.ok) throw new Error(response.status === 429 ? 'Please wait a minute and try again.' : 'The assistant could not answer. Please retry.')
      const data = await response.json()
      if (!data.answer) throw new Error('The assistant returned an empty answer.')
      const calls = Array.isArray(data.tool_calls) ? data.tool_calls.filter(call => call.ok) : []
      const queries = calls.filter(call => call.name === 'query_database' && typeof call.arguments?.query === 'string')
        .map(call => call.arguments.query.trim())
      setTurns(previous => [...previous, { role: 'assistant', content: data.answer, lookups: calls.length, queries }])
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(err.message)
        setTurns(previous => previous.filter(turn => turn !== asked))
        setQuestion(message)
      }
    } finally {
      if (request.current === controller) request.current = null
      if (!controller.signal.aborted) setBusy(false)
    }
  }

  function reset() {
    request.current?.abort()
    request.current = null
    setTurns([])
    setQuestion('')
    setError('')
    setBusy(false)
    field.current?.focus()
  }

  const chips = scopeChips(scope)
  const exchanges = turns.filter(turn => turn.role === 'user').length

  if (!open) return <button type="button" className="chatLauncher" onClick={() => setOpen(true)}>
    <Spark /> Ask AI{exchanges > 0 && <span className="chatBadge" aria-label={exchanges + ' questions asked'}>{exchanges}</span>}
  </button>

  return <aside className="chatDrawer" aria-label={config.title}>
    <div className="chatHead">
      <span className="chatAvatar large" aria-hidden="true"><Spark /></span>
      <div className="chatTitle"><h2>{config.title}</h2><p>{config.subtitle}</p></div>
      <button type="button" className="chatIconButton" onClick={reset} disabled={!turns.length && !question && !error}
        aria-label="Start a new chat" title="New chat"><NewChat /></button>
      <button type="button" className="chatIconButton" onClick={() => setOpen(false)} aria-label="Close assistant" title="Close (Esc)"><Close /></button>
    </div>

    <div className="chatScope" aria-label="Filters applied to answers">
      <span className="chip base">{config.base}</span>
      {chips.map(chip => <span className="chip" key={chip.key}><small>{chip.label}</small>{chip.value}</span>)}
      {!chips.length && <span className="chatScopeHint">No filters · whole dataset</span>}
    </div>

    <div className="chatLog" ref={log} aria-live="polite">
      {turns.length === 0 && <div className="chatEmpty">
        <span className="chatAvatar large" aria-hidden="true"><Spark size={22} /></span>
        <h3>{config.heading}</h3>
        <p>{config.intro}</p>
        <div className="chatSuggestions">{config.suggestions(selection).map(text =>
          <button type="button" key={text} onClick={() => ask(text)} disabled={busy}>{text}</button>)}</div>
      </div>}
      {turns.map((turn, i) => {
        const previous = turn.role === 'user' && turns.slice(0, i).findLast(t => t.role === 'user')
        const divider = previous && !sameScope(previous.scope, turn.scope)
        return <Fragment key={i}>
          {divider && <p className="chatDivider"><span>Filters changed · {scopeChips(turn.scope).map(c => c.value).join(' · ') || 'whole dataset'}</span></p>}
          <Message turn={turn} />
        </Fragment>
      })}
      {busy && <div className="chatMsg assistant" role="status">
        <span className="chatAvatar" aria-hidden="true"><Spark size={15} /></span>
        <div className="bubble typing"><span className="dots" aria-hidden="true"><i /><i /><i /></span>Checking the data…</div>
      </div>}
    </div>

    {error && <p className="chatError" role="alert">{error}</p>}

    <form className="chatComposer" onSubmit={event => { event.preventDefault(); ask(question) }}>
      <textarea ref={field} value={question} maxLength={2000} rows={1} dir="auto" aria-label="Your question"
        placeholder={config.placeholder} onChange={event => setQuestion(event.target.value)}
        onKeyDown={event => {
          if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); ask(question) }
        }} />
      <button type="submit" disabled={busy || !question.trim()} aria-label="Send question"><Send /></button>
    </form>
    <p className="chatFoot">Enter to send · Shift+Enter for a new line · AI can make mistakes, so check key numbers on the dashboard.</p>
  </aside>
}
