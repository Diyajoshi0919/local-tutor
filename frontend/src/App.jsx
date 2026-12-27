import { useState, useEffect } from 'react'
import { House, BookOpen, ListChecks, MessageCircle, ChartColumn, CalendarDays,GraduationCap } from 'lucide-react'
import Upload from './Upload'
import Chat from './Chat'
import Syllabus from './Syllabus'
import Practice from './Practice'
import Progress from './Progress'
import Revision from './Revision'
const links = [
  { id: 'home', label: 'Home', Icon: House },
  { id: 'syllabus', label: 'Syllabus', Icon: BookOpen },
  { id: 'practice', label: 'Practice', Icon: ListChecks },
  { id: 'chat', label: 'Chat', Icon: MessageCircle },
  { id: 'progress', label: 'Progress', Icon: ChartColumn },
  { id: 'revision', label: 'Revision', Icon: CalendarDays },
]

export default function App() {
  const [page, setPage] = useState('home')
  const [topic, setTopic] = useState('Searching')
  const welcome = [{ text: 'Hi! Ask me anything from your notes.' }]

const [chats, setChats] = useState(() => {
  const saved = localStorage.getItem('chats')
  if (saved) return JSON.parse(saved)
  const old = localStorage.getItem('chat')
  return [{ id: 1, messages: old ? JSON.parse(old) : welcome }]
})
const [chatId, setChatId] = useState(1)
const messages = chats.find((c) => c.id === chatId).messages

function setMessages(change) {
  setChats((all) => all.map((c) => {
    if (c.id !== chatId) return c
    const next = typeof change === 'function' ? change(c.messages) : change
    return { ...c, messages: next }
  }))
}


function newChat() {
  const id = Date.now()
  setChats([...chats, { id, messages: welcome }])
  setChatId(id)
}
useEffect(() => {
  localStorage.setItem('chats', JSON.stringify(chats))
}, [chats])
  let screen = <p className="p-8 text-gray-500">This screen is coming soon.</p>
if (page === 'home') screen = <Upload onGo={setPage} />
 if (page === 'chat') screen = <Chat messages={messages} setMessages={setMessages} chats={chats} chatId={chatId} onOpen={setChatId} onNew={newChat} />
if (page === 'syllabus') screen = <Syllabus onPick={(t) => { setTopic(t); setPage('practice') }} />
if (page === 'practice') screen = <Practice topic={topic} />
  if (page === 'progress') screen = <Progress />
  if (page === 'revision') screen = <Revision />
  return (
    <main className="flex h-dvh flex-col bg-linear-to-br from-sky-200 via-orange-50 to-green-100 md:flex-row">
      <nav className="order-last flex bg-white p-1 md:order-first md:w-52 md:flex-col md:gap-2 md:p-4">
       <div className="mb-4 hidden items-center gap-3 px-2 py-2 md:flex">
  <span className="rounded-xl bg-violet-600 p-2 text-white">
    <GraduationCap size={22} />
  </span>
  <span className="text-xl font-bold tracking-tight text-gray-900">Local Tutor</span>
</div>
        {links.map(({ id, label, Icon }) => (
          <button key={id} onClick={() => setPage(id)} className={`flex min-w-0 flex-1 flex-col items-center gap-1 rounded-2xl py-2 text-[11px] md:flex-none md:flex-row md:gap-3 md:px-4 md:text-base ${page === id ? 'bg-violet-600 text-white' : 'text-gray-600'}`}>
            <Icon size={20} /> {label}
          </button>
        ))}
        
      </nav>

     <div className="mx-auto flex min-h-0 w-full min-w-0 max-w-4xl flex-1 flex-col">
        {screen}
      </div>
    </main>
  )
}