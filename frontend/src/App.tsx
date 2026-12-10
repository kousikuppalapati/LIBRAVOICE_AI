import { lazy, Suspense, useEffect, useState } from 'react'
import { AudioLines, ArrowUpRight, BookOpen, KeyRound, MapPin, MessageSquare, Mic, Moon, Sun, Search } from 'lucide-react'
import { DemoOperations } from './components/Operations'
import { SiteNav } from './components/SiteNav'
import { StaffNavigation } from './components/StaffNavigation'
import { AssistantArtwork, Guide } from './components/Guide'
import { ChatAssistant } from './components/ChatAssistant'
import { StudentPortal } from './components/StudentPortal'
import Landing from './components/Landing'
import snapshot from './catalogue.json'
import './library.css'

const Voice = lazy(() => import('./components/VoiceAssistantPanel').then(m => ({ default: m.VoiceAssistantPanel })))
const Analytics = lazy(() => import('./components/AnalyticsDashboard').then(m => ({ default: m.AnalyticsDashboard })))
import { api, request, useResource, staffLinks } from './service'
import { Staff } from './components/Staff'
const path = window.location.pathname.replace(/\/$/, '') || '/'
type Book = Omit<typeof snapshot[number], 'copies'> & { copies?: typeof snapshot[number]['copies'] }
const branches = [...new Set(snapshot.map(book => book.branch))].sort()
const branchNames = Object.fromEntries(snapshot.map(book => [book.branch, book.copies[0]?.department || book.branch]))
const branchColors:Record<string,string>={AIML:'#724b7c',IT:'#38626e',DS:'#485478',CIVIL:'#8a614d',MECH:'#826346',EEE:'#53705b',MBA:'#6d4d60',ECE:'#415682'}
function Cover({book}:{book:Book}){
  return <div className="book-cover" aria-hidden="true" style={{backgroundColor:branchColors[book.branch]||'#455364'}}><span>{book.branch}</span><div className="cover-lines"/><b>{book.category}</b></div>
}
function CopyLocation({text}:{text:string}){
  const [message,feedback]=useState('')
  return <><button onClick={async()=>{try{await navigator.clipboard.writeText(text);feedback('Copied to clipboard.')}catch{feedback(text)}}}><MapPin size={15}/> Copy shelf location</button><span role="status">{message}</span></>
}

