import { useState } from 'react'
import { Paperclip, ArrowUp, ListChecks, CalendarDays, ChartColumn } from 'lucide-react'
import { uploadPdf, importNotes } from './api'
import { cards } from './cards'
import { subjects } from './subjects'
const today = [
  { page: 'practice', Icon: ListChecks, title: 'Practice', note: '1 question ready' },
  { page: 'revision', Icon: CalendarDays, title: 'Revise', note: '1 card due today' },
  { page: 'progress', Icon: ChartColumn, title: 'Weakest subject', note: 'Databases, 20%' },
]

export default function Upload({ onGo }) {
  const [status, setStatus] = useState('')
  const [content, setContent] = useState('')

  async function add(request) {
    setStatus('Adding...')
    try {
      const data = await request()
      setStatus(data.filename + ' is ready. Open Chat to ask about it.')
      setContent('')
    } catch {
      setStatus('That did not work. Please try again.')
    }
  }

  function handleFile(e) {
    const file = e.target.files[0]
    if (file) add(() => uploadPdf(file))
  }

  function handleAdd() {
    const value = content.trim()
    if (!value) return
    const type = /^https?:\/\/\S+$/.test(value) ? 'url' : 'text'
    add(() => importNotes(type, value))
  }
  const due = JSON.parse(localStorage.getItem('due')) || {}
const count = cards.filter((c) => (due[c.q] || c.due) === 'Today').length
const weakest = [...subjects].sort((a, b) => a.score - b.score)[0]
  return (
    <div className="flex-1 overflow-y-auto p-6 md:p-12">
      <h1 className="text-3xl font-semibold tracking-tight">What are we studying today?</h1>

      <div className="mt-6 rounded-3xl border border-violet-100 bg-white p-3 shadow-lg shadow-violet-100">
        <textarea value={content} onChange={(e) => setContent(e.target.value)} rows={3} placeholder="Paste notes or a link, or attach a PDF" className="w-full resize-none p-2 outline-violet-400" />
        <div className="flex items-center justify-between">
          <label className="flex cursor-pointer items-center gap-2 rounded-full p-2 text-gray-600 focus-within:ring-2 focus-within:ring-violet-400">
            <Paperclip size={18} /> Attach PDF
            <input type="file" accept=".pdf" onChange={handleFile} className="sr-only" />
          </label>
          <button onClick={handleAdd} aria-label="Add notes" className="rounded-full bg-violet-600 p-3 text-white">
            <ArrowUp size={18} />
          </button>
        </div>
      </div>
      <p className="mt-3 text-sm text-gray-600">{status}</p>

      <h2 className="mt-6 text-lg font-semibold">Today</h2>
      <div className="mt-3 grid gap-3 md:grid-cols-3">
        {today.map(({ page, Icon, title, note }) => (
          <button key={page} onClick={() => onGo(page)} className="rounded-2xl border border-violet-100 bg-white p-4 text-left hover:border-violet-400">
            <Icon className="text-violet-600" />
            <p className="mt-3 font-semibold">{title}</p>
            <p className="text-sm text-gray-500">{page === 'revision' ? `${count} due today` : page === 'progress' ? `${weakest.name}, ${weakest.score}%` : note}</p>
          </button>
        ))}
      </div>
    </div>
  )
}