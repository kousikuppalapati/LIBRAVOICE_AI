import { useEffect, useRef, useState } from 'react'
import { Activity, AudioLines, Database, Headphones, Radio, Timer, Volume2 } from 'lucide-react'
import { api } from '../service'
import './operations.css'

export type CallEvent={event_id:string;type:string;call_id:string;speaker?:string;message:string;timestamp:string;sequence:number;elapsed_ms?:number;utterance_id?:string}
type DemoCall={id:string;started:string;title:string;author:string;subject:string;branch:string;status:string;language:string;duration:number;available:number;latency:number|null}
type Report={mode:string;through:string;calls:DemoCall[]}
const localTime=(value:string)=>new Date(value).toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour:'2-digit',minute:'2-digit',second:'2-digit'})
const duration=(n:number)=>Math.floor(n/60)+'m '+n%60+'s'
const eventNames:Record<string,string>={'agent.listening':'Listening','call.started':'Incoming call','call.connected':'Gemini connected','call.ended':'Call ended','call.failed':'Call failed','tool.started':'Catalogue lookup','tool.completed':'Lookup completed','agent.speaking':'Speaking','agent.interrupted':'Interrupted','audio.first_sent':'First audio sent'}
function Transcript({events}:{events:CallEvent[]}) {
  const [follow,setFollow]=useState(true)
  const panel=useRef<HTMLDivElement>(null)
  useEffect(()=>{if(follow && panel.current)panel.current.scrollTop=panel.current.scrollHeight},[events,follow])
  const latest=new Map(events.filter(e=>e.utterance_id).map(e=>[e.utterance_id,e.event_id]))
  const visible=events.filter(e=>!e.utterance_id || latest.get(e.utterance_id)===e.event_id)
  return <section className="op-panel"><div className="op-title"><h3>Conversation</h3><label><input type="checkbox" checked={follow} onChange={e=>setFollow(e.target.checked)}/> Auto-scroll</label></div><div className="op-feed" ref={panel}>{visible.map(e=><div className={'op-line '+(e.speaker?'spoken':'')} key={e.event_id}><time>{localTime(e.timestamp)}</time><div><b>{e.speaker||eventNames[e.type]||e.type}{e.type==='transcript.partial'?' · transcribing…':''}</b><p>{e.message}{e.elapsed_ms!=null?' · '+e.elapsed_ms+' ms':''}</p></div></div>)}{!events.length&&<p className="op-empty">Transcripts and library lookups appear here when a call begins.</p>}</div></section>
}
export function CommandCentre(){
  const [events,update]=useState<CallEvent[]>([]),[active,setActive]=useState<Record<string,CallEvent>>({}),[connection,report]=useState('Connecting'),[chosen,choose]=useState(''),[now,tick]=useState(()=>Date.now())
  useEffect(()=>{
    let mounted=true, timer=0, retries=0, socket:WebSocket
    const clock=window.setInterval(()=>tick(Date.now()),1000)
    function connect(){
      const url=new URL('/ws/transcripts',api);url.protocol=url.protocol==='https:'?'wss:':'ws:'
      socket=new WebSocket(url)
      socket.onopen=()=>{retries=0;report('Connected')}
      socket.onmessage=({data})=>{
        if(!mounted)return
        const msg=JSON.parse(data)
        if(msg.type==='sync'){update(msg.events);setActive(Object.fromEntries((msg.active||[]).map((e:CallEvent)=>[e.call_id,e])));return}
        if(!msg.call_id)return
        update(old=>old.some(e=>e.event_id===msg.event_id)?old:[...old,msg].slice(-250))
        if(msg.type==='call.started')setActive(old=>({...old,[msg.call_id]:msg}))
        if(['call.ended','call.failed'].includes(msg.type))setActive(old=>Object.fromEntries(Object.entries(old).filter(([id])=>id!==msg.call_id)))
      }
      socket.onclose=()=>{if(mounted){report('Reconnecting');timer=window.setTimeout(connect,Math.min(30000,1000*2**retries++))}}
    }
    connect();return()=>{mounted=false;clearInterval(clock);clearTimeout(timer);socket.close()}
  },[])
  const calls=[...new Set([...Object.keys(active),...events.map(e=>e.call_id).reverse()])]
  const selected=calls.includes(chosen)?chosen:calls[0]
  const selectedEvents=events.filter(e=>e.call_id===selected)
  return <div className="ops"><div className="op-heading"><div><span className="op-label">EXOTEL / LIVE DATA</span><h2>Call command centre</h2></div><span className="op-status"><Radio size={15}/>{connection}</span></div>
  <div className="op-metrics"><Metric icon={Headphones} label="Active calls" value={String(Object.keys(active).length)}/><Metric icon={AudioLines} label="Selected call duration" value={active[selected]?duration(Math.max(0,Math.floor((now-Date.parse(active[selected].timestamp))/1000))):'—'}/><Metric icon={Database} label="Observed tool lookups" value={String(selectedEvents.filter(e=>e.type==='tool.completed').length)}/></div>
  <div className="op-columns"><section className="op-panel"><div className="op-title"><h3>Calls</h3></div>{calls.map(id=><button key={id} aria-pressed={selected===id} className="op-call" onClick={()=>choose(id)}>{id}<small>{active[id]?'Active telephone call':'Recent telephone call'}</small></button>)}{!calls.length&&<p className="op-empty">Waiting for call events.</p>}</section><Transcript events={selectedEvents}/></div></div>
}
function Metric({icon:Icon,label,value}:{icon:typeof Radio;label:string;value:string}){
  return <div className="op-metric"><Icon size={17}/><small>{label}</small><strong>{value}</strong></div>
}
function demoScript(call:DemoCall){
  return [['call.started','','Incoming simulated telephone call.'],['agent.speaking','','Transcription disclosure delivered.'],['transcript.final','CALLER','Is '+call.title+' available?'],['tool.started','','get_book_availability'],['tool.completed','','Inventory lookup completed.'],['transcript.final','LIBRAVOICE',call.title+' by '+call.author+' has '+call.available+' available copies in this demonstration.'],['call.ended','','Demonstration completed.']]
}
export function DemoOperations(){
  const [report,load]=useState<Report|null>(null),[error,fail]=useState(''),[range,filter]=useState(30),[selected,choose]=useState(''),[step,play]=useState(-1)
  useEffect(()=>{const c=new AbortController();fetch('/demo-report.json',{signal:c.signal}).then(r=>{if(!r.ok)throw Error('Unable to load the demonstration.');return r.json()}).then(load).catch(e=>{if(!c.signal.aborted)fail(e.message)});return()=>c.abort()},[])
  useEffect(()=>{if(step>=0&&step<7){const timer=setTimeout(()=>play(step+1),850);return()=>clearTimeout(timer)}},[step])
  if(!report)return <p role="status">{error||'Loading demonstration…'}</p>
  const cutoff=Date.parse(report.through+'T00:00:00Z')-(range-1)*86400000
  const calls=report.calls.filter(c=>Date.parse(c.started)>=cutoff)
  const current=calls.find(c=>c.id===selected)||calls.find(c=>c.status==='COMPLETED')||calls[0]
  const minutes=Math.round(calls.reduce((s,c)=>s+c.duration,0)/60)
  const days=new Map<string,number>();for(const c of [...calls].reverse()){const day=c.started.slice(0,10);days.set(day,(days.get(day)||0)+1)}
  const values=[...days.entries()],max=Math.max(...values.map(d=>d[1]))
  const events=demoScript(current).slice(0,Math.max(step,0)).map(([type,speaker,message],i)=>({type,speaker,message,call_id:current.id,event_id:String(i),sequence:i,timestamp:new Date(Date.parse(current.started)+i*3000).toISOString()}))
  return <div className="ops"><div className="op-heading"><div><span className="op-label">DEMO DATA / SYNTHETIC</span><h2>Voice operations</h2><p>Fictional calls from a separate demonstration database.</p></div><label>Period <select value={range} onChange={e=>{filter(Number(e.target.value));play(-1)}}><option value={7}>7 days</option><option value={30}>30 days</option></select></label></div>
  <div className="op-metrics"><Metric icon={Headphones} label="Demo calls" value={String(calls.length)}/><Metric icon={Timer} label="Conversation minutes" value={String(minutes)}/><Metric icon={Activity} label="Completed" value={String(calls.filter(c=>c.status==='COMPLETED').length)}/></div>
  <div className="op-panel"><div className="op-title"><h3>Calls by day</h3><small>Through {report.through}</small></div><div className="op-chart">{values.map(([day,count])=><button key={day} style={{height:Math.max(6,count/max*100)+'%'}} title={day+' · '+count+' calls'} aria-label={day+' · '+count+' calls'} onClick={()=>{choose(calls.find(c=>c.started.startsWith(day))!.id);play(-1)}}/>)}</div></div>
  <div className="op-columns"><section className="op-panel"><div className="op-title"><h3>Simulated incoming call</h3></div><div className="op-detail"><span className="op-label">{current.id}</span><h3>{current.title}</h3><p>{current.branch} · {current.author}</p><button onClick={()=>play(0)} disabled={step>=0&&step<7}><Volume2 size={16}/> {step>=0&&step<7?'Simulation running':'Simulate example call'}</button></div></section><Transcript events={events}/></div>
  <section className="op-panel"><div className="op-title"><h3>Recent synthetic calls</h3></div>{calls.slice(0,10).map(c=><button key={c.id} className="op-call" onClick={()=>{choose(c.id);play(-1)}}>{c.title}<small>{c.id} · {c.branch} · {c.language} · {duration(c.duration)} · {c.status}</small></button>)}</section></div>
}
