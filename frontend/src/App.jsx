import { useState, useEffect } from 'react'
import { House, BookOpen, ListChecks, MessageCircle, ChartColumn, CalendarDays, GraduationCap, LogOut } from 'lucide-react'
import Login from './Login'
import Upload from './Upload'
import Chat from './Chat'
import Syllabus from './Syllabus'
import Practice from './Practice'
import Progress from './Progress'
import Revision from './Revision'
import { getChats, getMe, logOut } from './api'

const links = [
  { id: 'home', label: 'Home', Icon: House },
  { id: 'syllabus', label: 'Syllabus', Icon: BookOpen },
  { id: 'practice', label: 'Practice', Icon: ListChecks },
  { id: 'chat', label: 'Chat', Icon: MessageCircle },
  { id: 'progress', label: 'Progress', Icon: ChartColumn },
  { id: 'revision', label: 'Revision', Icon: CalendarDays },
]

export default function App() {
  const [user, setUser] = useState(undefined) // undefined: not known yet, null: logged out

  useEffect(() => {
    getMe().then(setUser).catch(() => setUser(null))
    const forget = () => setUser(null)
    window.addEventListener('logged-out', forget)
    return () => window.removeEventListener('logged-out', forget)
  }, [])

  if (user === undefined) return null
  if (!user) return <Login onDone={setUser} />
  // key: another user starts with an empty app
  return <Tutor key={user.id} user={user} onLogOut={() => logOut().catch(() => {}).then(() => setUser(null))} />
}

function Tutor({ user, onLogOut }) {
  const [page, setPage] = useState('home')
  const [topicId, setTopicId] = useState(null) // null means the next prepared question
  const [chats, setChats] = useState([])
  const [chatId, setChatId] = useState(null) // null means a new chat, saved on its first question
  const [chatError, setChatError] = useState('')

  useEffect(() => {
    getChats()
      .then((saved) => {
        setChats(saved)
        setChatId(saved.at(-1)?.id ?? null)
      })
      .catch((error) => setChatError(error.message))
  }, [])

  // Change the messages of one chat, adding the chat if it is new
  function setMessages(id, change) {
    setChats((all) => {
      const list = all.some((c) => c.id === id) ? all : [...all, { id, messages: [] }]
      return list.map((c) => (c.id === id ? { ...c, messages: change(c.messages) } : c))
    })
  }

  function open(id) {
    setTopicId(null)
    setPage(id)
  }

  function practise(id) {
    setTopicId(id)
    setPage('practice')
  }

  let screen = <Upload user={user} onGo={open} onLogOut={onLogOut} />
  if (page === 'chat') screen = <Chat chats={chats} chatId={chatId} loadError={chatError} setMessages={setMessages} onOpen={setChatId} />
  if (page === 'syllabus') screen = <Syllabus onPick={practise} onGo={open} />
  if (page === 'practice') screen = <Practice key={topicId} topicId={topicId} onGo={open} />
  if (page === 'progress') screen = <Progress onPractise={practise} />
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
          <button key={id} onClick={() => open(id)} className={`flex min-w-0 flex-1 flex-col items-center gap-1 rounded-2xl py-2 text-[11px] md:flex-none md:flex-row md:gap-3 md:px-4 md:text-base ${page === id ? 'bg-violet-600 text-white' : 'text-gray-600'}`}>
            <Icon size={20} /> {label}
          </button>
        ))}
        <button onClick={onLogOut} className="hidden items-center gap-3 rounded-2xl px-4 py-2 text-gray-600 hover:bg-violet-50 hover:text-violet-700 md:mt-auto md:flex">
          <LogOut size={20} /> Log out
        </button>
      </nav>

      <div className="mx-auto flex min-h-0 w-full min-w-0 max-w-4xl flex-1 flex-col">
        {screen}
      </div>
    </main>
  )
}
