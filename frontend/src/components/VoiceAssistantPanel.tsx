import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  Loader2,
  Mic,
  MicOff,
  PhoneOff,
  Radio,
  Volume2,
  Wrench,
} from 'lucide-react'

interface VoiceAssistantPanelProps {
  apiBaseUrl: string
}

type VoiceStatus =
  | 'idle'
  | 'connecting'
  | 'listening'
  | 'speaking'
  | 'error'

interface TranscriptLine {
  id: number
  speaker: 'user' | 'librarian' | 'system'
  text: string
}

const TARGET_INPUT_SAMPLE_RATE = 16000
const OUTPUT_SAMPLE_RATE = 24000

function toWebSocketUrl(apiBaseUrl: string, path: string): string {
  const url = new URL(apiBaseUrl)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  url.pathname = path
  url.search = ''
  return url.toString()
}

function downsampleToPcm16(
  input: Float32Array,
  inputSampleRate: number,
  targetSampleRate: number,
): ArrayBuffer {
  if (inputSampleRate === targetSampleRate) {
    const buffer = new ArrayBuffer(input.length * 2)
    const view = new DataView(buffer)
    for (let i = 0; i < input.length; i++) {
      const clamped = Math.max(-1, Math.min(1, input[i]))
      view.setInt16(i * 2, clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff, true)
    }
    return buffer
  }

  const ratio = inputSampleRate / targetSampleRate
  const outputLength = Math.max(1, Math.floor(input.length / ratio))
  const buffer = new ArrayBuffer(outputLength * 2)
  const view = new DataView(buffer)

  for (let i = 0; i < outputLength; i++) {
    const srcIndex = i * ratio
    const low = Math.floor(srcIndex)
    const high = Math.min(low + 1, input.length - 1)
    const weight = srcIndex - low
    const sample = input[low] * (1 - weight) + input[high] * weight
    const clamped = Math.max(-1, Math.min(1, sample))
    view.setInt16(i * 2, clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff, true)
  }

  return buffer
}

