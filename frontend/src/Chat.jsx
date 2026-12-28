import { useState, useEffect } from 'react'
import { SendHorizontal, History, Plus, Trash2, LoaderCircle } from 'lucide-react'
import { askQuestion, chatOpen, clearChat, createChat } from './api'

const styles = [
  { id: 'simple', label: 'Explain simply' },
  { id: 'hints', label: 'Hints only' },
  { id: 'exam', label: 'Exam style' },
]

const WELCOME = 'Hi! Ask me anything from your notes.'

export default function Chat({ chats, chatId, loadError, setMessages, onOpen }) {
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [style, setStyle] = useState('simple')
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const [reading, setReading] = useState('')

  useEffect(() => {
    chatOpen()
    const timer = setInterval(() => { if (!document.hidden) chatOpen() }, 30000)
    return () => clearInterval(timer)
  }, [])

  const messages = chats.find((c) => c.id === chatId)?.messages ?? []

  async function handleSend(e) {
    e.preventDefault()
    const question = text.trim()
    if (!question || busy) return
    setBusy(true)
    setError('')
    setReading('')
    let id = chatId
    try {
      if (id === null) {
        id = (await createChat()).id
        onOpen(id)
      }
    } catch (err) {
      setError(err.message)
      setBusy(false)
      return
    }
    const add = (message) => setMessages(id, (old) => [...old, message])
    add({ mine: true, text: question })
    setText('')
    try {
      const key = Date.now()
      let answer = ''
      const show = (sources) => setMessages(id, (old) => [
        ...old.filter((m) => m.key !== key),
        { key, text: answer.trimStart(), sources },
      ])
      const sources = await askQuestion(question, style, id, (text) => {
        answer += text
        show()
      }, setReading)
      show(sources)
    } catch (err) {
      add({ text: err.message })
    }
    setBusy(false)
  }

  async function handleClear() {
    if (chatId === null) return
    if (!window.confirm('Delete this chat? Its questions are also removed from your history.')) return
    setError('')
    try {
      await clearChat(chatId)
      setMessages(chatId, () => [])
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col p-4 md:px-12">
      {/* Header */}
      <div className="flex items-center gap-1 border-b border-violet-100 pb-3 md:gap-2">
        <h1 className="mr-auto text-base font-semibold md:text-lg">Ask your notes</h1>
        <button onClick={() => setOpen(!open)} aria-label="Chat history" className="rounded-full p-2 text-gray-600 hover:bg-white">
          <History size={20} />
        </button>
        <button onClick={handleClear} disabled={busy} aria-label="Clear chat" className="rounded-full p-2 text-gray-600 hover:bg-white disabled:opacity-50">
          <Trash2 size={20} />
        </button>
        <button onClick={() => { onOpen(null); setOpen(false) }} disabled={busy} aria-label="New chat" className="flex items-center gap-1 rounded-full bg-violet-600 p-2 text-sm text-white disabled:opacity-50 sm:px-4">
          <Plus size={18} /> <span className="hidden sm:inline">New chat</span>
        </button>
      </div>

      {/* Chat history list */}
      {open && (
        <div className="mt-2 max-h-48 overflow-y-auto rounded-2xl bg-white p-2 shadow-lg">
          {chats.length === 0 && <p className="px-3 py-2 text-sm text-gray-500">No saved chats yet.</p>}
          {chats.map((c) => (
            <button key={c.id} onClick={() => { onOpen(c.id); setOpen(false) }} disabled={busy} className={`block w-full truncate rounded-xl px-3 py-2 text-left text-sm ${c.id === chatId ? 'bg-violet-100 text-violet-800' : 'hover:bg-violet-50'}`}>
              {c.messages.find((m) => m.mine)?.text || 'New chat'}
            </button>
          ))}
        </div>
      )}

      {/* Messages */}
      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto py-4">
        {messages.length === 0 && <div className="w-fit max-w-[85%] rounded-2xl bg-white p-3">{WELCOME}</div>}
        {messages.map((m, i) => (
          <div key={i} className={`w-fit max-w-[85%] rounded-2xl p-3 whitespace-pre-wrap wrap-anywhere md:max-w-[80%] ${m.mine ? 'ml-auto bg-violet-200' : 'bg-white'}`}>
            {m.text}
            {m.sources?.map((s, n) => (
              <details key={n} className="mt-2 text-xs">
                <summary className="cursor-pointer text-violet-700">{s.file || 'Your notes'}, page {s.page}</summary>
                <p className="mt-1 rounded-xl bg-violet-50 p-3 text-gray-600">{s.text}</p>
              </details>
            ))}
          </div>
        ))}
        {busy && messages.at(-1)?.mine && (
  <div role="status" className="flex w-fit max-w-[85%] items-center gap-3 rounded-2xl border border-violet-200 bg-white p-3 text-sm text-violet-700">
    <LoaderCircle size={18} className="shrink-0 animate-spin" />
    <span className="wrap-anywhere">{reading ? `Reading ${reading}...` : 'Searching your notes...'}</span>
  </div>
)}
        {(error || (loadError && messages.length === 0)) && <p className="text-sm text-red-600">{error || loadError}</p>}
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