import { useState } from 'react'
import { SendHorizontal } from 'lucide-react'
import { askQuestion } from './api'
const styles = [
  { id: 'simple', label: 'Explain simply' },
  { id: 'hints', label: 'Hints only' },
  { id: 'exam', label: 'Exam style' },
]
export default function Chat({ messages, setMessages }) {
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
const [style, setStyle] = useState('simple')
  const add = (message) => setMessages((old) => [...old, message])

  async function handleSend(e) {
    e.preventDefault()
    const question = text.trim()
    if (!question || busy) return
    add({ mine: true, text: question })
    setText('')
    setBusy(true)
    try {
      const data = await askQuestion(question, style)
    const id = Date.now()
add({ id, text: '' })
setBusy(false)

const words = data.answer.split(' ')
for (let i = 1; i <= words.length; i++) {
  const text = words.slice(0, i).join(' ')
  const sources = i === words.length ? data.sources : undefined
  setMessages((old) => old.map((m) => (m.id === id ? { ...m, text, sources } : m)))
  await new Promise((done) => setTimeout(done, 80))
}
    } catch {
      add({ text: 'I could not reach the server. Please try again.' })
    }
    setBusy(false)
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col p-4 md:px-12">
     <div className="flex items-center justify-between gap-3 border-b border-violet-100 pb-3">
  <h1 className="text-lg font-semibold">Ask your notes</h1>
  <button onClick={() => setMessages([{ text: 'Hi! Ask me anything from your notes.' }])} disabled={busy} className="rounded-full border border-violet-200 bg-white px-4 py-1 text-sm text-gray-600 hover:border-violet-600 hover:text-violet-700 disabled:opacity-50">
    Clear chat
  </button>
</div>
      <div className="flex-1 space-y-3 overflow-y-auto py-4">
        {messages.map((m, i) => (
          <div key={i} className={`w-fit max-w-[80%] rounded-2xl p-3 ${m.mine ? 'ml-auto bg-violet-200' : 'bg-white'}`}>
            {m.text}
           {m.sources?.map((s, n) => (
  <details key={n} className="mt-2 text-xs">
    <summary className="cursor-pointer text-violet-700">{s.file}, page {s.page}</summary>
    <p className="mt-1 rounded-xl bg-violet-50 p-3 text-gray-600">{s.text}</p>
  </details>
))}
          </div>
        ))}
        {busy && <p className="text-sm text-gray-500">Thinking...</p>}
      </div>
      <div className="mb-3 flex flex-wrap gap-2">
  {styles.map((s) => (
    <button key={s.id} onClick={() => setStyle(s.id)} aria-pressed={style === s.id} className={`rounded-full border px-4 py-1 text-sm ${style === s.id ? 'border-violet-600 bg-violet-600 text-white' : 'border-violet-200 bg-white text-gray-600'}`}>
      {s.label}
    </button>
  ))}
</div>
      <form onSubmit={handleSend} className="flex gap-2">
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Type your question" className="min-w-0 flex-1 rounded-full bg-white px-4 py-3" />
        <button aria-label="Send" disabled={busy} className="rounded-full bg-violet-600 p-3 text-white disabled:opacity-50">
          <SendHorizontal size={20} />
        </button>
      </form>
    </div>
  )
}