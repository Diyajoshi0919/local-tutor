import { useState, useEffect, useCallback } from 'react'
import { Paperclip, ArrowUp, ListChecks, CalendarDays, ChartColumn, FileText, Trash2, LogOut } from 'lucide-react'
import { deleteDocument, getDocuments, getToday, importNotes, uploadPdf } from './api'

// The text under each card. "data" is the reply from GET /today
const tasks = [
  { page: 'practice', Icon: ListChecks, title: 'Practice', note: (data) => `${data.questions} questions ready` },
  { page: 'revision', Icon: CalendarDays, title: 'Revise', note: (data) => `${data.cards_due} cards due today` },
  { page: 'progress', Icon: ChartColumn, title: 'Weakest topic', note: (data) => (data.weakest ? `${data.weakest.name}, ${data.weakest.score}%` : 'No scores yet') },
]

const isWorking = (doc) => doc.status === 'reading' || doc.status === 'topics' || (doc.status === 'ready' && doc.questions < doc.topics)

function docNote(doc) {
  if (doc.error) return doc.error
  if (doc.status === 'reading') return doc.topics ? `Your syllabus is ready with ${doc.topics} topics. Reading the text...` : 'Reading...'
  if (doc.status === 'topics') return 'You can ask about it. Finding topics...'
  if (doc.questions < doc.topics) return `Ready. ${doc.topics} topics, ${doc.questions} questions so far...`
  return `Ready. ${doc.topics} topics, a question for each`
}

export default function Upload({ user, onGo, onLogOut }) {
  const [status, setStatus] = useState('')
  const [content, setContent] = useState('')
  const [busy, setBusy] = useState(false)
  const [today, setToday] = useState(null)
  const [docs, setDocs] = useState([])
  const [loadError, setLoadError] = useState('')

  const refresh = useCallback(
    () =>
      Promise.all([getToday(), getDocuments()])
        .then(([newToday, newDocs]) => { setToday(newToday); setDocs(newDocs); setLoadError('') })
        .catch((error) => setLoadError(error.message)),
    [],
  )

  useEffect(() => { refresh() }, [refresh])

  // Look again every 3 seconds while a document is being read
  const working = docs.some(isWorking)
  useEffect(() => {
    if (!working) return
    const timer = setInterval(refresh, 3000)
    return () => clearInterval(timer)
  }, [working, refresh])

  async function run(request, done) {
    setBusy(true)
    setStatus('')
    try {
      setStatus(done(await request()))
      await refresh()
    } catch (error) {
      setStatus(error.message)
    }
    setBusy(false)
  }

  const added = (data) => {
    setContent('')
    return data.already_added ? `You already have ${data.filename}.` : `${data.filename} is saved to your account.`
  }

  function handleFile(e) {
    const file = e.target.files[0]
    if (file) run(() => uploadPdf(file), added)
    e.target.value = '' // so the same file can be picked again after an error
  }

  function handleAdd() {
    const value = content.trim()
    if (!value) return
    const type = /^https?:\/\/\S+$/.test(value) ? 'url' : 'text'
    run(() => importNotes(type, value), added)
  }

  function handleDelete(doc) {
    if (!window.confirm(`Remove ${doc.filename} with its topics, questions and flashcards? Your history is kept.`)) return
    run(() => deleteDocument(doc.doc_id), () => `${doc.filename} was removed.`)
  }

  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'

  return (
    <div className="flex-1 overflow-y-auto p-6 md:p-12">
      <header className="flex items-start justify-between gap-4">
        <div className="min-w-0">
         <h1 className="text-2xl font-bold tracking-tight wrap-anywhere md:text-3xl">
  {greeting},{' '}
            <span className="bg-linear-to-r from-violet-600 to-indigo-400 bg-clip-text text-transparent capitalize">{user.username}</span> 👋
          </h1>
          <p className="mt-2 text-lg text-gray-500">What are we studying today?</p>
        </div>
        <span title={user.username} className="grid size-14 shrink-0 place-items-center rounded-full bg-violet-600 text-2xl font-semibold text-white uppercase ring-4 ring-violet-200">{user.username[0]}</span>
      </header>
      <button onClick={onLogOut} className="mt-2 flex items-center gap-2 text-sm text-gray-600 md:hidden">
        <LogOut size={16} /> Log out
      </button>

      <div className="mt-6 rounded-3xl border border-violet-100 bg-white p-3 shadow-lg shadow-violet-100">
        <textarea value={content} onChange={(e) => setContent(e.target.value)} rows={3} placeholder="Paste notes or a link, or attach a PDF" className="w-full resize-none p-2 outline-violet-400" />
        <div className="flex items-center justify-between">
          <label className="flex cursor-pointer items-center gap-2 rounded-full p-2 text-gray-600 focus-within:ring-2 focus-within:ring-violet-400">
            <Paperclip size={18} /> Attach PDF
            <input type="file" accept=".pdf" onChange={handleFile} disabled={busy} className="sr-only" />
          </label>
          <button onClick={handleAdd} disabled={busy} aria-label="Add notes" className="rounded-full bg-violet-600 p-3 text-white disabled:opacity-50">
            <ArrowUp size={18} />
          </button>
        </div>
      </div>
      <p className="mt-3 text-sm text-gray-600">{busy ? 'Working...' : status}</p>
      {loadError && <p className="text-sm text-red-600">{loadError}</p>}

      <h2 className="mt-6 text-lg font-semibold">Your PDFs and notes</h2>
      {today && docs.length === 0 && <p className="mt-2 text-gray-600">Nothing yet. Attach a PDF to get your syllabus and practice questions.</p>}
      <div className="mt-3 space-y-2">
        {docs.map((doc) => (
          <div key={doc.doc_id} className="flex items-center gap-3 rounded-2xl bg-white px-4 py-3">
            <FileText size={20} className="shrink-0 text-violet-600" />
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium" title={doc.filename}>{doc.filename}</p>
              <p className={`text-sm ${doc.error ? 'text-red-600' : 'text-gray-500'}`}>{docNote(doc)}</p>
            </div>
            <button onClick={() => handleDelete(doc)} disabled={busy} aria-label={`Remove ${doc.filename}`} className="p-2 text-gray-400 hover:text-red-500">
              <Trash2 size={18} />
            </button>
          </div>
        ))}
      </div>

      <h2 className="mt-6 text-lg font-semibold">Today</h2>
      <div className="mt-3 grid gap-3 md:grid-cols-3">
        {tasks.map(({ page, Icon, title, note }) => (
          <button key={page} onClick={() => onGo(page)} className="rounded-2xl border border-violet-100 bg-white p-4 text-left hover:border-violet-400">
            <Icon className="text-violet-600" />
            <p className="mt-3 font-semibold">{title}</p>
            <p className="text-sm text-gray-500">{today ? note(today) : '...'}</p>
          </button>
        ))}
      </div>
    </div>
  )
}
