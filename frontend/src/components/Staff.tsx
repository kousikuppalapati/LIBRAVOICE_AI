import { useEffect, useState } from 'react'
import { Audit,CatalogueTransfer,Diagnostics } from './StaffTools'
import { OperationalInsights } from './OperationalInsights'
import { AgentSettings } from './AgentSettings'
import { CommandCentre } from './Operations'
import { request, useResource } from '../service'


type Title = {id:number;title:string;author:string;branch:string;category:string}
type Copy = {copy_id:number;accession_number:string;availability_status:string;floor:string;shelf_number:string;rack_number:string;department:string}
type Call = {call_id:string;masked_caller_number:string;started_at:string;status:string;duration_seconds:number}
type Line = {transcript_id:string;speaker:string;transcript_text:string;timestamp:string}
const departments=['CIVIL','MECH','DS','IT','AIML','MBA','EEE','ECE']
const stamp=(value:string)=>new Date(/Z$|[+-]\d\d:\d\d$/.test(value)?value:value+'Z').toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})
const write=(url:string,method:string,payload:unknown)=>request(url,{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})

function Books({inventory}:{inventory:boolean}){
  const [catalogueVersion,refreshTitles]=useState(0)
  const {data:titles,error}=useResource<Title[]>('/api/books?revision='+catalogueVersion,[])
  const [id,choose]=useState(''), [copyId,chooseCopy]=useState(''), [message,report]=useState(''),[version,refresh]=useState(0)
  const selected=titles.find(b=>String(b.id)===id)
  const [copies,setCopies]=useState<Copy[]>([])
  useEffect(()=>{let active=true;if(id)request<{copies:Copy[]}>('/api/books/'+id).then(b=>{if(active)setCopies(b.copies)}).catch(e=>{if(active)report(e.message)})
    return ()=>{active=false}},[id,version])
  const copy=copies.find(c=>String(c.copy_id)===copyId)
  return <><h2>{inventory?'Physical inventory':'Catalogue management'}</h2><p role="alert">{error}</p>{!inventory&&<CatalogueTransfer onSaved={()=>refreshTitles(n=>n+1)}/>}<label>Title <select aria-label="Title" value={id} onChange={e=>{choose(e.target.value);chooseCopy('');setCopies([]);report('')}}><option value="">{inventory?'Select a title':'New title'}</option>{titles.map(b=><option key={b.id} value={b.id}>{b.title}</option>)}</select></label>
  {inventory && id && <label> Copy <select aria-label="Copy" value={copyId} onChange={e=>chooseCopy(e.target.value)}><option value="">New copy</option>{copies.map(c=><option key={c.copy_id} value={c.copy_id}>{c.accession_number}</option>)}</select></label>}
  {(!inventory || id) && <form key={id+'/'+copyId} onSubmit={async e=>{e.preventDefault();const fields=Object.fromEntries(new FormData(e.currentTarget));try{
    if(inventory){await write(copyId?'/api/admin/copies/'+copyId:'/api/admin/books/'+id+'/copies',copyId?'PUT':'POST',fields);refresh(n=>n+1)}
    else{await write('/api/admin/books'+(id?'/'+id:''),id?'PUT':'POST',fields);location.reload()}
    report('Saved to library inventory.')
  }catch(e){report((e as Error).message)}}}>
  {inventory ? <>{(['accession_number','floor','shelf_number','rack_number','department'] as const).map(field=><label key={field}>{field.replaceAll('_',' ')}<input name={field} defaultValue={copy?.[field]||''} required/></label>)}<label>Status <select name="availability_status" defaultValue={copy?.availability_status||'AVAILABLE'}>{['AVAILABLE','ISSUED','RESERVED'].map(s=><option key={s}>{s}</option>)}</select></label></> :
  <>{(['title','author','category'] as const).map(field=><label key={field}>{field}<input name={field} defaultValue={selected?.[field]||''} required/></label>)}<label>Branch <select name="branch" defaultValue={selected?.branch||departments[0]}>{departments.map(d=><option key={d}>{d}</option>)}</select></label></>}
  <button>Save {inventory?'copy':'title'}</button></form>}
  {!inventory && id && <button onClick={async()=>{if(!confirm('Delete this title if it has no physical copies?'))return;try{await request('/api/admin/books/'+id,{method:'DELETE'});location.reload()}catch(e){report((e as Error).message)}}}>Delete empty title</button>}
  <p role="status">{message}</p></>
}

