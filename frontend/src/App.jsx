import { useState } from 'react'
import { House, Sparkles } from 'lucide-react'
import Upload from './Upload'
import Chat from './Chat'

const links = [
  { id: 'home', label: 'Home', Icon: House },
  { id: 'chat', label: 'Chat', Icon: Sparkles },
]

export default function App() {
  const [page, setPage] = useState('home')
  const [messages, setMessages] = useState([{ text: 'Hi! Ask me anything from your notes.' }])

  return (
    <main className="flex h-dvh flex-col bg-linear-to-br from-sky-200 via-orange-50 to-green-100 md:flex-row">
      <nav className="order-last flex justify-around bg-white p-3 md:order-first md:w-48 md:flex-col md:justify-start md:gap-2">
        {links.map(({ id, label, Icon }) => (
          <button key={id} onClick={() => setPage(id)} className={`flex items-center gap-2 rounded-full px-5 py-2 ${page === id ? 'bg-violet-600 text-white' : 'text-gray-600'}`}>
            <Icon size={20} /> {label}
          </button>
        ))}
      </nav>

      <div className="mx-auto flex min-h-0 w-full max-w-4xl flex-1 flex-col">
        {page === 'home' ? (
          <Upload onAsk={() => setPage('chat')} />
        ) : (
          <Chat messages={messages} setMessages={setMessages} />
        )}
      </div>
    </main>
  )
}