function Catalogue({ books }: {books: Book[]}) {
  const [query, search] = useState(new URLSearchParams(location.search).get('q')||'')
  const [branch, selectBranch] = useState(new URLSearchParams(location.search).get('branch') || '')
  const [available, availability] = useState(false)
  const [order, sort] = useState('title')
  const [author, setAuthor] = useState(''),[category,setCategory]=useState(''),[layout,view]=useState('grid')
  const [page, paginate] = useState(0)
  const [recentIds] = useState<number[]>(() => {
    try {
      const ids = JSON.parse(localStorage.getItem('lv-recent') || '[]')
      return Array.isArray(ids) ? ids.filter(Number.isInteger).slice(0,5) : []
    } catch { return [] }
  })
  const recent = recentIds.map(id=>books.find(b=>b.id===id)).filter((b): b is Book=>Boolean(b))
  const filtered = books.filter(b => (!branch || b.branch === branch) && (!author || b.author===author) && (!category || b.category===category) && (!available || b.available_copies > 0) &&
    [String(b.id),b.title,b.author,b.category,b.branch].join(' ').toLowerCase().includes(query.toLowerCase().trim()))
    .sort((a,b) => order === 'author' ? a.author.localeCompare(b.author) : order === 'department' ? a.branch.localeCompare(b.branch) || a.title.localeCompare(b.title) : order === 'available' ? b.available_copies - a.available_copies || a.title.localeCompare(b.title) : a.title.localeCompare(b.title))
  return <><div className="page-heading"><h1>The catalogue</h1><p>Search textbooks across the academic branches and locate a physical copy.</p></div><div className="filters"><label className="catalogue-search"><Search size={20}/><input aria-label="Search catalogue" placeholder="Search title, author, book ID, or subject" value={query} onChange={e=>{search(e.target.value);paginate(0)}}/></label>
    <select aria-label="Branch" value={branch} onChange={e=>{selectBranch(e.target.value);paginate(0)}}><option value="">All branches</option>{branches.map(b=><option key={b}>{b}</option>)}</select>
    <select aria-label="Sort by" value={order} onChange={e=>{sort(e.target.value);paginate(0)}}><option value="title">Title A–Z</option><option value="author">Author A–Z</option><option value="department">Department / Branch</option><option value="available">Available copies</option></select>
    <select aria-label="Author" value={author} onChange={e=>{setAuthor(e.target.value);paginate(0)}}><option value="">All authors</option>{[...new Set(books.map(b=>b.author))].sort().map(a=><option key={a}>{a}</option>)}</select>
    <select aria-label="Subject" value={category} onChange={e=>{setCategory(e.target.value);paginate(0)}}><option value="">All subjects</option>{[...new Set(books.map(b=>b.category))].sort().map(a=><option key={a}>{a}</option>)}</select>
    <button onClick={()=>view(layout==='grid'?'list':'grid')}>{layout==='grid'?'List view':'Grid view'}</button><label><input type="checkbox" checked={available} onChange={e=>{availability(e.target.checked);paginate(0)}}/> Available</label></div>
    <p role="status">{filtered.length} matching titles</p><div className={"shelves catalogue-"+layout}>{filtered.slice(page*12,page*12+12).map(b=><a key={b.id} href={'/catalogue/'+b.id}><Cover book={b}/><small>{b.branch} · {b.category}</small><h2>{b.title}</h2><p>{b.author}</p><strong>{b.available_copies} of {b.total_copies} available</strong></a>)}</div>
    <div className="pager"><button disabled={!page} onClick={()=>paginate(page-1)}>Previous</button><span>{page+1} / {Math.max(1,Math.ceil(filtered.length/12))}</span><button disabled={(page+1)*12>=filtered.length} onClick={()=>paginate(page+1)}>Next</button></div>{recent.length>0&&<><h2>Recently viewed</h2><div className="related">{recent.map(b=><a key={b.id} href={'/catalogue/'+b.id}>{b.title}<ArrowUpRight size={16}/></a>)}</div></>}</>
}

function Details({id,books}:{id:number;books:Book[]}) {
  const {data:b,error}=useResource<Book|undefined>('/api/books/'+id,api?undefined:snapshot.find(book=>book.id===id))
  useEffect(()=>{if(b){try{const recent=JSON.parse(localStorage.getItem('lv-recent')||'[]');localStorage.setItem('lv-recent',JSON.stringify([b.id,...(Array.isArray(recent)?recent:[]).filter(n=>n!==b.id)].slice(0,5)))}catch{/* Storage is optional. */}}},[b])
  if(!b)return <p role="status">{error||(api?'Loading title…':'Title not found.')}</p>
  const related=books.filter(book=>book.id!==id&&book.branch===b.branch).sort((x,y)=>Number(y.category===b.category)-Number(x.category===b.category)).slice(0,3)
  return <><a href="/catalogue">← Catalogue</a><div className="book-profile"><Cover book={b}/><div><small>{b.branch} · {b.category}</small><h1>{b.title}</h1><p>{b.author}</p><p>{b.description}</p><div className="route-actions"><a href={'/assistant?title='+encodeURIComponent(b.title)}><AudioLines size={16}/> Ask about this book</a>{b.available_copies>0&&<CopyLocation text={b.shelf_location}/>}</div></div></div><h2>Physical copies</h2><p>{b.available_copies} available · {b.issued_copies} issued · {b.reserved_copies} reserved</p><div className="copy-list">{b.copies?.map(c=><div className="copy-row" key={c.copy_id}><strong>{c.accession_number}</strong><span>{c.floor} · {c.shelf_number} · {c.rack_number}</span><small>{c.availability_status}</small></div>)}</div>
  {related.length>0&&<><h2>Related titles</h2><div className="related">{related.map(book=><a key={book.id} href={'/catalogue/'+book.id}>{book.title}<ArrowUpRight size={16}/></a>)}</div></>}</>
}

