// Every request to the backend is in this file.
// Vite sends /api/... to the backend (see vite.config.js).
const API = '/api'

async function request(path, options) {
  let res
  try {
    res = await fetch(API + path, options)
  } catch {
    throw new Error('Could not reach the server. Is it running?')
  }
  if (res.ok) return res
  // The backend sends every error as { detail: "message" }
  const data = await res.json().catch(() => null)
  if (res.status === 401 && path !== '/auth/login') window.dispatchEvent(new Event('logged-out'))
  if (data?.detail) throw new Error(data.detail)
  // 502 comes from Vite when the backend is off. Anything else is a backend crash.
  if (res.status === 502) throw new Error('Could not reach the backend. Is it running?')
  throw new Error('The backend had an error. The reason is in its terminal.')
}

const send = async (path, options) => (await request(path, options)).json()

const json = (method, body) => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

// Account
export const getMe = () => send('/auth/me')
export const logIn = (username, password) => send('/auth/login', json('POST', { username, password }))
export const register = (username, password) => send('/auth/register', json('POST', { username, password }))
export const logOut = () => send('/auth/logout', { method: 'POST' })

// Home
export const getToday = () => send('/today')
export const getDocuments = () => send('/documents')
export const deleteDocument = (id) => send(`/documents/${id}`, { method: 'DELETE' })
export const importNotes = (type, content) => send('/import', json('POST', { type, content }))
export function uploadPdf(file) {
  const body = new FormData()
  body.append('file', file)
  return send('/upload', { method: 'POST', body })
}

// Chat
export const getChats = () => send('/chats')
export const createChat = () => send('/chats', { method: 'POST' })
// Tells the backend to hold background work, so that answers start sooner
export const chatOpen = () => send('/chat-open', { method: 'POST' }).catch(() => {})
export const clearChat = (id) => send(`/chats/${id}/messages`, { method: 'DELETE' })

// The answer arrives in pieces, one JSON object per line. onText gets each piece of
// text as it comes, onReading gets the page being read, and the sources are returned
// at the end.
export async function askQuestion(question, style, chatId, onText, onReading) {
  const res = await request('/ask', json('POST', { question, style, chat_id: chatId }))
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader()
  let rest = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) throw new Error('The answer was cut off. Please try again.')
    const lines = (rest + value).split('\n')
    rest = lines.pop() // the last line may not be complete yet
    for (const line of lines) {
      const data = JSON.parse(line)
      if (data.error) throw new Error(data.error)
      if (data.sources) return data.sources
      if (data.reading) onReading(data.reading)
      else onText(data.text)
    }
  }
}

// Syllabus
export const getSyllabus = () => send('/syllabus')
export const addTopic = (docId, name) => send('/topics', json('POST', { doc_id: docId, name }))
export const deleteTopic = (id) => send(`/topics/${id}`, { method: 'DELETE' })

// Practice and progress
export const getNextQuestion = () => send('/question')
export const getQuestion = (topicId, isNew = false) => send(`/question?topic_id=${topicId}&new=${isNew}`)
export const gradeAnswer = (questionId, answer) =>
  send('/grade', json('POST', { question_id: questionId, answer }))
export const getProgress = () => send('/progress')

// Revision
export const getCards = () => send('/cards')
export const reviewCard = (id, rating) => send(`/cards/${id}/review`, json('POST', { rating }))
export const getHistory = () => send('/history')
