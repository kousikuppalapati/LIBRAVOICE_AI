import { lazy, Suspense, useEffect, useState, type FormEvent } from 'react'
import { ArrowRight, BookOpen, CalendarCheck, KeyRound, LogOut, Mic, MessageSquare } from 'lucide-react'
import { api, request, studentLinks, useResource } from '../service'
import { ChatAssistant } from './ChatAssistant'

const Voice = lazy(() =>
  import('./VoiceAssistantPanel').then((m) => ({ default: m.VoiceAssistantPanel })),
)

interface BookItem {
  id: number
  title: string
  author: string
  branch: string
  category: string
  total_copies: number
  available_copies: number
  shelf_location: string
}

interface ReservationItem {
  reservation_id: string
  student_id: string
  book_id: number
  book_title: string
  book_author: string
  book_branch: string
  accession_number: string | null
  shelf_location: string | null
  status: string
  requested_at: string
  cancellation_reason: string | null
}

export function StudentPortal({ path, books }: { path: string; books: BookItem[] }) {
  const [allowed, setAllowed] = useState(false)
  const [checking, setChecking] = useState(Boolean(api))
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!api) return
    let active = true
    request<{ authenticated: boolean; username: string }>('/api/auth/student/session')
      .then(() => {
        if (!active) return
        setAllowed(true)
        setChecking(false)
        if (path === '/student/login') {
          location.replace('/student/dashboard')
        }
      })
      .catch(() => {
        if (!active) return
        setAllowed(false)
        setChecking(false)
        if (path !== '/student/login') {
          location.replace('/student/login')
        }
      })
    return () => {
      active = false
    }
  }, [path])

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await request('/api/auth/student/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      })
      location.replace('/student/dashboard')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Student sign-in failed.')
    } finally {
      setBusy(false)
    }
  }

  const handleLogout = async () => {
    try {
      await request('/api/auth/student/logout', { method: 'POST' })
    } finally {
      location.replace('/student/login')
    }
  }

  if (!api) {
    return (
      <section className="service-panel">
        <KeyRound />
        <div>
          <h2>Student Demo Portal</h2>
          <p>Connect the local FastAPI backend to use the Student Demo Login and reservations.</p>
        </div>
      </section>
    )
  }

  if (checking) {
    return <p role="status">Checking student session…</p>
  }

  if (!allowed) {
    return (
      <>
        <div className="page-heading">
          <div>
            <h1>Student demo login</h1>
            <p>
              Sign in with the local demo student account to explore the catalogue,
              chat or speak with LibraVoice, and place demo book reservations.
            </p>
          </div>
        </div>

        <section className="service-panel">
          <KeyRound />
          <div>
            <h2>Demo Student Account</h2>
            <p>
              Username: <strong>student</strong> · Password: <strong>student123</strong>
            </p>
            <p>
              <small>This is a demonstration account only—no real SMS or institutional directory is connected.</small>
            </p>
            <button
              type="button"
              onClick={() => {
                setUsername('student')
                setPassword('student123')
              }}
            >
              Fill demo credentials
            </button>
          </div>
        </section>

        <form onSubmit={(e) => void handleLogin(e)}>
          <label>
            Student username
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="student"
              autoComplete="username"
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="student123"
              autoComplete="current-password"
              required
            />
          </label>
          <button type="submit" disabled={busy}>
            {busy ? 'Signing in…' : 'Sign in as Demo Student'}
          </button>
        </form>
        {error && <p role="alert">{error}</p>}
      </>
    )
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <h1>Student portal</h1>
          <p>
            Signed in as <strong>student</strong> (Demo account)
          </p>
        </div>
        <button type="button" onClick={() => void handleLogout()}>
          <LogOut size={15} /> Logout
        </button>
      </div>

      <div className="staff-workspace">
        <aside className="staff-rail">
          <nav className="staffnav" aria-label="Student portal navigation">
            {studentLinks.map(([url, label]) => (
              <a
                key={url}
                href={url}
                aria-current={path === url ? 'page' : undefined}
              >
                {label}
                <ArrowRight size={13} />
              </a>
            ))}
          </nav>
        </aside>

        <div className="staff-body">
          {path === '/student/dashboard' && <StudentOverview books={books} />}
          {path === '/student/assistant' && <StudentAssistantView />}
          {path === '/student/catalogue' && <StudentCatalogueView books={books} />}
          {path === '/student/reservations' && <StudentReservationsView />}
        </div>
      </div>
    </>
  )
}

function StudentOverview({ books }: { books: BookItem[] }) {
  const { data: reservations } = useResource<ReservationItem[]>(
    '/api/student/reservations',
    [],
  )
  const availableCopies = books.reduce((s, b) => s + b.available_copies, 0)

  return (
    <>
      <h2>Welcome, Demo Student</h2>
      <p>
        You are signed in with the <strong>student</strong> demo identity. Use the
        links below to browse real library titles, talk with LibraVoice, or track your
        demo reservations.
      </p>

      <div className="journey">
        <section>
          <BookOpen />
          <h3>Explore catalogue</h3>
          <p>
            {books.length} titles · {availableCopies} available physical copies
          </p>
          <a className="action-pill" href="/student/catalogue">
            Browse books <ArrowRight size={15} />
          </a>
        </section>

        <section>
          <Mic />
          <h3>Chat &amp; Voice AI</h3>
          <p>Ask questions or reserve books via text chat or Gemini Live voice.</p>
          <a className="action-pill" href="/student/assistant">
            Open assistant <ArrowRight size={15} />
          </a>
        </section>

        <section>
          <CalendarCheck />
          <h3>My reservations</h3>
          <p>{reservations.length} demo reservation(s) recorded in SQLite.</p>
          <a className="action-pill" href="/student/reservations">
            View reservations <ArrowRight size={15} />
          </a>
        </section>
      </div>
    </>
  )
}

