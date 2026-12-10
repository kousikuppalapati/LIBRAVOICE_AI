import { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Copy,
  FileText,
  MessageSquare,
  PhoneCall,
  PhoneIncoming,
  RefreshCw,
  Search,
  Timer,
  X,
  XCircle,
} from 'lucide-react'

interface AnalyticsDashboardProps {
  apiBaseUrl: string
}

interface CallSessionItem {
  call_id: string
  stream_sid: string | null
  masked_caller_number: string
  started_at: string
  ended_at: string | null
  duration_seconds: number
  status: 'COMPLETED' | 'FAILED' | 'DISCONNECTED' | 'IN_PROGRESS' | string
  disconnect_reason: string | null
  total_messages: number
}

interface CallListPayload {
  items: CallSessionItem[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

interface CallTranscriptItem {
  transcript_id: string
  call_id: string
  speaker: 'CALLER' | 'LIBRAVOICE' | string
  transcript_text: string
  timestamp: string
}

interface CallTranscriptPayload {
  call: CallSessionItem
  transcripts: CallTranscriptItem[]
}

interface AnalyticsOverview {
  total_calls: number
  successful_calls: number
  failed_calls: number
  disconnected_calls: number
  active_calls: number
  average_duration_seconds: number
  total_conversation_minutes: number
}

interface DailyCallPoint {
  date: string
  total: number
  completed: number
  failed: number
  disconnected: number
}

interface AnalyticsCallsPayload {
  days: number
  series: DailyCallPoint[]
}

interface StatusDistributionItem {
  status: string
  count: number
}

interface AnalyticsStatusPayload {
  total_calls: number
  distribution: StatusDistributionItem[]
}

interface DurationTrendPoint {
  call_id: string
  started_at: string
  duration_seconds: number
  status: string
  total_messages: number
}

interface AnalyticsUsagePayload {
  min_duration_seconds: number
  max_duration_seconds: number
  avg_duration_seconds: number
  total_messages: number
  avg_messages_per_call: number
  recent_durations: DurationTrendPoint[]
}

function formatDuration(seconds: number): string {
  const s = Math.max(0, Math.round(seconds))
  const mins = Math.floor(s / 60)
  const rem = s % 60
  if (mins === 0) return `${rem}s`
  return `${mins}m ${rem}s`
}

function shortenCallId(callId: string): string {
  if (callId.length <= 14) return callId
  return `${callId.slice(0, 6)}…${callId.slice(-5)}`
}

function maskPhoneDisplay(phone: string | null | undefined): string {
  if (!phone) return 'Unknown'
  const trimmed = phone.trim()
  if (!trimmed || trimmed === 'Unknown') return 'Unknown'
  if (trimmed.includes('*')) return trimmed
  if (trimmed.length <= 4) return '*'.repeat(trimmed.length)
  return `${'*'.repeat(trimmed.length - 4)}${trimmed.slice(-4)}`
}

function statusBadgeClass(status: string): string {
  switch (status) {
    case 'COMPLETED':
      return 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
    case 'FAILED':
      return 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'
    case 'DISCONNECTED':
      return 'bg-amber-50 text-amber-700 ring-1 ring-amber-200'
    case 'IN_PROGRESS':
      return 'bg-blue-50 text-blue-700 ring-1 ring-blue-200'
    default:
      return 'bg-slate-100 text-slate-600'
  }
}

export function AnalyticsDashboard({ apiBaseUrl }: AnalyticsDashboardProps) {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null)
  const [callsSeries, setCallsSeries] = useState<DailyCallPoint[]>([])
  const [statusDist, setStatusDist] = useState<StatusDistributionItem[]>([])
  const [usage, setUsage] = useState<AnalyticsUsagePayload | null>(null)
  const [callsData, setCallsData] = useState<CallListPayload>({
    items: [],
    total: 0,
    page: 1,
    page_size: 8,
    total_pages: 1,
  })

  const [daysWindow, setDaysWindow] = useState<7 | 30>(7)
  const [page, setPage] = useState(1)
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [searchQuery, setSearchQuery] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [selectedCallId, setSelectedCallId] = useState<string | null>(null)
  const [transcriptData, setTranscriptData] = useState<CallTranscriptPayload | null>(null)
  const [transcriptLoading, setTranscriptLoading] = useState(false)
  const [transcriptError, setTranscriptError] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  const loadAnalyticsAndCalls = useCallback(
    async (signal?: AbortSignal) => {
      const params = new URLSearchParams({
        page: String(page),
        page_size: '8',
      })
      if (statusFilter !== 'ALL') params.set('status', statusFilter)
      if (searchQuery.trim()) params.set('q', searchQuery.trim())

      const [ovRes, dailyRes, stRes, usageRes, callsRes] = await Promise.all([
        fetch(`${apiBaseUrl}/api/analytics/overview`, { signal, credentials: 'include' }),
        fetch(`${apiBaseUrl}/api/analytics/calls?days=${daysWindow}`, { signal, credentials: 'include' }),
        fetch(`${apiBaseUrl}/api/analytics/status`, { signal, credentials: 'include' }),
        fetch(`${apiBaseUrl}/api/analytics/usage`, { signal, credentials: 'include' }),
        fetch(`${apiBaseUrl}/api/calls?${params.toString()}`, { signal, credentials: 'include' }),
      ])

      if (!ovRes.ok || !dailyRes.ok || !stRes.ok || !usageRes.ok || !callsRes.ok) {
        throw new Error('Failed to load call analytics from backend.')
      }

      const [ovJson, dailyJson, stJson, usageJson, callsJson] = (await Promise.all([
        ovRes.json(),
        dailyRes.json(),
        stRes.json(),
        usageRes.json(),
        callsRes.json(),
      ])) as [
        AnalyticsOverview,
        AnalyticsCallsPayload,
        AnalyticsStatusPayload,
        AnalyticsUsagePayload,
        CallListPayload,
      ]

      return { ovJson, dailyJson, stJson, usageJson, callsJson }
    },
    [apiBaseUrl, daysWindow, page, searchQuery, statusFilter],
  )

  const refreshAnalyticsAndCalls = useCallback(async () => {
    setLoading(true)
    try {
      const data = await loadAnalyticsAndCalls()
      setOverview(data.ovJson)
      setCallsSeries(data.dailyJson.series)
      setStatusDist(data.stJson.distribution)
      setUsage(data.usageJson)
      setCallsData(data.callsJson)
      setError(null)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to fetch call analytics.',
      )
    } finally {
      setLoading(false)
    }
  }, [loadAnalyticsAndCalls])

