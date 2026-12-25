import { useState } from 'react'
import { gradeAnswer } from './api'
const question = {
  hint: 'Start with what it is, then give one example.',
}

export default function Practice({ topic }) {
  const [answer, setAnswer] = useState('')
  const [showHint, setShowHint] = useState(false)
  const [feedback, setFeedback] = useState('')

  async function handleSubmit() {
  if (!answer.trim()) {
    setFeedback('Write an answer first.')
    return
  }
  setFeedback('Checking...')
  try {
    const data = await gradeAnswer(topic, answer)
    setFeedback(`Score: ${data.score}/100. ${data.feedback}`)
  } catch {
    setFeedback('Could not check your answer. Please try again.')
  }
}
  return (
    <div className="flex-1 space-y-4 overflow-y-auto p-6 md:p-12">
      <h1 className="text-2xl font-semibold">Practice</h1>

      <div className="rounded-3xl bg-white p-5 shadow-sm">
        <p className="text-sm text-violet-700">{topic}</p>
<p className="font-semibold">Explain {topic} in your own words.</p>
        <textarea value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Write your answer here" rows={4} className="mt-3 w-full rounded-2xl bg-violet-50 p-4" />

        <div className="mt-3 flex flex-wrap gap-3">
          <button onClick={handleSubmit} className="rounded-full bg-violet-600 px-5 py-2 text-white">Submit answer</button>
          <button onClick={() => setShowHint(!showHint)} className="rounded-full border border-violet-600 px-5 py-2 text-violet-700">
            {showHint ? 'Hide hint' : 'Show hint'}
          </button>
        </div>

        {showHint && <p className="mt-3 text-gray-500">{question.hint}</p>}
      </div>

      {feedback && <div className="rounded-3xl bg-green-50 p-5">{feedback}</div>}
    </div>
  )
}