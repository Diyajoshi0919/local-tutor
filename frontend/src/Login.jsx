import { useState } from 'react'
import { GraduationCap, Eye, EyeOff } from 'lucide-react'
import { logIn, register } from './api'

export default function Login({ onDone }) {
  const [isNew, setIsNew] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [show, setShow] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    const { username, password } = e.target.elements
    setBusy(true)
    setError('')
    try {
      onDone(await (isNew ? register : logIn)(username.value.trim(), password.value))
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <main className="grid min-h-dvh place-items-center bg-linear-to-br from-sky-200 via-orange-50 to-green-100 p-4">
      <form onSubmit={handleSubmit} className="w-full max-w-sm space-y-4 rounded-3xl bg-white p-6 shadow-lg shadow-violet-100 md:p-8">
        <div className="flex items-center gap-3">
          <span className="rounded-xl bg-violet-600 p-2 text-white"><GraduationCap size={22} /></span>
          <span className="text-xl font-bold tracking-tight text-gray-900">Local Tutor</span>
        </div>
        <h1 className="text-2xl font-semibold">{isNew ? 'Create your account' : 'Log in'}</h1>

        <label className="block text-sm text-gray-600">
          Username
          <input name="username" autoComplete="username" required minLength={3} maxLength={30} pattern="[A-Za-z0-9_.\-]+" title="Letters, numbers, dot, dash and underscore" className="mt-1 w-full rounded-xl border border-violet-200 px-4 py-2 text-base text-gray-900" />
        </label>

        <label className="block text-sm text-gray-600">
          Password {isNew && '(at least 8 characters)'}
          <span className="relative mt-1 block">
            <input name="password" type={show ? 'text' : 'password'} autoComplete={isNew ? 'new-password' : 'current-password'} required minLength={8} className="w-full rounded-xl border border-violet-200 py-2 pr-12 pl-4 text-base text-gray-900" />
            <button type="button" onClick={() => setShow(!show)} aria-label={show ? 'Hide password' : 'Show password'} className="absolute top-1/2 right-3 -translate-y-1/2 text-gray-500 hover:text-violet-700">
              {show ? <EyeOff size={20} /> : <Eye size={20} />}
            </button>
          </span>
        </label>

        {error && <p role="alert" className="text-sm text-red-600">{error}</p>}

        <button disabled={busy} className="w-full rounded-full bg-violet-600 px-5 py-3 text-white disabled:opacity-50">
          {isNew ? 'Create account' : 'Log in'}
        </button>
        <button type="button" onClick={() => { setIsNew(!isNew); setError('') }} className="w-full text-sm text-violet-700">
          {isNew ? 'I already have an account' : 'Create a new account'}
        </button>
      </form>
    </main>
  )
}