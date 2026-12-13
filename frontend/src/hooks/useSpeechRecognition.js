import { useCallback, useEffect, useRef, useState } from 'react'

export function getSpeechRecognition() {
  if (typeof window === 'undefined') return null
  return window.SpeechRecognition || window.webkitSpeechRecognition || null
}

export function speechLanguage(language) {
  return language === 'ta' ? 'ta-IN' : 'en-US'
}

export function appendTranscript(existing, addition) {
  const clean = (addition || '').replace(/\s+/g, ' ').trim()
  if (!clean) return existing
  const base = existing || ''
  if (!base.trim()) return clean
  if (/[\s\n]$/.test(base) || /^[.,!?;:)]/.test(clean)) return `${base}${clean}`
  return `${base} ${clean}`
}

/**
 * Browser-native speech recognition shared by Study Mode and Programming Viva.
 * Audio never leaves the browser through our backend; no audio is stored.
 */
export function useSpeechRecognition({
  language = 'en',
  onFinalTranscript,
  resetKey,
  stopSignal = false,
} = {}) {
  const [supported, setSupported] = useState(() => Boolean(getSpeechRecognition()))
  const [listening, setListening] = useState(false)
  const [interim, setInterim] = useState('')
  const [errorCode, setErrorCode] = useState(null)
  const recognitionRef = useRef(null)
  const finalizedRef = useRef(new Set())
  const languageRef = useRef(language)
  const finalCallbackRef = useRef(onFinalTranscript)

  useEffect(() => {
    finalCallbackRef.current = onFinalTranscript
  }, [onFinalTranscript])

  const stop = useCallback(() => {
    const recognition = recognitionRef.current
    if (recognition) {
      try {
        recognition.stop()
      } catch {
        // Recognition may already be stopped by the browser.
      }
    }
    setInterim('')
  }, [])

  const start = useCallback(() => {
    const Recognition = getSpeechRecognition()
    if (!Recognition) {
      setSupported(false)
      return
    }
    setSupported(true)
    setErrorCode(null)
    setInterim('')
    finalizedRef.current = new Set()

    const recognition = new Recognition()
    recognition.continuous = true
    recognition.interimResults = true
    recognition.lang = speechLanguage(languageRef.current)

    recognition.onstart = () => setListening(true)

    recognition.onresult = (event) => {
      let interimText = ''
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const result = event.results[index]
        const transcript = result[0]?.transcript || ''
        if (result.isFinal) {
          if (!finalizedRef.current.has(index)) {
            finalizedRef.current.add(index)
            finalCallbackRef.current?.(transcript)
          }
        } else {
          interimText += transcript
        }
      }
      setInterim(interimText)
    }

    recognition.onerror = (event) => {
      if (event.error !== 'aborted') setErrorCode(event.error || 'recognition-error')
      setListening(false)
      setInterim('')
    }

    recognition.onend = () => {
      setListening(false)
      setInterim('')
      if (recognitionRef.current === recognition) recognitionRef.current = null
    }

    recognitionRef.current = recognition
    try {
      recognition.start()
    } catch {
      recognitionRef.current = null
      setErrorCode('recognition-error')
      setListening(false)
    }
  }, [])

  const toggle = useCallback(() => {
    if (recognitionRef.current) stop()
    else start()
  }, [start, stop])

  // Language changes stop the current instance; the next start uses the new language.
  useEffect(() => {
    languageRef.current = language
    if (recognitionRef.current) stop()
  }, [language, stop])

  useEffect(() => {
    if (stopSignal) stop()
  }, [stopSignal, stop])

  useEffect(() => {
    stop()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resetKey])

  useEffect(
    () => () => {
      const recognition = recognitionRef.current
      if (!recognition) return
      recognition.onend = null
      recognition.onresult = null
      recognition.onerror = null
      try {
        recognition.abort()
      } catch {
        // Already stopped.
      }
      recognitionRef.current = null
    },
    [],
  )

  return { supported, listening, interim, errorCode, start, stop, toggle }
}
