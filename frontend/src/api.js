const API = import.meta.env.VITE_API_URL // empty means fake data
const NOT_READY = true // /import and /grade are not in the backend yet
const wait = () => new Promise((done) => setTimeout(done, 800))

async function send(path, options) {
  const res = await fetch(API + path, options)
  if (!res.ok) throw new Error('Server error ' + res.status)
  return res.json()
}

export async function uploadPdf(file) {
  if (!API) {
    await wait()
    return { filename: file.name }
  }
  const body = new FormData()
  body.append('file', file)
  return send('/upload', { method: 'POST', body })
}

export async function askQuestion(question, style) {
  if (!API) {
    await wait()
    return {
      answer: `Fake ${style} answer to: "${question}"`,
      sources: [{ file: 'notes.pdf', page: 1, text: 'Sample text from your notes. The real paragraph will appear here.' }],
    }
  }
  return send('/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, style }),
  })
}
  
export async function importNotes(type, content) {
  if (!API || NOT_READY) {
    await wait()
    return { filename: type === 'url' ? 'Web page' : 'Pasted text' }
  }
  return send('/import', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type, content }),
  })
}
export async function gradeAnswer(topic, answer) {
if (!API || NOT_READY) {
    await wait()
    return { score: 70, feedback: `Sample feedback on ${topic}: good start, now add an example.` }
  }
  return send('/grade', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topic, answer }),
  })
}