function Knowledge(){
  const {data,error}=useResource<{id:number;information_type:string;information_value:string}[]>('/api/library/info',[])
  const [message,report]=useState('')
  return <><h2>Library knowledge</h2><p>Check each policy with the institution before saving it as confirmed information.</p><p role="alert">{error}</p>{data.map(row=><form key={row.id} onSubmit={async e=>{e.preventDefault();const value=new FormData(e.currentTarget).get('value');try{await write('/api/admin/knowledge/'+row.id,'PUT',{information_value:value});report('Saved '+row.information_type)}catch(e){report((e as Error).message)}}}><label>{row.information_type.replaceAll('_',' ')}<textarea name="value" required defaultValue={row.information_value}/></label><button>Save policy</button></form>)}<p role="status">{message}</p></>
}

function History(){
  const [search,setSearch]=useState(''),[page,setPage]=useState(1)
  const {data,error}=useResource<{items:Call[];total_pages:number}>('/api/calls?page='+page+'&q='+encodeURIComponent(search),{items:[],total_pages:1})
  return <><h2>Call history</h2><input aria-label="Search calls" value={search} onChange={e=>{setSearch(e.target.value);setPage(1)}}/><p role="alert">{error}</p>{data.items.map(c=><p className="row" key={c.call_id}><a href={'/admin/calls/'+encodeURIComponent(c.call_id)}>{c.call_id}</a> · {c.masked_caller_number} · {stamp(c.started_at)} · {c.status}</p>)}{!data.items.length && <p>No calls found.</p>}<div className="pager"><button disabled={page<=1} onClick={()=>setPage(page-1)}>Previous</button><button disabled={page>=data.total_pages} onClick={()=>setPage(page+1)}>Next</button></div></>
}

function Detail({id}:{id:string}){
  const {data,error}=useResource<{call:Call;transcripts:Line[];generated_summary?:{state:string;content?:{purpose:string;outcome:string;main_questions:string[];unresolved:string[];languages:string[];evidence_ids:string[]}};insights?:{titles:string[];issues:string[];tools:{tool:string;elapsed_ms:number}[];first_audio_ms:number|null}}|null>('/api/calls/'+id+'/transcript',null)
  const [query,search]=useState('')
  const lines=data?.transcripts.filter(l=>l.transcript_text.toLowerCase().includes(query.toLowerCase()))||[]
  return <><h2>Call transcript</h2><p>{error||data?.call.call_id}</p>{data && <><p>{data.call.masked_caller_number} · {stamp(data.call.started_at)} · {data.call.status} · {data.call.duration_seconds}s</p>{data.generated_summary&&<section className="surface"><h3>AI-generated call summary</h3>{data.generated_summary.content?<><p>{data.generated_summary.content.purpose}</p><p>{data.generated_summary.content.outcome}</p><ul>{data.generated_summary.content.main_questions.map(q=><li key={q}>{q}</li>)}</ul><p>{data.generated_summary.content.unresolved.join(' · ')}</p><small>{data.generated_summary.content.languages.join(' · ')}</small></>:<p>{data.generated_summary.state.replaceAll('_',' ')}</p>}</section>}{data.insights && <section><h3>Recorded lookup summary</h3><p>{data.insights.titles.join(', ') || 'No specific title was retrieved.'}</p><p>{data.insights.issues.join(' · ')}</p><p>{data.insights.tools.length} tool requests{data.insights.first_audio_ms!=null?' · First outbound audio '+data.insights.first_audio_ms+' ms':''}</p></section>}<input aria-label="Search transcript" value={query} onChange={e=>search(e.target.value)} placeholder="Search transcript"/><button onClick={()=>{
    const blob=new Blob([data.transcripts.map(l=>stamp(l.timestamp)+' '+l.speaker+' '+l.transcript_text).join('\n')],{type:'text/plain'})
    const url=URL.createObjectURL(blob), a=document.createElement('a');a.href=url;a.download='library-call-transcript.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
  }}>Download transcript</button>{!data.transcripts.length?<p>No recorded transcript is available for this call.</p>:lines.map(l=><p className="row" key={l.transcript_id}><strong>{l.speaker}</strong> · {stamp(l.timestamp)}<br/>{l.transcript_text}</p>)}</>}</>
}

