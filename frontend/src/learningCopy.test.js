import { describe, expect, it } from 'vitest'
import { appendTranscript, speechLanguage } from './hooks/useSpeechRecognition'
import { dashboardReviewCopy, formatReviewCountdown } from './learningCopy'

describe('speech helpers', () => {
  it('maps the active learning language to a recognition locale', () => {
    expect(speechLanguage('en')).toBe('en-US')
    expect(speechLanguage('ta')).toBe('ta-IN')
  })

  it('appends finalized speech without losing typed text', () => {
    expect(appendTranscript('I typed this.', 'spoken words')).toBe('I typed this. spoken words')
    expect(appendTranscript('I typed this. ', 'spoken words')).toBe('I typed this. spoken words')
    expect(appendTranscript('', 'spoken words')).toBe('spoken words')
    expect(appendTranscript('Conclusion', '.')).toBe('Conclusion.')
  })
})

describe('spaced repetition copy', () => {
  it('formats countdowns from real timestamps', () => {
    const copy = dashboardReviewCopy.en
    const now = Date.parse('2026-12-13T09:00:00Z')
    expect(formatReviewCountdown('2026-12-13T18:00:00Z', now, copy)).toBe('Returns in less than a day')
    expect(formatReviewCountdown('2026-12-14T10:00:00Z', now, copy)).toBe('Returns in 1 day')
    expect(formatReviewCountdown('2026-12-16T10:00:00Z', now, copy)).toBe('Returns in 3 days')
    expect(formatReviewCountdown('2026-12-12T09:00:00Z', now, copy)).toBe('Overdue by 1 day')
  })

  it('has Tamil labels and stage text', () => {
    const ta = dashboardReviewCopy.ta
    expect(ta.title).toBe('இடைவெளி மீள்பயிற்சி')
    expect(ta.step(2)).toContain('3')
    expect(ta.returnsIn(1)).toBe('1 நாளில் திரும்பும்')
  })
})
