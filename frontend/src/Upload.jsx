import { useState } from 'react'
import { FileUp } from 'lucide-react'
import { uploadPdf } from './api'

export default function Upload({ onAsk }) {
  const [status, setStatus] = useState('No notes added yet.')
  const [ready, setReady] = useState(false)

  async function handleFile(e) {
    const file = e.target.files[0]
    if (!file) return
    setStatus('Uploading...')
    setReady(false)
    try {
      const data = await uploadPdf(file)
      setStatus(data.filename + ' is ready.')
      setReady(true)
    } catch {
      setStatus('Upload failed. Please try again.')
    }
  }

  return (
    <div className="flex-1 overflow-y-auto p-6 md:p-12">
      <h1 className="text-4xl font-light">Hi, <b>there</b></h1>
      <p className="text-xl text-gray-500">Your AI tutor, always here.</p>

      <div className="mt-8 grid gap-4 md:grid-cols-2">
        <div className="rounded-3xl bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Add your notes</h2>
          <p className="mt-1 text-gray-500">{status}</p>
          <label className="mt-4 inline-flex cursor-pointer items-center gap-2 rounded-full bg-violet-600 px-5 py-2 text-white focus-within:ring-4 focus-within:ring-violet-300">
            <FileUp size={18} /> Choose PDF
            <input type="file" accept=".pdf" onChange={handleFile} className="sr-only" />
          </label>
        </div>

        {ready && (
          <button onClick={onAsk} className="rounded-3xl bg-violet-100 p-6 text-lg text-violet-800">
            Ask a question
          </button>
        )}
      </div>
    </div>
  )
}