  useEffect(() => {
    const controller = new AbortController()
    const runSync = () => {
      loadAnalyticsAndCalls(controller.signal)
        .then((data) => {
          setOverview(data.ovJson)
          setCallsSeries(data.dailyJson.series)
          setStatusDist(data.stJson.distribution)
          setUsage(data.usageJson)
          setCallsData(data.callsJson)
          setError(null)
          setLoading(false)
        })
        .catch((err: unknown) => {
          if (controller.signal.aborted) return
          setError(
            err instanceof Error ? err.message : 'Unable to fetch call analytics.',
          )
          setLoading(false)
        })
    }

    runSync()
    const intervalId = window.setInterval(runSync, 10000)

    return () => {
      controller.abort()
      window.clearInterval(intervalId)
    }
  }, [loadAnalyticsAndCalls])

  const openTranscriptModal = useCallback(
    async (callId: string) => {
      setSelectedCallId(callId)
      setTranscriptLoading(true)
      setTranscriptError(null)
      setCopied(false)
      try {
        const res = await fetch(
          `${apiBaseUrl}/api/calls/${encodeURIComponent(callId)}/transcript`,
          { credentials: 'include' },
        )
        if (!res.ok) {
          throw new Error(`Unable to load transcript (HTTP ${res.status})`)
        }
        const payload = (await res.json()) as CallTranscriptPayload
        setTranscriptData(payload)
      } catch (err) {
        setTranscriptData(null)
        setTranscriptError(
          err instanceof Error ? err.message : 'Failed to load transcript.',
        )
      } finally {
        setTranscriptLoading(false)
      }
    },
    [apiBaseUrl],
  )

