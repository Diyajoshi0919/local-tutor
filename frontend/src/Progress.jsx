const subjects = [
  { name: 'Algorithms', score: 78 },
  { name: 'Data Structures', score: 62 },
  { name: 'System Design', score: 35 },
  { name: 'Databases', score: 20 },
]

export default function Progress() {
  return (
    <div className="flex-1 overflow-y-auto p-6 md:p-12">
      <h1 className="text-2xl font-semibold">Your progress</h1>

      <div className="mt-6 grid grid-cols-2 gap-4 md:grid-cols-4">
        {subjects.map(({ name, score }) => (
          <div key={name} className="flex flex-col items-center rounded-3xl bg-white p-4 shadow-sm">
            <div className="grid size-24 place-items-center rounded-full" style={{ background: `conic-gradient(#7c3aed ${score}%, #ede9fe 0)` }}>
              <div className="grid size-18 place-items-center rounded-full bg-white font-bold">{score}%</div>
            </div>
            <p className="mt-3 text-center text-sm">{name}</p>
          </div>
        ))}
      </div>
    </div>
  )
}