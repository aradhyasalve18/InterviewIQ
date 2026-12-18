import { useCallback, useEffect, useState } from 'react'

/** Optional question read-aloud via the browser's SpeechSynthesis (no server involved). */
export function useSpeech() {
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window
  const [speaking, setSpeaking] = useState(false)
  const speak = useCallback((text: string) => {
    if (!supported) return
    window.speechSynthesis.cancel()
    const u = new SpeechSynthesisUtterance(text); u.rate = 0.97
    u.onstart = () => setSpeaking(true); u.onend = () => setSpeaking(false); u.onerror = () => setSpeaking(false)
    window.speechSynthesis.speak(u)
  }, [supported])
  const cancel = useCallback(() => { if (supported) { window.speechSynthesis.cancel(); setSpeaking(false) } }, [supported])
  useEffect(() => cancel, [cancel])
  return { supported, speaking, speak, cancel }
}
