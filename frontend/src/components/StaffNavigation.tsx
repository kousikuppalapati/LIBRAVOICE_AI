import { useEffect, useRef, useState } from 'react'
import { ArrowRight, Command, Menu, Search, X } from 'lucide-react'
import { staffLinks } from '../service'

export function StaffNavigation({path}:{path:string}) {
  const [collapsed,toggle]=useState(()=>localStorage.getItem('staff-navigation')==='compact')
  const [query,setQuery]=useState('')
  const dialog=useRef<HTMLDialogElement>(null)
  const results=staffLinks.filter(([,label])=>label.toLowerCase().includes(query.trim().toLowerCase()))
  function open(){setQuery(''); dialog.current?.showModal()}
  useEffect(()=>{
    const shortcut=(event:KeyboardEvent)=>{
      if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'){event.preventDefault();open()}
    }
    window.addEventListener('keydown',shortcut)
    return ()=>window.removeEventListener('keydown',shortcut)
  },[])
  return <aside className="staff-rail"><button aria-expanded={!collapsed} onClick={()=>{toggle(!collapsed);localStorage.setItem('staff-navigation',collapsed?'expanded':'compact')}}><Menu size={15}/> Workspace</button>
    <button onClick={open}><Command size={15}/> Find a page <kbd>⌘ K</kbd></button>
    {!collapsed&&<nav className="staffnav" aria-label="Staff workspace">{staffLinks.map(([url,title])=><a key={url} href={url} aria-current={path===url?'page':undefined}>{title}<ArrowRight size={13}/></a>)}</nav>}
    <dialog className="command-dialog" aria-label="Search staff pages" ref={dialog}><div className="command-title"><Search size={18}/><input autoFocus value={query} onChange={e=>setQuery(e.target.value)} aria-label="Find a staff page" placeholder="Find a staff page…" onKeyDown={e=>{if(e.key==='Enter'&&results[0])location.assign(results[0][0])}}/><button aria-label="Close command menu" onClick={()=>dialog.current?.close()}><X size={16}/></button></div>{results.map(([url,title])=><a key={url} href={url}>{title}<ArrowRight size={14}/></a>)}{!results.length&&<p>No matching pages.</p>}</dialog></aside>
}