  const handleCopyTranscript = useCallback(async () => {
    if (!transcriptData) return
    const lines = transcriptData.transcripts.map(
      (t) =>
        `[${new Date(t.timestamp).toLocaleTimeString()}] ${t.speaker}: ${t.transcript_text}`,
    )
    const content = lines.join('\n')
    try {
      await navigator.clipboard.writeText(content)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      // Clipboard API unavailable
    }
  }, [transcriptData])

  const maxDailyCalls = Math.max(1, ...callsSeries.map((d) => d.total))
  const totalCalls = overview?.total_calls ?? 0
  const recentDurations = usage?.recent_durations ?? []
  const maxDurationPoint = Math.max(
    1,
    ...recentDurations.map((p) => p.duration_seconds),
  )

  return (
    <section className="mt-12 space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2.5">
            <h2 className="text-xl font-semibold text-slate-900">
              Call History &amp; Analytics
            </h2>
            {(overview?.active_calls ?? 0) > 0 && (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700 ring-1 ring-blue-200">
                <span className="h-2 w-2 animate-pulse rounded-full bg-blue-600" />
                {overview?.active_calls} Active
              </span>
            )}
          </div>
          <p className="text-sm text-slate-500">
            Real-time phone call sessions, outcomes, conversation transcripts, and usage metrics.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void refreshAnalyticsAndCalls()}
          className="inline-flex w-fit items-center gap-2 rounded-lg border border-blue-200 bg-white px-3.5 py-2 text-xs font-medium text-blue-700 shadow-xs transition hover:bg-blue-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh Analytics
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* 1. Overview KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
        <div className="rounded-xl border border-blue-100 bg-white p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Total Calls</span>
            <PhoneCall className="h-4 w-4 text-blue-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {overview ? overview.total_calls : '—'}
          </p>
        </div>

        <div className="rounded-xl border border-blue-100 bg-white p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Successful</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-emerald-700">
            {overview ? overview.successful_calls : '—'}
          </p>
        </div>

        <div className="rounded-xl border border-blue-100 bg-white p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Failed</span>
            <XCircle className="h-4 w-4 text-rose-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-rose-700">
            {overview ? overview.failed_calls : '—'}
          </p>
        </div>

        <div className="rounded-xl border border-blue-100 bg-white p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Active Calls</span>
            <Activity className="h-4 w-4 text-purple-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-purple-700">
            {overview ? overview.active_calls : '—'}
          </p>
        </div>

        <div className="rounded-xl border border-blue-100 bg-white p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Avg Duration</span>
            <Timer className="h-4 w-4 text-blue-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {overview ? formatDuration(overview.average_duration_seconds) : '—'}
          </p>
        </div>

        <div className="rounded-xl border border-blue-100 bg-white p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Total Minutes</span>
            <Clock className="h-4 w-4 text-purple-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {overview ? `${overview.total_conversation_minutes}m` : '—'}
          </p>
        </div>
      </div>

      {/* 2. Analytics Visualizations */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Calls per Day */}
        <div className="rounded-2xl border border-blue-100 bg-white p-6 shadow-xs">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-base font-semibold text-slate-900">
                Calls per Day
              </h3>
              <p className="text-xs text-slate-500">
                Daily call volume across the last {daysWindow} days
              </p>
            </div>
            <div className="inline-flex rounded-lg border border-blue-200 bg-slate-50 p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setDaysWindow(7)}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  daysWindow === 7
                    ? 'bg-blue-600 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                7d
              </button>
              <button
                type="button"
                onClick={() => setDaysWindow(30)}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  daysWindow === 30
                    ? 'bg-blue-600 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                30d
              </button>
            </div>
          </div>

          {totalCalls === 0 ? (
            <div className="flex h-44 flex-col items-center justify-center rounded-xl border border-dashed border-blue-100 bg-slate-50/50 text-center">
              <BarChart3 className="h-7 w-7 text-slate-300" />
              <p className="mt-2 text-sm text-slate-500">
                No calls recorded yet. Daily volume will appear here.
              </p>
            </div>
          ) : (
            <div className="flex h-44 items-end gap-1.5 pt-4">
              {callsSeries.map((day) => {
                const heightPct = Math.round((day.total / maxDailyCalls) * 100)
                return (
                  <div
                    key={day.date}
                    title={`${day.date}: ${day.total} call(s)`}
                    className="group flex flex-1 flex-col items-center gap-1.5"
                  >
                    <span className="text-[10px] font-medium text-slate-500 opacity-0 transition group-hover:opacity-100">
                      {day.total}
                    </span>
                    <div className="flex h-32 w-full items-end justify-center rounded-t-md bg-slate-100/80">
                      <div
                        className="w-full rounded-t-md bg-gradient-to-t from-blue-600 to-purple-500 transition-all"
                        style={{
                          height: `${day.total > 0 ? Math.max(8, heightPct) : 0}%`,
                        }}
                      />
                    </div>
                    {daysWindow === 7 && (
                      <span className="text-[10px] text-slate-400">
                        {day.date.slice(5)}
                      </span>
                    )}
                  </div>
                )
              })}
            </div>
          )}
        </div>