function Branches(){
  const {data,error}=useResource<{branch:string;branch_name:string;book_count:number;available_copies:number}[]>('/api/branches',[])
  return <><h2>Academic branches</h2><p>{error}</p>{data.map(b=><p key={b.branch} className="row"><a href={'/catalogue?branch='+b.branch}>{b.branch_name}</a> · {b.book_count} titles · {b.available_copies} available copies</p>)}</>
}

function Reservations(){
  const [rev,refresh]=useState(0),[statusFilter,setStatus]=useState('ALL'),[q,setQ]=useState(''),[msg,report]=useState('')
  const {data,error}=useResource<{reservation_id:string;student_id:string;book_title:string;status:string;accession_number:string|null;requested_at:string}[]>(`/api/admin/reservations?status=${statusFilter}&q=${encodeURIComponent(q)}&r=${rev}`,[])
  const decide=async(id:string,approve:boolean)=>{
    report('')
    try{
      const r=await write(`/api/admin/reservations/${id}/decision`,'POST',{approve,reason:approve?null:'Rejected by librarian'}) as {reservation_id:string;status:string;accession_number?:string|null}
      report(approve?`Reservation ${r.reservation_id} CONFIRMED (Copy ${r.accession_number||''}).`:`Reservation ${r.reservation_id} rejected.`)
      refresh(n=>n+1)
    }catch(e){report((e as Error).message)}
  }
  return <><h2>Demo reservations</h2><div className="filters"><input aria-label="Search reservations" placeholder="Search reservation ID, student, or book…" value={q} onChange={e=>setQ(e.target.value)}/><select aria-label="Status filter" value={statusFilter} onChange={e=>setStatus(e.target.value)}><option value="ALL">All statuses</option><option value="PENDING">PENDING</option><option value="CONFIRMED">CONFIRMED</option><option value="CANCELLED">CANCELLED</option></select></div><p role="alert">{error}</p><p role="status">{msg}</p>{!data.length&&<p>No reservations found.</p>}{data.map(r=><div className="row" key={r.reservation_id} style={{display:'flex',justifyContent:'space-between',alignItems:'center',gap:12,flexWrap:'wrap'}}><div><strong>{r.reservation_id}</strong> · {r.book_title} · Student: <code>{r.student_id}</code> · <strong>{r.status}</strong>{r.accession_number?` · Copy: ${r.accession_number}`:''}<br/><small>{stamp(r.requested_at)}</small></div>{r.status==='PENDING'&&<div style={{display:'flex',gap:8}}><button type="button" onClick={()=>void decide(r.reservation_id,true)}>Approve &amp; assign copy</button><button type="button" onClick={()=>void decide(r.reservation_id,false)}>Reject</button></div>}</div>)}</>
}

function RecordedTranscripts(){
  const {data,error}=useResource<{items:(Call&{total_messages:number})[]}>('/api/calls?page=1&page_size=25',{items:[]})
  return <><h2>Recorded transcripts</h2><p>Select a call to view its actual persisted CallTranscript records (kept separate from AI-generated summaries).</p><p role="alert">{error}</p>{!data.items.length&&<p>No recorded calls yet.</p>}{data.items.map(c=><p className="row" key={c.call_id}><a href={'/admin/calls/'+encodeURIComponent(c.call_id)}>{c.call_id}</a> · {c.masked_caller_number} · {stamp(c.started_at)} · {c.status} · {c.total_messages} message(s)</p>)}</>
}

export function Staff({path}:{path:string}){
  if(path==='/admin/audit')return <Audit/>
  if(['/admin/integrations','/admin/health'].includes(path))return <Diagnostics page={path}/>
  if(path==='/admin/insights')return <OperationalInsights/>
  if(path==='/admin/agent')return <AgentSettings/>
  if(path==='/admin/live-calls')return <CommandCentre/>
  if(path==='/admin/calls')return <History/>
  if(path==='/admin/transcripts')return <RecordedTranscripts/>
  if(path==='/admin/reservations')return <Reservations/>
  if(path.startsWith('/admin/calls/'))return <Detail id={path.split('/')[3]}/>
  if(path==='/admin/branches')return <Branches/>
  if(path==='/admin/knowledge')return <Knowledge/>
  return <Books inventory={path==='/admin/inventory'}/>
}

