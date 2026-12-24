const units = [
  { name: 'Algorithms', topics: ['Time and Space Complexity', 'Sorting', 'Searching'] },
  { name: 'Data Structures', topics: ['Arrays and Hashing', 'Trees', 'Graphs'] },
  { name: 'System Design', topics: ['Basics', 'Caching'] },
]

export default function Syllabus() {
  return (
    <div className="flex-1 space-y-4 overflow-y-auto p-6 md:p-12">
      <h1 className="text-2xl font-semibold">Your syllabus</h1>

      {units.map((unit) => (
        <details key={unit.name} className="rounded-3xl bg-white p-5 shadow-sm">
          <summary className="cursor-pointer text-lg font-semibold">{unit.name}</summary>
          <ul className="mt-3 space-y-2">
            {unit.topics.map((topic) => (
              <li key={topic} className="rounded-xl bg-violet-50 px-4 py-2">{topic}</li>
            ))}
          </ul>
        </details>
      ))}
    </div>
  )
}