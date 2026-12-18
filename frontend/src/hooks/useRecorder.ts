import { useCallback, useEffect, useRef, useState } from 'react'

/** Microphone recording with MediaRecorder. Returns the audio Blob via onStop. */
export function useRecorder(onStop: (blob: Blob) => void, maxSeconds = 180) {
  const [recording, setRecording] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const rec = useRef<MediaRecorder | null>(null)
  const chunks = useRef<Blob[]>([])
  const timer = useRef<number>()
  const supported = typeof window !== 'undefined' && !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== 'undefined'

  const stop = useCallback(() => { if (rec.current && rec.current.state !== 'inactive') rec.current.stop() }, [])
  const start = useCallback(async () => {
    setError(null)
    if (!supported) { setError('This browser does not support audio recording. Type your answer instead.'); return }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mime = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4'].find((m) => MediaRecorder.isTypeSupported(m))
      const r = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined)
      chunks.current = []
      r.ondataavailable = (e) => e.data.size && chunks.current.push(e.data)
      r.onstop = () => {
        stream.getTracks().forEach((t) => t.stop()); window.clearInterval(timer.current); setRecording(false)
        onStop(new Blob(chunks.current, { type: r.mimeType || 'audio/webm' }))
      }
      r.start(); rec.current = r; setSeconds(0); setRecording(true)
      timer.current = window.setInterval(() => setSeconds((s) => { if (s + 1 >= maxSeconds) stop(); return s + 1 }), 1000)
    } catch { setError('Microphone access was blocked. Allow it in the browser address bar, or type your answer.') }
  }, [supported, onStop, maxSeconds, stop])
  useEffect(() => () => { window.clearInterval(timer.current); rec.current?.state === 'recording' && rec.current.stop() }, [])
  return { recording, seconds, error, supported, start, stop }
}