function PublishedVoice() {
  const host = 'https://libravoice-api.onrender.com'
  const [state, setState] = useState<'checking'|'ready'|'missing'|'unreachable'>('checking')
  const [attempt, retry] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 75000)
    let mounted = true
    fetch(host + '/health', {signal:controller.signal}).then(async response => {
      if (!response.ok) throw new Error()
      const health = await response.json()
      if (mounted) setState(health.voice_enabled || health.gemini?.configured ? 'ready' : 'missing')
    }).catch(() => { if (mounted) setState('unreachable') })
    return () => { mounted = false; clearTimeout(timeout); controller.abort() }
  }, [attempt])
  return <><p>Voice searches the published library catalogue. Availability can change after publication. Starting a call sends your microphone audio to Gemini for processing and transcription.</p>{state==='ready' ? <Voice apiBaseUrl={host}/> : <section className="service-panel"><AudioLines/><div><h2>Talk to LibraVoice</h2><p role="status">{state==='checking'?'Connecting to the voice service…':state==='missing'?'The library has not yet connected its Gemini voice credential.':'The voice service could not be reached.'}</p><div className="route-actions">{state!=='checking'&&<button onClick={()=>{setState('checking');retry(n=>n+1)}}>Check again</button>}<a href="/catalogue">Browse the catalogue</a></div></div></section>}</>
}

function Assistant() {
  const selected=new URLSearchParams(location.search).get('title')
  const [mode,setMode]=useState<'chat'|'voice'>('chat')
  return <><div className="assistant-stage"><div><h1>Ask the librarian</h1><p>Ask about a title, its availability, or where to find it.</p>{selected&&<p className="selected-title">{selected}</p>}<a href="/how-it-works">How voice assistance works →</a></div><AssistantArtwork/></div>{api ? <><div className="mode-tabs" role="tablist" aria-label="Assistant mode"><button type="button" aria-pressed={mode==='chat'} onClick={()=>setMode('chat')}><MessageSquare size={15}/> Chat mode</button><button type="button" aria-pressed={mode==='voice'} onClick={()=>setMode('voice')}><Mic size={15}/> Voice mode</button></div>{mode==='chat' ? <ChatAssistant initialPrompt={selected?'Where can I find '+selected+'?':''}/> : <Voice apiBaseUrl={api}/>}</> : <PublishedVoice/>}</>
}

