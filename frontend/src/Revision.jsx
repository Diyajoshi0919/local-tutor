import { useState, useEffect } from 'react'
import { getCards, getHistory, reviewCard } from './api'

const tabs = [
  { id: 'cards', label: 'Flashcards' },
  { id: 'history', label: 'History' },
]

const ratings = [
  { id: 'again', label: 'Again' },
  { id: 'good', label: 'Good' },
  { id: 'easy', label: 'Easy' },
]

const today = () => new Date().toLocaleDateString('en-CA') // YYYY-MM-DD, like the backend

function dueLabel(due) {
  if (due <= today()) return 'Today'
  return new Date(due + 'T00:00').toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
}

export default function Revision() {
  const [tab, setTab] = useState('cards')
  return (
    <div className="flex-1 space-y-4 overflow-y-auto p-6 md:p-12">
      <h1 className="text-2xl font-semibold">Revision</h1>
      <div className="flex gap-2">
        {tabs.map(({ id, label }) => (
          <button key={id} onClick={() => setTab(id)} aria-pressed={tab === id} className={`rounded-full border px-5 py-2 ${tab === id ? 'border-violet-600 bg-violet-600 text-white' : 'border-violet-200 bg-white text-gray-600'}`}>
            {label}
          </button>
        ))}
      </div>
      {tab === 'cards' ? <Flashcards /> : <HistoryList />}
    </div>
  )
}

function Flashcards() {
  const [cards, setCards] = useState(null)
  const [flipped, setFlipped] = useState(false)
  const [status, setStatus] = useState('Loading...')
  const [busy, setBusy] = useState(false)
  const card = cards?.find((c) => c.due <= today()) // the backend sorts cards by due date

  useEffect(() => {
    getCards()
      .then((data) => { setCards(data); setStatus('') })
      .catch((error) => setStatus(error.message))
  }, [])

  async function rate(rating) {
    setBusy(true)
    setStatus('')
    try {
      await reviewCard(card.id, rating)
      setFlipped(false)
      setCards(await getCards())
    } catch (error) {
      setStatus(error.message)
    }
    setBusy(false)
  }

  return (
    <>
      {status && <p className="text-gray-600">{status}</p>}
      {cards?.length === 0 && <p className="rounded-3xl bg-white p-6 shadow-sm">No flashcards yet. They are made from your PDFs, a few minutes after you attach one.</p>}
      {cards?.length > 0 && !card && <p className="rounded-3xl bg-white p-6 shadow-sm">All done for today.</p>}

      {card && (
        <>
          <button onClick={() => setFlipped(!flipped)} className="min-h-44 w-full rounded-3xl bg-white p-6 text-lg shadow-sm">
            {flipped ? card.a : card.q}
            <span className="mt-4 block text-sm text-gray-500">Tap to flip</span>
          </button>
          <div className="flex flex-wrap gap-2">
            {ratings.map(({ id, label }) => (
              <button key={id} onClick={() => rate(id)} disabled={busy} className="rounded-full border border-violet-200 bg-white px-5 py-2 hover:border-violet-600 disabled:opacity-50">
                {label}
              </button>
            ))}
          </div>
        </>
      )}

      {cards?.length > 0 && <h2 className="pt-4 text-lg font-semibold">Schedule</h2>}
      {cards?.map((c) => (
        <div key={c.id} className="flex justify-between gap-4 rounded-2xl bg-white px-4 py-3">
          <span>{c.q}</span>
          <span className="shrink-0 text-violet-700">{dueLabel(c.due)}</span>
        </div>
      ))}
    </>
  )
}

// Everything asked in Chat or answered in Practice
function HistoryList() {
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    getHistory().then(setItems).catch((err) => setError(err.message))
  }, [])

  if (error) return <p className="text-red-600">{error}</p>
  if (!items) return <p className="text-gray-600">Loading...</p>
  if (!items.length) return <p className="rounded-3xl bg-white p-6 shadow-sm">Questions you ask in Chat and answer in Practice will be saved here.</p>

  return items.map((item) => (
    <details key={item.id} className="rounded-2xl bg-white px-4 py-3">
      <summary className="cursor-pointer wrap-anywhere">
        {item.question}
        <span className="mt-1 block text-xs text-violet-700">
          {item.kind === 'chat' ? 'Asked in Chat' : `Practice: ${item.topic}, ${item.score}/100`}
          {item.at && ` · ${new Date(item.at).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}`}
        </span>
      </summary>
      <div className="mt-3 space-y-2 border-t border-violet-100 pt-3 text-gray-700">
        <p className="whitespace-pre-wrap wrap-anywhere">{item.kind === 'practice' && 'Your answer: '}{item.answer}</p>
        {item.feedback && <p>Feedback: {item.feedback}</p>}
      </div>
    </details>
  ))
}