        {/* Successful vs Failed & Outcome Distribution */}
        <div className="rounded-2xl border border-blue-100 bg-white p-6 shadow-xs">
          <div className="mb-4">
            <h3 className="text-base font-semibold text-slate-900">
              Call Outcomes &amp; Volume Distribution
            </h3>
            <p className="text-xs text-slate-500">
              Successful vs failed, disconnected, and active calls
            </p>
          </div>

          {totalCalls === 0 ? (
            <div className="flex h-44 flex-col items-center justify-center rounded-xl border border-dashed border-blue-100 bg-slate-50/50 text-center">
              <PhoneIncoming className="h-7 w-7 text-slate-300" />
              <p className="mt-2 text-sm text-slate-500">
                No call outcomes to display yet.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {statusDist.map((item) => {
                const pct =
                  totalCalls > 0 ? Math.round((item.count / totalCalls) * 100) : 0
                const barColor =
                  item.status === 'COMPLETED'
                    ? 'bg-emerald-500'
                    : item.status === 'FAILED'
                      ? 'bg-rose-500'
                      : item.status === 'DISCONNECTED'
                        ? 'bg-amber-500'
                        : 'bg-blue-500'
                return (
                  <div key={item.status} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-slate-700">
                        {item.status}
                      </span>
                      <span className="text-slate-500">
                        {item.count} ({pct}%)
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full ${barColor}`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                )
              })}

              <div className="grid grid-cols-3 gap-3 border-t border-slate-100 pt-3 text-center">
                <div>
                  <p className="text-[11px] text-slate-500">Total Messages</p>
                  <p className="text-sm font-bold text-slate-900">
                    {usage?.total_messages ?? 0}
                  </p>
                </div>
                <div>
                  <p className="text-[11px] text-slate-500">Avg Msgs / Call</p>
                  <p className="text-sm font-bold text-slate-900">
                    {usage?.avg_messages_per_call ?? 0}
                  </p>
                </div>
                <div>
                  <p className="text-[11px] text-slate-500">Max Duration</p>
                  <p className="text-sm font-bold text-slate-900">
                    {formatDuration(usage?.max_duration_seconds ?? 0)}
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Call Duration Trends */}
      <div className="rounded-2xl border border-blue-100 bg-white p-6 shadow-xs">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-900">
              Recent Call Duration Trends
            </h3>
            <p className="text-xs text-slate-500">
              Duration (seconds) across the latest {recentDurations.length} recorded calls
            </p>
          </div>
          {usage && totalCalls > 0 && (
            <span className="text-xs font-medium text-slate-500">
              Min {formatDuration(usage.min_duration_seconds)} · Avg{' '}
              {formatDuration(usage.avg_duration_seconds)} · Max{' '}
              {formatDuration(usage.max_duration_seconds)}
            </span>
          )}
        </div>

        {recentDurations.length === 0 ? (
          <div className="flex h-28 items-center justify-center rounded-xl border border-dashed border-blue-100 bg-slate-50/50 text-sm text-slate-500">
            Duration trends will appear after your first call completes.
          </div>
        ) : (
          <div className="w-full overflow-x-auto">
            <svg
              viewBox="0 0 600 120"
              className="h-28 w-full min-w-[420px]"
              role="img"
              aria-label="Call duration trend chart"
            >
              <defs>
                <linearGradient id="lvDurationGrad" x1="0" x2="1" y1="0" y2="0">
                  <stop offset="0%" stopColor="#2563eb" />
                  <stop offset="100%" stopColor="#9333ea" />
                </linearGradient>
              </defs>
              <line
                x1="12"
                y1="100"
                x2="588"
                y2="100"
                stroke="#e2e8f0"
                strokeWidth="1"
              />
              {recentDurations.length > 1 && (
                <polyline
                  fill="none"
                  stroke="url(#lvDurationGrad)"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  points={recentDurations
                    .map((pt, idx) => {
                      const x =
                        16 +
                        (idx / (recentDurations.length - 1)) * (584 - 16)
                      const y =
                        96 - (pt.duration_seconds / maxDurationPoint) * 76
                      return `${x.toFixed(1)},${y.toFixed(1)}`
                    })
                    .join(' ')}
                />
              )}
              {recentDurations.map((pt, idx) => {
                const x =
                  recentDurations.length === 1
                    ? 300
                    : 16 + (idx / (recentDurations.length - 1)) * (584 - 16)
                const y = 96 - (pt.duration_seconds / maxDurationPoint) * 76
                return (
                  <circle
                    key={pt.call_id}
                    cx={x}
                    cy={y}
                    r="4"
                    fill="#4f46e5"
                    stroke="#ffffff"
                    strokeWidth="1.5"
                  >
                    <title>
                      {shortenCallId(pt.call_id)}: {formatDuration(pt.duration_seconds)} ({pt.status})
                    </title>
                  </circle>
                )
              })}
            </svg>
          </div>
        )}
      </div>

      {/* 3. Call History Table */}
      <div className="rounded-2xl border border-blue-100 bg-white p-6 shadow-xs">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-900">
              Call History
            </h3>
            <p className="text-xs text-slate-500">
              {callsData.total} recorded call(s) · newest first
            </p>
          </div>

          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative">
              <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value)
                  setPage(1)
                }}
                placeholder="Search call ID or caller..."
                className="w-full rounded-lg border border-blue-200 bg-white py-2 pr-3 pl-9 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none sm:w-56"
              />
            </div>

            <select
              aria-label="Filter calls by status"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value)
                setPage(1)
              }}
              className="rounded-lg border border-blue-200 bg-white px-3 py-2 text-sm text-slate-700 focus:border-blue-500 focus:outline-none"
            >
              <option value="ALL">All Statuses</option>
              <option value="COMPLETED">COMPLETED</option>
              <option value="FAILED">FAILED</option>
              <option value="DISCONNECTED">DISCONNECTED</option>
              <option value="IN_PROGRESS">IN_PROGRESS</option>
            </select>
          </div>
        </div>

        <div className="mt-5 overflow-x-auto">
          <table className="w-full min-w-[760px] border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-blue-100 bg-blue-50/50 text-xs font-semibold tracking-wide text-slate-600 uppercase">
                <th className="rounded-tl-lg px-4 py-3">Call ID</th>
                <th className="px-4 py-3">Caller</th>
                <th className="px-4 py-3">Date &amp; Time</th>
                <th className="px-4 py-3">Duration</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-center">Messages</th>
                <th className="rounded-tr-lg px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {callsData.items.length === 0 ? (
                <tr>
                  <td
                    colSpan={7}
                    className="px-4 py-10 text-center text-sm text-slate-500"
                  >
                    {loading
                      ? 'Loading call history...'
                      : 'No calls recorded yet. Incoming Exotel calls will appear here automatically.'}
                  </td>
                </tr>
              ) : (
                callsData.items.map((call) => (
                  <tr
                    key={call.call_id}
                    className="transition hover:bg-blue-50/30"
                  >
                    <td
                      className="px-4 py-3 font-mono text-xs font-medium text-slate-800"
                      title={call.call_id}
                    >
                      {shortenCallId(call.call_id)}
                    </td>
                    <td className="px-4 py-3 text-slate-700">
                      {maskPhoneDisplay(call.masked_caller_number)}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      {new Date(call.started_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-700">
                      {formatDuration(call.duration_seconds)}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${statusBadgeClass(
                          call.status,
                        )}`}
                      >
                        {call.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-center text-slate-700">
                      {call.total_messages}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => void openTranscriptModal(call.call_id)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-white px-3 py-1.5 text-xs font-medium text-blue-700 transition hover:bg-blue-50"
                      >
                        <FileText className="h-3.5 w-3.5" />
                        View Transcript
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {callsData.total_pages > 1 && (
          <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-4 text-xs text-slate-600">
            <span>
              Page {callsData.page} of {callsData.total_pages}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="inline-flex items-center gap-1 rounded-lg border border-blue-200 bg-white px-2.5 py-1.5 font-medium text-slate-700 disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                Prev
              </button>
              <button
                type="button"
                disabled={page >= callsData.total_pages}
                onClick={() =>
                  setPage((p) => Math.min(callsData.total_pages, p + 1))
                }
                className="inline-flex items-center gap-1 rounded-lg border border-blue-200 bg-white px-2.5 py-1.5 font-medium text-slate-700 disabled:opacity-40"
              >
                Next
                <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* 4. Transcript Viewer Modal */}
      {selectedCallId && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
          aria-label="Call transcript viewer"
        >
          <div className="flex max-h-[85vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-blue-100 bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-blue-100 px-6 py-4">
              <div>
                <h3 className="text-base font-semibold text-slate-900">
                  Call Transcript
                </h3>
                <p className="font-mono text-xs text-slate-500">
                  {selectedCallId}
                </p>
              </div>
              <div className="flex items-center gap-2">
                {transcriptData && transcriptData.transcripts.length > 0 && (
                  <button
                    type="button"
                    onClick={() => void handleCopyTranscript()}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-white px-3 py-1.5 text-xs font-medium text-blue-700 hover:bg-blue-50"
                  >
                    {copied ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-emerald-600" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" />
                        Copy
                      </>
                    )}
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setSelectedCallId(null)}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                  aria-label="Close transcript viewer"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>

            {transcriptData && (
              <div className="flex flex-wrap items-center gap-3 border-b border-slate-100 bg-slate-50/70 px-6 py-3 text-xs text-slate-600">
                <span>
                  Caller:{' '}
                  <strong className="text-slate-800">
                    {maskPhoneDisplay(transcriptData.call.masked_caller_number)}
                  </strong>
                </span>
                <span>
                  Duration:{' '}
                  <strong className="text-slate-800">
                    {formatDuration(transcriptData.call.duration_seconds)}
                  </strong>
                </span>
                <span
                  className={`inline-flex items-center rounded-full px-2 py-0.5 font-semibold ${statusBadgeClass(
                    transcriptData.call.status,
                  )}`}
                >
                  {transcriptData.call.status}
                </span>
                {transcriptData.call.disconnect_reason && (
                  <span className="inline-flex items-center gap-1 text-amber-700">
                    <AlertTriangle className="h-3.5 w-3.5" />
                    {transcriptData.call.disconnect_reason}
                  </span>
                )}
              </div>
            )}

            <div className="flex-1 overflow-y-auto px-6 py-4">
              {transcriptLoading ? (
                <p className="py-8 text-center text-sm text-slate-500">
                  Loading conversation transcript...
                </p>
              ) : transcriptError ? (
                <p className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
                  {transcriptError}
                </p>
              ) : !transcriptData || transcriptData.transcripts.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-10 text-center">
                  <MessageSquare className="h-8 w-8 text-slate-300" />
                  <p className="mt-2 text-sm text-slate-500">
                    No transcript messages were recorded for this call.
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  {transcriptData.transcripts.map((entry) => {
                    const isCaller = entry.speaker === 'CALLER'
                    return (
                      <div
                        key={entry.transcript_id}
                        className={`rounded-xl border p-3.5 text-sm ${
                          isCaller
                            ? 'border-blue-100 bg-blue-50/70 text-slate-800'
                            : 'border-purple-100 bg-purple-50/40 text-slate-800'
                        }`}
                      >
                        <div className="mb-1 flex items-center justify-between text-xs">
                          <span
                            className={`font-semibold ${
                              isCaller ? 'text-blue-700' : 'text-purple-700'
                            }`}
                          >
                            {isCaller ? 'Caller' : 'LibraVoice'}
                          </span>
                          <span className="text-slate-400">
                            {new Date(entry.timestamp).toLocaleTimeString()}
                          </span>
                        </div>
                        <p className="leading-relaxed">{entry.transcript_text}</p>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
