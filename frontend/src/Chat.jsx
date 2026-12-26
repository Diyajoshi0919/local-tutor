import { useState } from 'react'
import { SendHorizontal, History, Plus, Trash2 } from 'lucide-react'
import { askQuestion } from './api'

const styles = [
  { id: 'simple', label: 'Explain simply' },
  { id: 'hints', label: 'Hints only' },
  { id: 'exam', label: 'Exam style' },
]

export default function Chat({ messages, setMessages, chats, chatId, onOpen, onNew }) {
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [style, setStyle] = useState('simple')
  const [open, setOpen] = useState(false)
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
      const words = data.answer.split(' ')
      for (let i = 1; i <= words.length; i++) {
        const part = words.slice(0, i).join(' ')
        const sources = i === words.length ? data.sources : undefined
        setMessages((old) => old.map((m) => (m.id === id ? { ...m, text: part, sources } : m)))
        await new Promise((done) => setTimeout(done, 80))
      }
    } catch {
      add({ text: 'I could not reach the server. Please try again.' })
    }
    setBusy(false)
  }

  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col p-4 md:px-12">
      {/* Header */}
      <div className="flex items-center gap-1 border-b border-violet-100 pb-3 md:gap-2">
        <h1 className="mr-auto text-base font-semibold md:text-lg">Ask your notes</h1>
        <button onClick={() => setOpen(!open)} aria-label="Chat history" className="rounded-full p-2 text-gray-600 hover:bg-white">
          <History size={20} />
        </button>
        <button onClick={() => setMessages([{ text: 'Hi! Ask me anything from your notes.' }])} disabled={busy} aria-label="Clear chat" className="rounded-full p-2 text-gray-600 hover:bg-white disabled:opacity-50">
          <Trash2 size={20} />
        </button>
        <button onClick={() => { onNew(); setOpen(false) }} disabled={busy} aria-label="New chat" className="flex items-center gap-1 rounded-full bg-violet-600 p-2 text-sm text-white disabled:opacity-50 sm:px-4">
          <Plus size={18} /> <span className="hidden sm:inline">New chat</span>
        </button>
      </div>

      {/* Chat history list */}
      {open && (
        <div className="mt-2 max-h-48 overflow-y-auto rounded-2xl bg-white p-2 shadow-lg">
          {chats.map((c) => (
            <button key={c.id} onClick={() => { onOpen(c.id); setOpen(false) }} disabled={busy} className={`block w-full truncate rounded-xl px-3 py-2 text-left text-sm ${c.id === chatId ? 'bg-violet-100 text-violet-800' : 'hover:bg-violet-50'}`}>
              {c.messages.find((m) => m.mine)?.text || 'New chat'}
            </button>
          ))}
        </div>
      )}

      {/* Messages */}
      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto py-4">
        {messages.map((m, i) => (
          <div key={i} className={`w-fit max-w-[85%] rounded-2xl p-3 wrap-anywhere md:max-w-[80%] ${m.mine ? 'ml-auto bg-violet-200' : 'bg-white'}`}>
            {m.text}
            {m.sources?.map((s, n) => (
              <details key={n} className="mt-2 text-xs">
                <summary className="cursor-pointer text-violet-700">{s.file || 'Your notes'}, page {s.page}</summary>
                <p className="mt-1 rounded-xl bg-violet-50 p-3 text-gray-600">{s.text}</p>
              </details>
            ))}
          </div>
        ))}
        {busy && messages.at(-1).mine && <p className="text-sm text-gray-500">Thinking...</p>}
      </div>

      {/* Tutor styles */}
      <div className="mb-3 flex flex-wrap gap-1 md:gap-2">
        {styles.map((s) => (
          <button key={s.id} onClick={() => setStyle(s.id)} aria-pressed={style === s.id} className={`rounded-full border px-3 py-1 text-xs md:px-4 md:text-sm ${style === s.id ? 'border-violet-600 bg-violet-600 text-white' : 'border-violet-200 bg-white text-gray-600'}`}>
            {s.label}
          </button>
        ))}
      </div>

      {/* Typing box */}
      <form onSubmit={handleSend} className="flex gap-2">
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Type your question" className="min-w-0 flex-1 rounded-full bg-white px-4 py-3" />
        <button aria-label="Send" disabled={busy} className="rounded-full bg-violet-600 p-3 text-white disabled:opacity-50">
          <SendHorizontal size={20} />
        </button>
      </form>
    </div>
  )
}