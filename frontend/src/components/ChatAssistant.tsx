import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Send, Trash2 } from 'lucide-react'
import { request } from '../service'

interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  text: string
}

const SUGGESTED_QUESTIONS = [
  'Which books are available in AIML?',
  'Find Python books',
  'Where is Operating System Concepts located?',
  'How many copies of Digital Design are available?',
  'Can you reserve Python for Data Analysis?',
]

export function ChatAssistant({ initialPrompt = '' }: { initialPrompt?: string }) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState(initialPrompt)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const feedRef = useRef<HTMLDivElement>(null)
  const nextId = useRef(1)

  useEffect(() => {
    if (feedRef.current) {
      feedRef.current.scrollTop = feedRef.current.scrollHeight
    }
  }, [messages, busy])

  const sendMessage = async (textToSend?: string) => {
    const trimmed = (textToSend ?? input).trim()
    if (!trimmed || busy) return
    setError('')
    const userMsg: ChatMessage = {
      id: nextId.current++,
      role: 'user',
      text: trimmed,
    }
    const historyPayload = messages.slice(-8).map((m) => ({
      role: m.role,
      text: m.text,
    }))
    setMessages((prev) => [...prev, userMsg])
    if (!textToSend) setInput('')
    setBusy(true)

    try {
      const result = await request<{ response: string }>('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: trimmed, history: historyPayload }),
      })
      setMessages((prev) => [
        ...prev,
        { id: nextId.current++, role: 'assistant', text: result.response },
      ])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to reach LibraVoice.')
    } finally {
      setBusy(false)
    }
  }

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    void sendMessage()
  }

  return (
    <section className="chat-box" aria-label="Chat with LibraVoice">
      <div className="chat-head">
        <div>
          <h3>Chat with LibraVoice</h3>
          <small>Grounded in the live library database · Demo reservations supported</small>
        </div>
        {messages.length > 0 && (
          <button
            type="button"
            onClick={() => {
              setMessages([])
              setError('')
            }}
          >
            <Trash2 size={14} /> Clear conversation
          </button>
        )}
      </div>

      <div className="prompts" aria-label="Suggested questions">
        {SUGGESTED_QUESTIONS.map((q) => (
          <button
            type="button"
            key={q}
            disabled={busy}
            onClick={() => void sendMessage(q)}
          >
            {q}
          </button>
        ))}
      </div>

      <div className="chat-feed" ref={feedRef}>
        {messages.length === 0 ? (
          <p>
            Ask about books, branches, shelf locations, available copy counts, or
            request a demo book reservation.
          </p>
        ) : (
          messages.map((m) => (
            <div
              key={m.id}
              className={`chat-msg ${m.role === 'user' ? 'chat-user' : 'chat-assistant'}`}
            >
              <small>{m.role === 'user' ? 'You' : 'LibraVoice'}</small>
              {m.text}
            </div>
          ))
        )}
        {busy && (
          <div className="chat-msg chat-assistant" role="status">
            <small>LibraVoice</small>
            Checking library records…
          </div>
        )}
      </div>

      {error && (
        <p role="alert" style={{ color: '#e57373' }}>
          {error}
        </p>
      )}

      <form className="chat-form" onSubmit={handleSubmit}>
        <input
          aria-label="Your message"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about a book, branch, availability, or reservation…"
          maxLength={2000}
          disabled={busy}
        />
        <button type="submit" disabled={busy || !input.trim()}>
          <Send size={15} /> {busy ? 'Sending…' : 'Send'}
        </button>
      </form>
    </section>
  )
}
