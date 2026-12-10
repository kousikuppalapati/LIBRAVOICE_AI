import { useEffect, useRef, useState } from 'react'
import { AudioLines } from 'lucide-react'

export function SiteNav(){
  const [open,setOpen]=useState(false)
  const toggle=useRef<HTMLButtonElement>(null)
  useEffect(()=>{
    if(!open) return
    const prior=document.body.style.overflow
    document.body.style.overflow='hidden'
    const close=(e:KeyboardEvent)=>{if(e.key==='Escape'){setOpen(false);toggle.current?.focus()}}
    const desktop=matchMedia('(min-width:769px)')
    const resize=()=>{if(desktop.matches)setOpen(false)}
    desktop.addEventListener('change',resize);window.addEventListener('keydown',close)
    return ()=>{document.body.style.overflow=prior;window.removeEventListener('keydown',close);desktop.removeEventListener('change',resize)}
  },[open])
  return <nav aria-label="Main" className="lv-top"><a className="lv-logo" href="/"><AudioLines/> LibraVoice</a><button ref={toggle} className={'lv-toggle '+(open?'active':'')} aria-label={open?'Close menu':'Open menu'} aria-expanded={open} aria-controls="landing-menu" onClick={()=>setOpen(!open)}><span/><span/></button><div id="landing-menu" className={'lv-menu '+(open?'open':'')}><div className="lv-links"><a aria-current={location.pathname.startsWith("/catalogue")?"page":undefined} href="/catalogue">Catalogue</a><a aria-current={location.pathname==="/collections"?"page":undefined} href="/collections">Collections</a><a href="/how-it-works">How it works</a></div><div className="lv-actions"><a href="/student/login">Student login</a><a href="/admin/login">Staff sign-in</a><a href="/assistant">Open assistant</a></div></div></nav>
}
