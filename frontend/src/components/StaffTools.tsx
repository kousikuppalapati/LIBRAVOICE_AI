import { useState } from 'react'
import { request, useResource } from '../service'
type Entry={title:string;author:string;branch:string;category:string}
type Preview={rows:Entry[];skipped:number;applied:boolean}
function downloadCsv(name:string,headers:string[],rows:(string|number)[][]){
  const quote=(v:string|number)=>{
    const s=String(v)
    return '"'+(/^[\s]*[=+@-]/.test(s)?"'"+s:s).replaceAll('"','""')+'"'
  }
  const url=URL.createObjectURL(new Blob(['\uFEFF'+[headers,...rows].map(row=>row.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
  const link=document.createElement('a');link.href=url;link.download=name;link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
export function CatalogueTransfer({onSaved}:{onSaved:()=>void}){
  const [csv,setCsv]=useState(''),[preview,show]=useState<Preview|null>(null),[notice,report]=useState(''),[busy,setBusy]=useState(false)
  async function submit(apply:boolean){
    setBusy(true)
    try{
      const result=await request<Preview>('/api/admin/catalogue-import',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({content:csv,apply})})
      show(result);report(apply?'Import complete.':'Preview ready.');if(apply)onSaved()
    }catch(e){show(null);report((e as Error).message)}finally{setBusy(false)}
  }
  return <details className="transfer"><summary>Import or export catalogue CSV</summary><p>Use columns title, author, branch, category. Existing titles with the same author and branch are skipped.</p><input aria-label="Catalogue CSV file" type="file" accept=".csv,text/csv" disabled={busy} onChange={async e=>{show(null);setCsv('');const file=e.target.files?.[0];if(!file)return;if(file.size>200000){report('Select a file under 200 KB.');return}try{setCsv(await file.text());report(file.name)}catch{report('Unable to read the selected file.')}}}/>
    <div className="route-actions"><button disabled={!csv||busy} onClick={()=>submit(false)}>Preview import</button>{preview&&!preview.applied&&<button disabled={busy||!preview.rows.length} onClick={()=>submit(true)}>Import {preview.rows.length} titles</button>}
    <button onClick={async()=>{try{const books=await request<Entry[]>('/api/books');downloadCsv('libravoice-catalogue.csv',['title','author','branch','category'],books.map(b=>[b.title,b.author,b.branch,b.category]))}catch(e){report((e as Error).message)}}}>Export catalogue</button></div><p role="status">{notice}</p>{preview&&<><p>{preview.rows.length} new titles · {preview.skipped} duplicates</p><ul>{preview.rows.slice(0,10).map(b=><li key={b.title+b.author+b.branch}>{b.title} · {b.branch}</li>)}</ul></>}</details>
}
export function Diagnostics({page}:{page:string}){
  const [refresh,again]=useState(0)
  const {data,error}=useResource<{database:{connected:boolean;type:string};gemini:{configured:boolean;model:string};exotel_auth_configured:boolean;active_voice_sessions:number;checked_at:string}|null>('/api/admin/diagnostics?check='+refresh,null)
  return <><h2>{page==='/admin/health'?'System health':'Integrations'}</h2><button onClick={()=>again(n=>n+1)}>Refresh status</button><p role="alert">{error}</p>{data&&<div className="guide-list">{(page==='/admin/health'?[['Database',data.database.type+' · '+(data.database.connected?'Connected':'Unavailable')],['Active voice sessions',String(data.active_voice_sessions)]]:[['Gemini',data.gemini.configured?'API key configured · '+data.gemini.model:'API key missing'],['Exotel',data.exotel_auth_configured?'WebSocket credentials configured':'WebSocket credentials missing']]).map(([k,v])=><section key={k}><h3>{k}</h3><p>{v}</p></section>)}<small>Checked {new Date(data.checked_at).toLocaleString()}</small></div>}</>
}
export function Audit(){
  const {data,error}=useResource<{id:number;action:string;resource:string;timestamp:string}[]>('/api/admin/audit',[])
  return <><h2>Activity log</h2><p>{error||'Recent administrative changes, newest first.'}</p>{data.map(r=><div key={r.id} className="copy-row"><b>{r.action}</b><span>{r.resource}</span><time>{r.timestamp.replace('T',' ').slice(0,19)} UTC</time></div>)}</>
}
