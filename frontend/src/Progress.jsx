import { useState, useEffect } from 'react'
import { Target, ArrowRight } from 'lucide-react'
import { getProgress } from './api'


function color(score) {
  if (score >= 70) return '#16a34a'
  if (score >= 40) return '#f59e0b'
  return '#ef4444'
}

export default function Progress({ onPractise }) {
  const [subjects, setSubjects] = useState([])
  const [status, setStatus] = useState('Loading...')

  useEffect(() => {
    getProgress()
      .then((data) => {
        setSubjects(data)
        setStatus(data.length ? '' : 'No scores yet. Answer a practice question to see your progress.')
      })
      .catch((error) => setStatus(error.message))
  }, [])

  const weakest = [...subjects].sort((a, b) => a.score - b.score)[0]

  if (!weakest) {
    return (
      <div className="flex-1 overflow-y-auto p-6 md:p-12">
        <h1 className="text-3xl font-semibold tracking-tight text-gray-900">Your progress</h1>
        <p className="mt-6 text-gray-600">{status}</p>
      </div>
    )
  }

  return (
    <div className="flex-1 overflow-y-auto p-6 md:p-12">
<h1 className="pl-6.5 text-3xl font-semibold tracking-tight text-gray-900">Your progress</h1>

      <div className="mt-6 flex flex-wrap items-center gap-5 rounded-3xl border-2 border-violet-200 bg-white p-6 shadow-lg shadow-violet-100">
        <span className="rounded-2xl bg-violet-600 p-4 text-white">
          <Target size={32} />
        </span>
       <div className="w-full md:w-auto md:min-w-48 md:flex-1">
          <p className="text-sm font-medium text-violet-600">Revise next</p>
          <p className="text-2xl font-bold">{weakest.name}</p>
          <div className="mt-2 h-2 rounded-full bg-violet-100">
            <div className="h-2 rounded-full bg-violet-600" style={{ width: `${weakest.score}%` }} />
          </div>
          <p className="mt-1 text-sm text-gray-500">{weakest.score}% mastered</p>
        </div>
        <button onClick={() => onPractise(weakest.topic_id)} className="inline-flex items-center gap-2 rounded-full bg-violet-600 px-5 py-3 text-white hover:bg-violet-700">
          Practise now <ArrowRight size={18} />
        </button>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-4 md:grid-cols-4">
        {subjects.map(({ topic_id, name, score }) => (
          <div key={topic_id} className="flex flex-col items-center rounded-3xl bg-white p-4 shadow-sm">
            <div className="grid size-24 place-items-center rounded-full" style={{ background: `conic-gradient(${color(score)} ${score}%, #f1f0f5 0)` }}>
              <div className="grid size-19 place-items-center rounded-full bg-white text-lg font-bold">{score}%</div>
            </div>
            <p className="mt-3 text-center text-sm font-medium">{name}</p>
          </div>
        ))}
      </div>
    </div>
  )
}