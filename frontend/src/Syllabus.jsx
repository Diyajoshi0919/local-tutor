import { useState, useEffect } from 'react'
import { Plus, X } from 'lucide-react'
import { addTopic, deleteTopic, getSyllabus } from './api'

function AddBox({ placeholder, onAdd }) {
  function handleSubmit(e) {
    e.preventDefault()
    const value = e.target.elements.entry.value.trim()
    if (value) onAdd(value)
    e.target.reset()
  }

  return (
    <form onSubmit={handleSubmit} className="flex gap-2">
      <input name="entry" aria-label={placeholder} placeholder={placeholder} maxLength={80} className="min-w-0 flex-1 rounded-full border border-violet-200 bg-white px-4 py-2" />
      <button aria-label="Add" className="rounded-full bg-violet-600 p-2 text-white"><Plus size={20} /></button>
    </form>
  )
}

// One unit for each PDF, with the topics found in it
export default function Syllabus({ onPick, onGo }) {
  const [units, setUnits] = useState(null)
  const [error, setError] = useState('')
  const load = () => getSyllabus().then(setUnits).catch((err) => setError(err.message))

  useEffect(() => { load() }, [])

  // Look again every 3 seconds while a PDF is being read
  const working = units?.some((u) => u.status === 'reading' || u.status === 'topics')
  useEffect(() => {
    if (!working) return
    const timer = setInterval(load, 3000)
    return () => clearInterval(timer)
  }, [working])

  async function change(request) {
    setError('')
    try {
      await request()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="flex-1 space-y-4 overflow-y-auto p-6 md:p-12">
      <h1 className="text-2xl font-semibold">Your syllabus</h1>
      {error && <p className="text-red-600">{error}</p>}
      {!units && !error && <p className="text-gray-600">Loading...</p>}
      {units?.length === 0 && (
        <div className="rounded-3xl bg-white p-5 shadow-sm">
          <p>Your syllabus is made from your PDFs. Attach one to start.</p>
          <button onClick={() => onGo('home')} className="mt-3 rounded-full bg-violet-600 px-5 py-2 text-white">Attach a PDF</button>
        </div>
      )}

      {units?.map((unit) => (
        <div key={unit.doc_id} className="space-y-2 rounded-3xl bg-white p-5 shadow-sm">
          <h2 className="text-lg font-semibold wrap-anywhere">{unit.name}</h2>
          {unit.status === 'failed' && <p className="text-gray-500">This file could not be read.</p>}
          {(unit.status === 'reading' || unit.status === 'topics') && (
            <p className="text-gray-500">{unit.topics.length ? 'Still reading this PDF. Practice opens in about half a minute.' : 'Finding topics...'}</p>
          )}
          {unit.topics.map((topic) => (
            <div key={topic.id} className="flex items-center gap-2 rounded-xl bg-violet-50 px-4 py-2">
              <button onClick={() => onPick(topic.id)} className="flex-1 text-left">{topic.name}</button>
              <button onClick={() => change(() => deleteTopic(topic.id))} aria-label={`Remove ${topic.name}`} className="text-gray-400 hover:text-red-500"><X size={16} /></button>
            </div>
          ))}
          {unit.status === 'ready' && <AddBox placeholder="Add a topic from this PDF" onAdd={(name) => change(() => addTopic(unit.doc_id, name))} />}
        </div>
      ))}
    </div>
  )
}
