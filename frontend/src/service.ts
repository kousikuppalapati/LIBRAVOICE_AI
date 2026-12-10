import { useEffect, useState } from 'react'
export const staffLinks = [['/admin/overview','Overview'],['/admin/books','Catalogue'],['/admin/inventory','Physical inventory'],['/admin/branches','Branches'],['/admin/reservations','Reservations'],['/admin/live-calls','Live calls'],['/admin/calls','Call history'],['/admin/transcripts','Recorded transcripts'],['/admin/analytics','Analytics'],['/admin/knowledge','Library knowledge'],['/admin/agent','Voice agent'],['/admin/insights','Call intelligence'],['/admin/integrations','Integrations'],['/admin/health','System health'],['/admin/audit','Activity log']]
export const studentLinks = [['/student/dashboard','Overview'],['/student/catalogue','Explore catalogue'],['/student/assistant','Chat & Voice AI'],['/student/reservations','My reservations']]
export const api = import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || (import.meta.env.DEV ? 'http://localhost:8000' : '')
export async function request<T>(url: string, options?: RequestInit): Promise<T> {
  if (!api) throw new Error('The live library service is awaiting deployment.')
  const response = await fetch(api + url, { credentials: 'include', ...options })
  if (!response.ok) {
    const payload=await response.json().catch(()=>null)
    const detail=typeof payload?.detail==='string'?payload.detail:null
    throw new Error(response.status===401?'Administrator sign-in required.':detail||'The library service could not complete your request.')
  }
  return response.json() as Promise<T>
}

export function useResource<T>(url: string, initial: T) {
  const [data, setData] = useState(initial)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!api) return
    const controller = new AbortController()
    request<T>(url, {signal: controller.signal}).then(value=>{if(!controller.signal.aborted){setData(value);setError('')}}).catch(e => {
      if (!controller.signal.aborted) setError(String(e.message))
    })
    return () => controller.abort()
  }, [url])
  return {data, error}
}

