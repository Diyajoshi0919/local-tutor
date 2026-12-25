import { useState, useEffect } from 'react'
import { Plus, X } from 'lucide-react'

const sample = [
  { name: 'Algorithms', topics: ['Sorting', 'Searching'] },
  { name: 'Data Structures', topics: ['Trees', 'Graphs'] },
]

function AddBox({ placeholder, onAdd }) {
  function handleSubmit(e) {
    e.preventDefault()
    const value = e.target.elements.entry.value.trim()
    if (value) onAdd(value)
    e.target.reset()
  }

  return (
    <form onSubmit={handleSubmit} className="flex gap-2">
      <input name="entry" placeholder={placeholder} className="min-w-0 flex-1 rounded-full border border-violet-200 bg-white px-4 py-2" />
      <button aria-label="Add" className="rounded-full bg-violet-600 p-2 text-white"><Plus size={20} /></button>
    </form>
  )
}

export default function Syllabus({ onPick }) {
  const [units, setUnits] = useState(() => JSON.parse(localStorage.getItem('units')) || sample)

  useEffect(() => {
    localStorage.setItem('units', JSON.stringify(units))
  }, [units])

  const addUnit = (name) => setUnits([...units, { name, topics: [] }])
  const setTopics = (i, topics) => setUnits(units.map((u, n) => (n === i ? { ...u, topics } : u)))

  return (
    <div className="flex-1 space-y-4 overflow-y-auto p-6 md:p-12">
      <h1 className="text-2xl font-semibold">Your syllabus</h1>
      <AddBox placeholder="Add a unit, e.g. Dynamic Programming" onAdd={addUnit} />

      {units.map((unit, i) => (
        <div key={i} className="space-y-2 rounded-3xl bg-white p-5 shadow-sm">
          <h2 className="text-lg font-semibold">{unit.name}</h2>
          {unit.topics.map((topic, t) => (
            <div key={t} className="flex items-center gap-2 rounded-xl bg-violet-50 px-4 py-2">
              <button onClick={() => onPick(topic)} className="flex-1 text-left">{topic}</button>
              <button onClick={() => setTopics(i, unit.topics.filter((_, n) => n !== t))} aria-label={`Remove ${topic}`} className="text-gray-400 hover:text-red-500"><X size={16} /></button>
            </div>
          ))}
          <AddBox placeholder="Add a topic" onAdd={(topic) => setTopics(i, [...unit.topics, topic])} />
        </div>
      ))}
    </div>
  )
}