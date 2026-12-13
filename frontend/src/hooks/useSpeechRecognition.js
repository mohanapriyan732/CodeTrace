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

function mediaErrorCode(error) {
  if (error?.name === 'NotAllowedError' || error?.name === 'SecurityError') return 'not-allowed'
  if (error?.name === 'NotFoundError' || error?.name === 'NotReadableError') return 'audio-capture'
  return 'audio-capture'
}

const PERMISSION_ERROR_CODES = new Set(['not-allowed', 'audio-capture', 'speech-blocked'])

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
  const [requesting, setRequesting] = useState(false)
  const [interim, setInterim] = useState('')
  const [errorCode, setErrorCode] = useState(null)
  const [permissionState, setPermissionState] = useState('unknown')
  const recognitionRef = useRef(null)
  const finalizedRef = useRef(new Set())
  const languageRef = useRef(language)
  const finalCallbackRef = useRef(onFinalTranscript)
  const attemptRef = useRef(0)
  const requestingRef = useRef(false)
  const microphoneGrantedRef = useRef(false)

  useEffect(() => {
    finalCallbackRef.current = onFinalTranscript
  }, [onFinalTranscript])

  const queryPermission = useCallback(async () => {
    if (typeof navigator === 'undefined' || !navigator.permissions?.query) return 'unknown'
    try {
      const status = await navigator.permissions.query({ name: 'microphone' })
      return status.state || 'unknown'
    } catch {
      // Firefox/Safari may not support querying the microphone permission.
      return 'unknown'
    }
  }, [])

  // Keep the displayed permission state fresh when the user changes site settings.
  useEffect(() => {
    if (typeof navigator === 'undefined' || !navigator.permissions?.query) return undefined
    let cancelled = false
    let statusObject = null

    const handleChange = () => {
      if (cancelled || !statusObject) return
      const next = statusObject.state || 'unknown'
      setPermissionState(next)
      microphoneGrantedRef.current = next === 'granted'
      if (next === 'granted') {
        setErrorCode((current) => (PERMISSION_ERROR_CODES.has(current) ? null : current))
      }
    }

    navigator.permissions
      .query({ name: 'microphone' })
      .then((status) => {
        if (cancelled) return
        statusObject = status
        setPermissionState(status.state || 'unknown')
        status.addEventListener?.('change', handleChange)
      })
      .catch(() => {
        if (!cancelled) setPermissionState('unknown')
      })

    return () => {
      cancelled = true
      statusObject?.removeEventListener?.('change', handleChange)
    }
  }, [])

  const stop = useCallback(() => {
    // Invalidate any pending permission request so it cannot start later.
    attemptRef.current += 1
    requestingRef.current = false
    setRequesting(false)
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

  const beginRecognition = useCallback(
    (Recognition) => {
      const recognition = new Recognition()
      recognition.continuous = true
      recognition.interimResults = true
      recognition.lang = speechLanguage(languageRef.current)
      finalizedRef.current = new Set()

      recognition.onstart = () => {
        setListening(true)
        setErrorCode(null)
      }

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
        const code = event.error || 'recognition-error'
        setListening(false)
        setInterim('')
        if (code === 'aborted') return
        if (code === 'not-allowed') {
          queryPermission().then((state) => {
            setPermissionState(state)
            // Granted microphone + not-allowed means the speech service/policy
            // blocked recognition, not that the user denied the microphone.
            setErrorCode(state === 'granted' ? 'speech-blocked' : 'not-allowed')
          })
          return
        }
        setErrorCode(code)
      }

      recognition.onend = () => {
        setListening(false)
        setInterim('')
        if (recognitionRef.current === recognition) recognitionRef.current = null
      }

      recognitionRef.current = recognition
      try {
        recognition.start()
      } catch (error) {
        recognitionRef.current = null
        setErrorCode(error?.name === 'NotAllowedError' ? 'not-allowed' : 'recognition-error')
      }
    },
    [queryPermission],
  )

  const start = useCallback(async () => {
    if (requestingRef.current) return
    const Recognition = getSpeechRecognition()
    if (!Recognition) {
      setSupported(false)
      return
    }
    setSupported(true)
    if (typeof window !== 'undefined' && window.isSecureContext === false) {
      setErrorCode('insecure-context')
      return
    }

    const attempt = attemptRef.current + 1
    attemptRef.current = attempt
    requestingRef.current = true
    setRequesting(true)
    setErrorCode(null)
    setInterim('')

    try {
      const state = await queryPermission()
      if (attempt !== attemptRef.current) return
      setPermissionState(state)
      if (state === 'granted') microphoneGrantedRef.current = true

      // Ask the browser for real microphone access when permission is not
      // already granted. This also recovers after a settings change without
      // requiring a page refresh in browsers that update the permission.
      if (!microphoneGrantedRef.current && navigator.mediaDevices?.getUserMedia) {
        let stream = null
        try {
          stream = await navigator.mediaDevices.getUserMedia({ audio: true })
          microphoneGrantedRef.current = true
        } catch (error) {
          if (attempt !== attemptRef.current) return
          microphoneGrantedRef.current = false
          setErrorCode(mediaErrorCode(error))
          return
        } finally {
          stream?.getTracks?.().forEach((track) => track.stop())
        }
        if (attempt !== attemptRef.current) return
        setPermissionState('granted')
      }

      beginRecognition(Recognition)
    } finally {
      if (attempt === attemptRef.current) {
        requestingRef.current = false
        setRequesting(false)
      }
    }
  }, [beginRecognition, queryPermission])

  const toggle = useCallback(() => {
    if (requestingRef.current) return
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
      attemptRef.current += 1
      const recognition = recognitionRef.current
      if (recognition) {
        recognition.onend = null
        recognition.onresult = null
        recognition.onerror = null
        try {
          recognition.abort()
        } catch {
          // Already stopped.
        }
        recognitionRef.current = null
      }
    },
    [],
  )

  return {
    supported,
    listening,
    requesting,
    interim,
    errorCode,
    permissionState,
    start,
    stop,
    toggle,
  }
}
