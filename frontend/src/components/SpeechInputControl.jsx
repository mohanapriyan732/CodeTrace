import { useEffect, useRef } from 'react'
import { Mic } from 'lucide-react'
import { appendTranscript, useSpeechRecognition } from '../hooks/useSpeechRecognition'
import { speechCopy, speechErrorMessage } from '../learningCopy'

export default function SpeechInputControl({
  id,
  value,
  onChange,
  language = 'en',
  rows = 4,
  placeholder = '',
  className = '',
  disabled = false,
  resetKey,
  submitting = false,
  secondaryAction = null,
  action = null,
}) {
  const valueRef = useRef(value)
  useEffect(() => {
    valueRef.current = value
  }, [value])

  const copy = speechCopy(language)
  const { supported, listening, requesting, interim, errorCode, toggle } = useSpeechRecognition({
    language,
    onFinalTranscript: (text) => onChange(appendTranscript(valueRef.current, text)),
    resetKey,
    stopSignal: submitting,
  })

  const status = errorCode
    ? speechErrorMessage(errorCode, copy)
    : !supported
      ? copy.unsupported
      : requesting
        ? copy.requesting
        : listening
          ? [copy.listening, interim].filter(Boolean).join(' ')
          : ''
  const statusClass = errorCode || !supported ? 'text-amber-300' : requesting ? 'text-teal-300' : 'text-rose-300'

  return (
    <div className="space-y-1.5">
      <div className="rounded-xl border border-charcoal-700 bg-charcoal-950 focus-within:border-teal-500">
        <textarea
          id={id}
          rows={rows}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder={placeholder}
          className={`w-full resize-y border-0 bg-transparent p-3 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none ${className}`}
        />

        <div className="flex items-center justify-between gap-2 border-t border-charcoal-700/70 px-2 py-1.5">
          <div className="flex min-w-0 items-center gap-2">
            <button
              type="button"
              onClick={toggle}
              disabled={disabled || !supported || requesting}
              aria-pressed={listening}
              aria-label={
                requesting
                  ? copy.requesting
                  : listening
                    ? copy.stop
                    : supported
                      ? copy.speak
                      : `${copy.speak} (${copy.unsupported})`
              }
              title={
                supported
                  ? requesting
                    ? copy.requesting
                    : listening
                      ? copy.stop
                      : copy.speak
                  : copy.unsupported
              }
              className={`relative inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 disabled:cursor-not-allowed disabled:opacity-40 ${
                listening
                  ? 'border-rose-400/50 bg-rose-500/15 text-rose-300 hover:bg-rose-500/20'
                  : requesting
                    ? 'border-teal-500/50 bg-teal-500/10 text-teal-300'
                    : 'border-charcoal-700 bg-charcoal-850/70 text-slate-300 hover:bg-charcoal-800 dark:border-white/10 dark:bg-white/5 dark:hover:bg-white/10'
              }`}
            >
              <Mic size={16} strokeWidth={1.75} />
              {listening || requesting ? (
                <span
                  aria-hidden="true"
                  className={`pointer-events-none absolute inset-0 rounded-full border motion-safe:animate-pulse ${
                    listening ? 'border-rose-400/60' : 'border-teal-400/50'
                  }`}
                />
              ) : null}
            </button>

            {status ? (
              <span
                role={errorCode ? 'alert' : 'status'}
                aria-live="polite"
                title={status}
                className={`min-w-0 truncate text-xs ${statusClass}`}
              >
                {status}
              </span>
            ) : null}
          </div>

          {secondaryAction || action ? (
            <div className="flex shrink-0 items-center gap-1.5">
              {secondaryAction}
              {action}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  )
}