function Admin({ books }: { books: Book[] }) {
  const [allowed,authorize]=useState(false),[checking,setChecking]=useState(Boolean(api)),[password,setPassword]=useState(''),[busy,setBusy]=useState(false),[error,report]=useState('')
  const {data:pendingRes}=useResource<{reservation_id:string}[]>(allowed ? '/api/admin/reservations?status=PENDING' : '/api/books?limit=0',[])
  useEffect(()=>{
    if (!api) return
    let active=true
    request('/api/auth/session')
      .then(()=>{if(active){authorize(true);setChecking(false)}})
      .catch(()=>{if(active){authorize(false);setChecking(false);if(path!=='/admin/login') location.replace('/admin/login')}})
    return ()=>{active=false}
  },[])
  const totalCopies=books.reduce((s,b)=>s+b.total_copies,0)
  const availableCopies=books.reduce((s,b)=>s+b.available_copies,0)
  return <><h1>Library administration</h1>{!api ? <section className="service-panel"><KeyRound/><div><h2>Staff workspace</h2><p>Production sign-in opens when the library database is connected. Explore the separate operations demo using fictional calls.</p><a className="action-pill" href="/demo">Open operations demo <ArrowUpRight size={16}/></a></div></section> : checking ? <p role="status">Verifying administrator session…</p> : allowed ? <><button onClick={async()=>{try {await request('/api/auth/logout',{method:'POST'});location.replace('/admin/login')} catch(e){report((e as Error).message)}}}>Sign out</button><div className="staff-workspace"><StaffNavigation path={path}/><div className="staff-body">{path==='/admin/overview'&&<div className="journey" style={{marginTop:0}}><section><h3>Catalogue</h3><p>{books.length} unique titles</p></section><section><h3>Physical inventory</h3><p>{availableCopies} available / {totalCopies} total copies</p></section><section><h3>Pending reservations</h3><p>{Array.isArray(pendingRes)?pendingRes.length:0} awaiting review</p></section></div>}{['/admin/login','/admin/overview','/admin/analytics'].includes(path) ? <Analytics apiBaseUrl={api}/> : <Staff path={path}/>}</div></div></> :
    <form onSubmit={async e=>{e.preventDefault();if(busy)return;setBusy(true);report('');try {await request('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password})});location.replace('/admin/overview')}catch(e){report((e as Error).message)}finally{setBusy(false)}}}><label>Administrator password<input autoComplete="current-password" type="password" value={password} required onChange={e=>setPassword(e.target.value)}/></label><button disabled={busy}>{busy?'Signing in…':'Sign in'}</button></form>}<p role="alert">{error}</p></>
}

export default function App() {
  const {data:books,error} = useResource<Book[]>('/api/books',api ? [] : snapshot)
  const [dark,theme]=useState(()=>localStorage.getItem('theme')!=='light')
  useEffect(()=>{document.documentElement.dataset.theme=dark?'dark':'light';localStorage.setItem('theme',dark?'dark':'light')},[dark])
  let content
  if(path==='/') return <Landing titles={books.length} copies={books.reduce((sum,b)=>sum+b.total_copies,0)} branches={new Set(books.map(b=>b.branch)).size} snapshot={!api} error={error}/>
  if(path==='/demo') content=<DemoOperations/>
  else if(path==='/catalogue') content=<Catalogue books={books}/>
  else if(/^\/catalogue\/\d+$/.test(path)) content=<Details books={books} id={Number(path.split('/')[2])}/>
  else if(path==='/collections') content=<><h1>Branch collections</h1><div className="collection-grid">{branches.map(b=><a href={'/catalogue?branch='+b} key={b} style={{borderTopColor:branchColors[b]}}><span className="collection-code">{b}</span><h2>{branchNames[b]}</h2><p>{books.filter(book=>book.branch===b).length} titles <ArrowUpRight size={16}/></p></a>)}</div></>
  else if(path==='/assistant') content=<Assistant/>
  else if(path.startsWith('/student/')) content=<StudentPortal path={path} books={books}/>
  else if(path==='/admin/login' || staffLinks.some(([url])=>path===url) || /^\/admin\/calls\/[^/]+$/.test(path)) content=<Admin books={books}/>
  else if(['/how-it-works','/about','/help'].includes(path)) content=<Guide page={path}/>
  else content=<><h1>Page not found</h1><a href="/">Return to the library</a></>
  return <div className="lv-app"><SiteNav/><main className={path.startsWith('/admin')?'workspace-page':''}>
    <div className="page-meta"><a href="/">Library</a><span>/</span><span>{path.split('/')[1].replaceAll('-',' ')}</span><button className="theme-button" aria-label={dark?'Use light theme':'Use dark theme'} onClick={()=>theme(!dark)}>{dark?<Sun size={15}/>:<Moon size={15}/>}</button></div>
    {(!api&&(path.startsWith('/catalogue')||path==='/collections'))&&<p className="snapshot-note">Published catalogue snapshot · Confirm availability with the library desk.</p>}{error&&<p role="alert">{error}</p>}
    <Suspense fallback={<p>Loading…</p>}>{content}</Suspense></main><footer><a href="/"><BookOpen size={17}/> LibraVoice</a><a href="/about">About</a><a href="/help">Help</a><a href="/how-it-works">How it works</a><a href="/demo">Operations demo</a></footer></div>
}
