import { useEffect, useRef } from 'react'
import { ArrowUpRight, AudioLines, BookOpen, Database, Headphones, Layers, Library, Mic, Search, ShieldCheck } from 'lucide-react'
import { SiteNav } from './SiteNav'
import './landing.css'

function Pipeline() {
  const pipeline = useRef<HTMLDivElement>(null)
  const left = useRef<HTMLAnchorElement>(null)
  const middle = useRef<HTMLAnchorElement>(null)
  const right = useRef<HTMLAnchorElement>(null)
  const glow = useRef<SVGPathElement>(null)
  const core = useRef<SVGPathElement>(null)
  const gradient = useRef<SVGLinearGradientElement>(null)
  const splash = useRef<HTMLSpanElement>(null)
  useEffect(() => {
    const nodes = [left.current!, middle.current!, right.current!]
    const paths = [glow.current!, core.current!]
    const measure = () => {
      const box = pipeline.current!.getBoundingClientRect()
      const coordinates = nodes.map(node => {
        const r = node.getBoundingClientRect()
        return (r.left + r.width/2 - box.left) + ',' + (r.top + r.height/2 - box.top)
      })
      paths.forEach(path => path.setAttribute('d','M'+coordinates.join(' L')))
    }
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(pipeline.current!)
    const reduced = matchMedia('(prefers-reduced-motion: reduce)')
    let frame = 0
    const start = performance.now()
    function draw(now: number) {
      const t = (now-start)%3400
      const pos = t < 800 ? t/16 : 50 + (t-1600)/16
      gradient.current!.setAttribute('x1',(pos-5)+'%')
      gradient.current!.setAttribute('x2',(pos+5)+'%')
      const visible = t<800 || (t>=1600 && t<2400)
      core.current!.style.opacity = visible?'1':'0'
      glow.current!.style.opacity = visible?'.6':'0'
      nodes[0].classList.toggle('lit',t<320)
      nodes[2].classList.toggle('lit',t>2080 && t<2400)
      splash.current!.classList.toggle('burst',t>=800 && t<1600)
      frame = requestAnimationFrame(draw)
    }
    function animate() {
      cancelAnimationFrame(frame)
      if (!reduced.matches) frame=requestAnimationFrame(draw)
    }
    animate()
    reduced.addEventListener('change',animate)
    return () => { observer.disconnect(); cancelAnimationFrame(frame); reduced.removeEventListener('change',animate) }
  },[])
  return <div className="lv-pipeline" ref={pipeline}>
    <svg className="lv-beam" aria-hidden="true"><defs><filter id="lv-glow"><feGaussianBlur stdDeviation="2"/><feComposite in="SourceGraphic" operator="over"/></filter><linearGradient id="lv-beam" ref={gradient} gradientUnits="userSpaceOnUse" y1="0%" y2="0%">{[['0%','#b04090',0],['20%','#b04090',.8],['50%','#fff',1],['80%','#c8a0e0',.8],['100%','#c8a0e0',0]].map(([offset,color,opacity])=><stop key={offset} offset={offset} stopColor={String(color)} stopOpacity={opacity}/>)}</linearGradient></defs><g stroke="url(#lv-beam)" fill="none"><path ref={glow} strokeWidth="2" filter="url(#lv-glow)"/><path ref={core} strokeWidth=".8"/></g></svg>
    <a ref={left} href="/catalogue" aria-label="Search catalogue" className="lv-node"><Layers/></a><i/>
    <div className="lv-center"><span ref={splash}/><a ref={middle} href="/assistant" className="lv-node lv-main-node" aria-label="Meet the AI librarian"><AudioLines/></a></div><i/>
    <a ref={right} href="/how-it-works" aria-label="Learn how library lookups work" className="lv-node"><ShieldCheck/></a>
  </div>
}

interface LandingProps { titles:number; copies:number; branches:number; snapshot:boolean; error:string }
export default function Landing({titles,copies,branches,snapshot,error}:LandingProps) {
  return <div className="lv-home"><SiteNav/>
    <section className="lv-card" aria-labelledby="lv-title"><div className="lv-grid"/><Pipeline/><div className="lv-content"><h1 id="lv-title">Your library,<strong>one conversation away.</strong></h1><p>Find a textbook, check available copies, and discover the exact shelf. Start with a title or a question.</p><a className="lv-cta" href="/catalogue">Explore the catalogue <ArrowUpRight size={16}/></a></div></section>
    <div className="lv-index" aria-label="Library catalogue totals"><span><Library/>{titles} titles</span><span><BookOpen/>{copies} copies</span><a href="/collections"><Layers/>{branches} branches</a><a href="/assistant"><Mic/> Voice librarian</a><a href="/help"><Headphones/> Library help</a></div>
    <section className="lv-explore"><a className="lv-demo-link" href="/demo">Explore the voice operations demo <ArrowUpRight size={16}/></a><div><span className="lv-kicker">Library services</span><h2>Where would you like to start?</h2><p>{error || (snapshot?'Published catalogue snapshot · Live inventory is awaiting connection.':'Inventory comes from the library database.')}</p></div><div className="lv-services">{[[Search,'Find a title','Search by subject, branch or author.','/catalogue'],[Database,'Find your collection','Browse the eight academic branches.','/collections'],[AudioLines,'Ask the librarian','Explore the voice and text assistant.','/assistant']].map(([Icon,title,caption,url])=>{const Symbol=Icon as typeof Search;return <a key={String(url)} href={String(url)}><Symbol/><h3>{String(title)}</h3><p>{String(caption)}</p><ArrowUpRight size={18}/></a>})}</div></section></div>
}
