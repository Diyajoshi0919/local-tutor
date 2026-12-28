import { useState, useEffect } from 'react'
import { getNextQuestion, getQuestion, gradeAnswer } from './api'
import { LoaderCircle } from 'lucide-react'
export default function Practice({ topicId, onGo }) {
  const [current, setCurrent] = useState(null) // the reply from GET /question
  const [status, setStatus] = useState('Getting a question...')
  const [answer, setAnswer] = useState('')
  const [showHint, setShowHint] = useState(false)
  const [result, setResult] = useState(null) // the reply from POST /grade
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  function show(question) {
    setCurrent(question)
    setStatus('')
    setAnswer('')
    setShowHint(false)
    setResult(null)
    setMessage('')
  }

  useEffect(() => {
    // The timer stops React's double run in dev mode from asking the AI twice
    const timer = setTimeout(() => {
      const request = topicId ? getQuestion(topicId) : getNextQuestion()
      request.then(show).catch((error) => setStatus(error.message))
    })
    return () => clearTimeout(timer)
  }, [topicId])

  async function run(text, request) {
    setBusy(true)
    setMessage(text)
    try {
      await request()
      setMessage('')
    } catch (error) {
      setMessage(error.message)
    }
    setBusy(false)
  }

  function handleSubmit() {
    if (!answer.trim()) return setMessage('Write an answer first.')
    setResult(null)
    run('Checking your answer...', async () => setResult(await gradeAnswer(current.id, answer)))
  }

  // Use a prepared question when there is one, because that is quick
  const handleNext = () => run('Getting the next question...', async () => {
    const next = await getNextQuestion()
    show(next && next.id !== current.id ? next : await getQuestion(current.topic_id, true))
  })

  const handleNew = () => run('Writing a new question. This can take half a minute...', async () => {
    show(await getQuestion(current.topic_id, true))
  })

  return (
    <div className="flex-1 space-y-4 overflow-y-auto p-6 md:p-12">
      <h1 className="text-2xl font-semibold">Practice</h1>

      {!current && status && <p className="text-gray-600">{status}</p>}
      {!current && !status && (
        <div className="rounded-3xl bg-white p-5 shadow-sm">
          <p>No question is waiting. Attach a PDF to get questions from it, or pick a topic in your syllabus.</p>
          <div className="mt-3 flex flex-wrap gap-3">
            <button onClick={() => onGo('home')} className="rounded-full bg-violet-600 px-5 py-2 text-white">Attach a PDF</button>
            <button onClick={() => onGo('syllabus')} className="rounded-full border border-violet-600 px-5 py-2 text-violet-700">Open syllabus</button>
          </div>
        </div>
      )}

      {current && (
        <div className="rounded-3xl bg-white p-5 shadow-sm">
          <p className="text-sm text-violet-700">{current.topic}</p>
          <p className="truncate text-xs text-gray-500">From {current.file}</p>
          <p className="mt-2 font-semibold">{current.question}</p>
          <textarea value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Write your answer here" rows={4} className="mt-3 w-full rounded-2xl bg-violet-50 p-4" />

          <div className="mt-3 flex flex-wrap gap-3">
            <button onClick={handleSubmit} disabled={busy} className="rounded-full bg-violet-600 px-5 py-2 text-white disabled:opacity-50">Submit answer</button>
            <button onClick={() => setShowHint(!showHint)} className="rounded-full border border-violet-600 px-5 py-2 text-violet-700">
              {showHint ? 'Hide hint' : 'Show hint'}
            </button>
            <button onClick={handleNext} disabled={busy} className="rounded-full border border-violet-600 px-5 py-2 text-violet-700 disabled:opacity-50">Next question</button>
            <button onClick={handleNew} disabled={busy} className="rounded-full border border-violet-600 px-5 py-2 text-violet-700 disabled:opacity-50">New on this topic</button>
          </div>

          {showHint && <p className="mt-3 text-gray-500">{current.hint}</p>}
        </div>
      )}

     {message && (
  <div role="status" className="flex items-center gap-3 rounded-2xl border border-violet-200 bg-white p-4 text-violet-700">
    {busy && <LoaderCircle size={20} className="shrink-0 animate-spin" />}
    <span>{message}</span>
  </div>
)}
      {result && (
        <div className="space-y-2 rounded-3xl bg-green-50 p-5">
          <p className="font-semibold">Score: {result.score}/100</p>
          <p>{result.feedback}</p>
          <p className="text-sm text-gray-600">Correct answer: {result.correct}</p>
        </div>
      )}
    </div>
  )
}
