import { useState } from 'react'
import { request, useResource } from '../service'

type Preferences = {generate_summaries:boolean;greeting:string;response_style:string;silence_seconds:number;farewell_seconds:number}
export function AgentSettings(){
  const {data,error}=useResource<Preferences|null>('/api/admin/agent',null)
  const [notice,setNotice]=useState(''),[busy,setBusy]=useState(false)
  if(!data)return <p role="status">{error||'Loading agent preferences…'}</p>
  return <><h2>Telephone agent settings</h2><p>Saved preferences apply to new calls. The agent adds the transcription disclosure to every greeting.</p><form onSubmit={async e=>{
    e.preventDefault()
    const values=new FormData(e.currentTarget)
    setBusy(true)
    try{
      await request('/api/admin/agent',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({generate_summaries:values.has('summaries'),greeting:values.get('greeting'),response_style:values.get('style'),silence_seconds:Number(values.get('silence')),farewell_seconds:Number(values.get('farewell'))})})
      setNotice('Preferences saved for new telephone calls.')
    }catch(e){setNotice((e as Error).message)}finally{setBusy(false)}
  }}><label>Opening greeting<textarea name="greeting" minLength={5} maxLength={200} defaultValue={data.greeting} required/></label><label>Response style<select name="style" defaultValue={data.response_style}><option>Concise</option><option>Detailed on request</option></select></label><label>Seconds of silence before reminder<input name="silence" type="number" min={8} max={90} defaultValue={data.silence_seconds} required/></label><label>Additional seconds before farewell<input name="farewell" type="number" min={10} max={120} defaultValue={data.farewell_seconds} required/></label><label><input type="checkbox" name="summaries" defaultChecked={data.generate_summaries}/> Generate post-call summaries with Gemini (uses provider quota)</label><a href="/assistant">Test browser voice →</a><button disabled={busy}>Save preferences</button></form><p role="status">{notice}</p></>
}
