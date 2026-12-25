import { useState } from 'react'

const cards = [
  { q: 'What does RAG do?', a: 'It finds useful parts of your notes, then answers from them.', due: 'Today' },
  { q: 'What is a chunk?', a: 'A small piece of a document.', due: 'Tomorrow' },
  { q: 'What is an embedding?', a: 'Text turned into numbers that capture meaning.', due: 'In 3 days' },
]

export default function Revision() {
  const [index, setIndex] = useState(0)
  const [flipped, setFlipped] = useState(false)
  const card = cards[index]
  const [due, setDue] = useState({})
  const [last, setLast] = useState('')
  function rate(when) {
  setDue({ ...due, [card.q]: when })
  setIndex((index + 1) % cards.length)
  setFlipped(false)
}

  return (
    <div className="flex-1 space-y-4 overflow-y-auto p-6 md:p-12">
      <h1 className="text-2xl font-semibold">Revision</h1>

      <button onClick={() => setFlipped(!flipped)} className="min-h-44 w-full rounded-3xl bg-white p-6 text-lg shadow-sm">
        {flipped ? card.a : card.q}
        <span className="mt-4 block text-sm text-gray-500">Tap to flip</span>
      </button>
      <div className="flex flex-wrap gap-2">
  {[['Again', 'Today'], ['Good', 'In 3 days'], ['Easy', 'In 1 week']].map(([label, when]) => (
    <button key={label} onClick={() => { setLast(label); rate(when) }} className={`rounded-full border px-5 py-2 ${last === label ? 'border-violet-600 bg-violet-600 text-white' : 'border-violet-200 bg-white'}`}>
      {label}
    </button>
  ))}
</div>

      <h2 className="pt-4 text-lg font-semibold">Schedule</h2>
      {cards.map((c) => (
        <div key={c.q} className="flex justify-between gap-4 rounded-2xl bg-white px-4 py-3">
          <span>{c.q}</span>
      <span className="shrink-0 text-violet-700">{due[c.q] || c.due}</span>
        </div>
      ))}
    </div>
  )
}