export function VoiceAssistantPanel({ apiBaseUrl }: VoiceAssistantPanelProps) {
  const [status, setStatus] = useState<VoiceStatus>('idle')
  const [isMuted, setIsMuted] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [activeModel, setActiveModel] = useState<string>('gemini-4-live')
  const [activeTool, setActiveTool] = useState<string | null>(null)
  const [transcripts, setTranscripts] = useState<TranscriptLine[]>([])

  const waveRef = useRef<SVGPolylineElement>(null)
  const generation = useRef(0)
  const wsRef = useRef<WebSocket | null>(null)
  const micStreamRef = useRef<MediaStream | null>(null)
  const captureCtxRef = useRef<AudioContext | null>(null)
  const processorRef = useRef<ScriptProcessorNode | null>(null)
  const playbackCtxRef = useRef<AudioContext | null>(null)
  const nextPlayTimeRef = useRef<number>(0)
  const activeSourcesRef = useRef<Set<AudioBufferSourceNode>>(new Set())
  const isMutedRef = useRef<boolean>(false)
  const lineIdRef = useRef<number>(0)

  const appendTranscript = useCallback(
    (speaker: TranscriptLine['speaker'], text: string) => {
      const cleaned = text.trim()
      if (!cleaned) return
      setTranscripts((prev) => {
        const last = prev[prev.length - 1]
        if (last && last.speaker === speaker && speaker !== 'system') {
          const separator =
            last.text.endsWith(' ') || cleaned.startsWith(' ') ? '' : ' '
          return [
            ...prev.slice(0, -1),
            { ...last, text: `${last.text}${separator}${cleaned}` },
          ]
        }
        lineIdRef.current += 1
        return [...prev.slice(-19), { id: lineIdRef.current, speaker, text: cleaned }]
      })
    },
    [],
  )

  const stopPlayback = useCallback(() => {
    for (const source of activeSourcesRef.current) {
      try {
        source.stop()
      } catch {
        // Ignore already-stopped source nodes
      }
    }
    activeSourcesRef.current.clear()
    nextPlayTimeRef.current = 0
  }, [])

  const cleanupSession = useCallback(
    (nextStatus: VoiceStatus = 'idle') => {
      generation.current += 1
      stopPlayback()

      if (processorRef.current) {
        processorRef.current.disconnect()
        processorRef.current.onaudioprocess = null
        processorRef.current = null
      }
      if (captureCtxRef.current) {
        void captureCtxRef.current.close()
        captureCtxRef.current = null
      }
      if (playbackCtxRef.current) {
        void playbackCtxRef.current.close()
        playbackCtxRef.current = null
      }
      if (micStreamRef.current) {
        for (const track of micStreamRef.current.getTracks()) {
          track.stop()
        }
        micStreamRef.current = null
      }
      if (wsRef.current) {
        const ws = wsRef.current
        wsRef.current = null
        if (
          ws.readyState === WebSocket.OPEN ||
          ws.readyState === WebSocket.CONNECTING
        ) {
          ws.close()
        }
      }

      setActiveTool(null)
      setIsMuted(false)
      waveRef.current?.setAttribute('points','0,24 252,24')
      isMutedRef.current = false
      setStatus(nextStatus)
    },
    [stopPlayback],
  )

  useEffect(() => {
    return () => {
      cleanupSession('idle')
    }
  }, [cleanupSession])

  const enqueuePcm24Audio = useCallback(
    (pcmBytes: ArrayBuffer) => {
      const ctx = playbackCtxRef.current
      if (!ctx || pcmBytes.byteLength < 2) return

      const sampleCount = Math.floor(pcmBytes.byteLength / 2)
      const view = new DataView(pcmBytes)
      const floatSamples = new Float32Array(sampleCount)
      for (let i = 0; i < sampleCount; i++) {
        floatSamples[i] = view.getInt16(i * 2, true) / 32768
      }

      const audioBuffer = ctx.createBuffer(1, sampleCount, OUTPUT_SAMPLE_RATE)
      audioBuffer.copyToChannel(floatSamples, 0)

      const source = ctx.createBufferSource()
      source.buffer = audioBuffer
      source.connect(ctx.destination)

      const startAt = Math.max(ctx.currentTime + 0.02, nextPlayTimeRef.current)
      nextPlayTimeRef.current = startAt + audioBuffer.duration

      activeSourcesRef.current.add(source)
      setStatus('speaking')

      source.onended = () => {
        activeSourcesRef.current.delete(source)
        if (activeSourcesRef.current.size === 0 && wsRef.current) {
          setStatus('listening')
        }
      }

      source.start(startAt)
    },
    [],
  )

  const startVoiceSession = useCallback(async () => {
    if (status === 'connecting' || status === 'listening' || status === 'speaking') {
      return
    }

    const attempt = ++generation.current
    setErrorMsg(null)
    setStatus('connecting')

    if (!navigator.mediaDevices?.getUserMedia) {
      setErrorMsg('Microphone capture is not supported in this browser.')
      setStatus('error')
      return
    }

    let stream: MediaStream
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      })
    } catch (err) {
      if (attempt !== generation.current) return
      const msg =
        err instanceof DOMException && err.name === 'NotAllowedError'
          ? 'Microphone permission was denied. Allow mic access in your browser and try again.'
          : err instanceof DOMException && err.name === 'NotFoundError'
            ? 'No microphone device was found on this system.'
            : 'Unable to access microphone.'
      setErrorMsg(msg)
      setStatus('error')
      return
    }

    if (attempt !== generation.current) {
      stream.getTracks().forEach(track => track.stop())
      return
    }
    micStreamRef.current = stream
    try {
      const captureCtx = new AudioContext()
      captureCtxRef.current = captureCtx
      const playbackCtx = new AudioContext({ sampleRate: OUTPUT_SAMPLE_RATE })
      playbackCtxRef.current = playbackCtx

      await Promise.all([captureCtx.resume(), playbackCtx.resume()])
      if (attempt !== generation.current) return
      const ws = new WebSocket(toWebSocketUrl(apiBaseUrl, '/ws/voice'))
      ws.binaryType = 'arraybuffer'
      wsRef.current = ws

      ws.onopen = () => {
        const source = captureCtx.createMediaStreamSource(stream)
        const processor = captureCtx.createScriptProcessor(4096, 1, 1)
        const silentGain = captureCtx.createGain()
        silentGain.gain.value = 0

        processor.onaudioprocess = (event) => {
          if (isMutedRef.current || ws.readyState !== WebSocket.OPEN) return
          const input = event.inputBuffer.getChannelData(0)
          if (waveRef.current) {
            const points = Array.from({length:64},(_,i)=>{
              const sample = input[Math.floor(input.length*i/64)] || 0
              return i*4 + ',' + (24-Math.max(-1,Math.min(1,sample*4))*20)
            })
            waveRef.current.setAttribute('points',points.join(' '))
          }
          const pcm16 = downsampleToPcm16(
            input,
            captureCtx.sampleRate,
            TARGET_INPUT_SAMPLE_RATE,
          )
          ws.send(pcm16)
        }

        source.connect(processor)
        processor.connect(silentGain)
        silentGain.connect(captureCtx.destination)
        processorRef.current = processor
      }

      ws.onmessage = async (event: MessageEvent) => {
        if (event.data instanceof ArrayBuffer) {
          enqueuePcm24Audio(event.data)
          return
        }
        if (event.data instanceof Blob) {
          enqueuePcm24Audio(await event.data.arrayBuffer())
          return
        }
        if (typeof event.data !== 'string') return

        try {
          const payload = JSON.parse(event.data) as {
            type?: string
            model?: string
            speaker?: 'user' | 'librarian'
            text?: string
            tools?: string[]
            message?: string
          }

          if (payload.type === 'session_started') {
            if (payload.model) setActiveModel(payload.model)
            setStatus('listening')
            appendTranscript('system', 'Voice session connected. Speak into your microphone.')
          } else if (payload.type === 'tool_call' && payload.tools?.length) {
            setActiveTool(payload.tools.join(', '))
          } else if (payload.type === 'transcript' && payload.text) {
            appendTranscript(payload.speaker ?? 'librarian', payload.text)
          } else if (payload.type === 'turn_complete') {
            setActiveTool(null)
            if (activeSourcesRef.current.size === 0) {
              setStatus('listening')
            }
          } else if (payload.type === 'interrupted') {
            stopPlayback()
            setStatus('listening')
          } else if (payload.type === 'error') {
            setErrorMsg(payload.message || 'Voice session error.')
            cleanupSession('error')
          }
        } catch {
          // Ignore malformed control frames
        }
      }

      ws.onerror = () => {
        if (wsRef.current !== ws) return
        setErrorMsg('WebSocket connection error. Please reconnect and try again.')
        cleanupSession('error')
      }

      ws.onclose = () => {
        if (wsRef.current === ws) {
          cleanupSession('idle')
        }
      }
    } catch {
      if (attempt === generation.current) {
        setErrorMsg('Audio could not start. Check your audio device and try again.')
        cleanupSession('error')
      }
    }
  }, [
    apiBaseUrl,
    appendTranscript,
    cleanupSession,
    enqueuePcm24Audio,
    status,
    stopPlayback,
  ])

  const toggleMute = useCallback(() => {
    setIsMuted((prev) => {
      const next = !prev
      if(next)waveRef.current?.setAttribute('points','0,24 252,24')
      isMutedRef.current = next
      return next
    })
  }, [])

  const isSessionActive =
    status === 'connecting' || status === 'listening' || status === 'speaking'

  return (
    <section className="voice-console mt-10 rounded-2xl border border-blue-100 bg-white p-6 shadow-sm shadow-blue-100/60 md:p-8">
      <svg className="voice-wave" viewBox="0 0 252 48" role="img" aria-label="Microphone input waveform"><polyline ref={waveRef} fill="none" stroke="currentColor" strokeWidth="1.5" points="0,24 252,24"/></svg>
      <div className="flex flex-col justify-between gap-4 border-b border-blue-100 pb-5 md:flex-row md:items-center">
        <div>
          <div className="flex items-center gap-2.5">
            <h2 className="text-xl font-semibold text-slate-900">
              Voice librarian
            </h2>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                status === 'listening'
                  ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
                  : status === 'speaking'
                    ? 'bg-purple-50 text-purple-700 ring-1 ring-purple-200'
                    : status === 'connecting'
                      ? 'bg-blue-50 text-blue-700 ring-1 ring-blue-200'
                      : status === 'error'
                        ? 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'
                        : 'bg-slate-100 text-slate-600'
              }`}
            >
              <Radio
                className={`h-3 w-3 ${
                  isSessionActive ? 'animate-pulse' : ''
                }`}
              />
              {status === 'idle' && 'Ready'}
              {status === 'connecting' && 'Connecting...'}
              {status === 'listening' && (isMuted ? 'Muted' : 'Listening')}
              {status === 'speaking' && 'Librarian Speaking'}
              {status === 'error' && 'Error'}
            </span>
          </div>
          <p className="mt-1 text-sm text-slate-500">
            Bidirectional WebSocket (<span className="font-mono text-xs">/ws/voice</span>) ·{' '}
            <span className="font-mono text-xs">{activeModel}</span> · 16 kHz PCM in / 24 kHz PCM out
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {isSessionActive && (
            <button
              type="button"
              onClick={toggleMute}
              className={`inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 text-sm font-medium transition ${
                isMuted
                  ? 'border-amber-300 bg-amber-50 text-amber-800 hover:bg-amber-100'
                  : 'border-blue-200 bg-white text-slate-700 hover:bg-blue-50'
              }`}
            >
              {isMuted ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4 text-blue-600" />}
              {isMuted ? 'Unmute Mic' : 'Mute Mic'}
            </button>
          )}

          {!isSessionActive ? (
            <button
              type="button"
              onClick={() => void startVoiceSession()}
              className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-blue-600 to-purple-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:from-blue-700 hover:to-purple-700"
            >
              <Mic className="h-4 w-4" />
              Start Voice Call
            </button>
          ) : (
            <button
              type="button"
              onClick={() => cleanupSession('idle')}
              className="inline-flex items-center gap-2 rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-700"
            >
              {status === 'connecting' ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <PhoneOff className="h-4 w-4" />
              )}
              End Call
            </button>
          )}
        </div>
      </div>

      {errorMsg && (
        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {activeTool && (
        <div className="mt-4 inline-flex items-center gap-2 rounded-lg border border-purple-200 bg-purple-50 px-3 py-1.5 text-xs font-medium text-purple-700">
          <Wrench className="h-3.5 w-3.5 animate-spin" />
          Checking library database: <span className="font-mono">{activeTool}</span>
        </div>
      )}

      <div className="mt-5 rounded-xl border border-blue-100 bg-slate-50/70 p-4">
        <div className="mb-2 flex items-center justify-between text-xs font-semibold tracking-wide text-slate-500 uppercase">
          <span className="flex items-center gap-1.5">
            <Volume2 className="h-3.5 w-3.5 text-blue-600" />
            Live Voice Transcript
          </span>
          {transcripts.length > 0 && (
            <button
              type="button"
              onClick={() => setTranscripts([])}
              className="font-medium text-blue-600 normal-case hover:text-blue-800"
            >
              Clear
            </button>
          )}
        </div>

        {transcripts.length === 0 ? (
          <p className="py-4 text-center text-sm text-slate-500">
            Click <strong>Start Voice Call</strong> and ask LibraVoice about any book,
            branch, availability count, or shelf location.
          </p>
        ) : (
          <div className="max-h-56 space-y-2.5 overflow-y-auto pr-1 text-sm">
            {transcripts.map((entry) => (
              <div
                key={entry.id}
                className={`rounded-lg px-3 py-2 ${
                  entry.speaker === 'user'
                    ? 'border border-blue-100 bg-blue-50/70 text-slate-800'
                    : entry.speaker === 'librarian'
                      ? 'border border-purple-100 bg-white text-slate-800'
                      : 'text-xs text-slate-500 italic'
                }`}
              >
                {entry.speaker !== 'system' && (
                  <span className="mr-2 text-xs font-semibold uppercase tracking-wide text-blue-700">
                    {entry.speaker === 'user' ? 'You:' : 'LibraVoice:'}
                  </span>
                )}
                <span>{entry.text}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}