function StudentAssistantView() {
  const [mode, setMode] = useState<'chat' | 'voice'>('chat')
  return (
    <>
      <h2>AI Library Assistant</h2>
      <p>
        Switch between continuous text chat and live browser voice. Both modes use the
        real library database and support demo book reservations.
      </p>
      <div className="mode-tabs" role="tablist" aria-label="Assistant mode">
        <button
          type="button"
          aria-pressed={mode === 'chat'}
          onClick={() => setMode('chat')}
        >
          <MessageSquare size={15} /> Chat mode
        </button>
        <button
          type="button"
          aria-pressed={mode === 'voice'}
          onClick={() => setMode('voice')}
        >
          <Mic size={15} /> Voice mode
        </button>
      </div>
      {mode === 'chat' ? (
        <ChatAssistant />
      ) : (
        <Suspense fallback={<p>Loading voice assistant…</p>}>
          <Voice apiBaseUrl={api} />
        </Suspense>
      )}
    </>
  )
}

function StudentCatalogueView({ books }: { books: BookItem[] }) {
  const [query, setQuery] = useState('')
  const [branch, setBranch] = useState('')
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [busyId, setBusyId] = useState<number | null>(null)

  const branches = [...new Set(books.map((b) => b.branch))].sort()
  const filtered = books.filter(
    (b) =>
      (!branch || b.branch === branch) &&
      [String(b.id), b.title, b.author, b.category, b.branch]
        .join(' ')
        .toLowerCase()
        .includes(query.toLowerCase().trim()),
  )

  const reserveBook = async (book: BookItem) => {
    setBusyId(book.id)
    setMsg('')
    setErr('')
    try {
      const res = await request<ReservationItem>('/api/student/reservations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ book_id: book.id }),
      })
      setMsg(
        `Demo reservation ${res.reservation_id} submitted (${res.status}) for "${res.book_title}".`,
      )
    } catch (e) {
      setErr(e instanceof Error ? e.message : 'Unable to reserve book.')
    } finally {
      setBusyId(null)
    }
  }

  return (
    <>
      <h2>Explore catalogue &amp; reserve</h2>
      <div className="filters">
        <input
          aria-label="Search books"
          placeholder="Search by title, author, ID, or branch…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <select
          aria-label="Branch filter"
          value={branch}
          onChange={(e) => setBranch(e.target.value)}
        >
          <option value="">All branches</option>
          {branches.map((b) => (
            <option key={b}>{b}</option>
          ))}
        </select>
      </div>
      {msg && <p role="status">{msg}</p>}
      {err && <p role="alert">{err}</p>}
      {filtered.map((b) => (
        <div className="row" key={b.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
          <div>
            <strong>{b.title}</strong> · {b.author}
            <br />
            <small>
              #{b.id} · {b.branch} · {b.available_copies} of {b.total_copies} available ·{' '}
              {b.shelf_location}
            </small>
          </div>
          <button
            type="button"
            disabled={b.available_copies === 0 || busyId === b.id}
            onClick={() => void reserveBook(b)}
          >
            {busyId === b.id
              ? 'Reserving…'
              : b.available_copies > 0
                ? 'Reserve (Demo)'
                : 'Unavailable'}
          </button>
        </div>
      ))}
    </>
  )
}

function StudentReservationsView() {
  const [refresh, setRefresh] = useState(0)
  const { data: reservations, error } = useResource<ReservationItem[]>(
    `/api/student/reservations?r=${refresh}`,
    [],
  )
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  const cancel = async (id: string) => {
    setMsg('')
    setErr('')
    try {
      await request(`/api/student/reservations/${id}/cancel`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Cancelled by demo student' }),
      })
      setMsg(`Reservation ${id} cancelled.`)
      setRefresh((n) => n + 1)
    } catch (e) {
      setErr(e instanceof Error ? e.message : 'Unable to cancel reservation.')
    }
  }

  return (
    <>
      <h2>My demo reservations</h2>
      <p>
        Demo reservations start as <strong>PENDING</strong> until approved by a librarian.
        They do not mark books as issued.
      </p>
      {error && <p role="alert">{error}</p>}
      {msg && <p role="status">{msg}</p>}
      {err && <p role="alert">{err}</p>}
      {reservations.length === 0 ? (
        <p>No demo reservations yet.</p>
      ) : (
        reservations.map((r) => (
          <div
            className="row"
            key={r.reservation_id}
            style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}
          >
            <div>
              <strong>{r.book_title}</strong> ({r.reservation_id}) ·{' '}
              <strong>{r.status}</strong>
              <br />
              <small>
                Requested {new Date(r.requested_at).toLocaleString()}
                {r.accession_number ? ` · Copy: ${r.accession_number}` : ''}
                {r.shelf_location ? ` · ${r.shelf_location}` : ''}
              </small>
            </div>
            {(r.status === 'PENDING' || r.status === 'CONFIRMED') && (
              <button type="button" onClick={() => void cancel(r.reservation_id)}>
                Cancel
              </button>
            )}
          </div>
        ))
      )}
    </>
  )
}
