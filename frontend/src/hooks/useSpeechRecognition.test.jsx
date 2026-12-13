// @vitest-environment jsdom
import { act } from 'react-dom/test-utils'
import { createRoot } from 'react-dom/client'
import { useState } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { appendTranscript, useSpeechRecognition } from './useSpeechRecognition'

class FakeRecognition {
  static instances = []

  constructor() {
    this.continuous = false
    this.interimResults = false
    this.lang = ''
    this.stopped = 0
    this.aborted = 0
    FakeRecognition.instances.push(this)
  }

  start() {
    this.onstart?.()
  }

  stop() {
    this.stopped += 1
    this.onend?.()
  }

  abort() {
    this.aborted += 1
  }

  emit(finalText, interimText = '') {
    const final = { isFinal: true, 0: { transcript: finalText }, length: 1 }
    const interim = { isFinal: false, 0: { transcript: interimText }, length: 1 }
    const results = [final]
    if (interimText) results.push(interim)
    this.onresult?.({ resultIndex: 0, results })
  }
}

function Harness({ language, onValue }) {
  const [value, setValue] = useState('typed')
  const speech = useSpeechRecognition({
    language,
    onFinalTranscript: (text) => {
      setValue((current) => {
        const next = appendTranscript(current, text)
        onValue(next)
        return next
      })
    },
  })
  return (
    <div>
      <span data-testid="value">{value}</span>
      <span data-testid="interim">{speech.interim}</span>
      <span data-testid="status">{speech.listening ? 'listening' : 'idle'}</span>
      <span data-testid="requesting">{speech.requesting ? 'requesting' : 'ready'}</span>
      <span data-testid="error">{speech.errorCode || ''}</span>
      <button type="button" onClick={speech.toggle}>
        mic
      </button>
    </div>
  )
}

let container
let root

beforeEach(() => {
  FakeRecognition.instances = []
  window.SpeechRecognition = FakeRecognition
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  globalThis.IS_REACT_ACT_ENVIRONMENT = true
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  delete window.SpeechRecognition
  delete navigator.mediaDevices
  delete navigator.permissions
})

async function clickMic() {
  await act(async () => {
    container.querySelector('button').click()
    await Promise.resolve()
    await Promise.resolve()
  })
}

describe('useSpeechRecognition', () => {
  it('appends final speech to typed text, previews interim text and stops cleanly', async () => {
    const values = []
    act(() => root.render(<Harness language="en" onValue={(v) => values.push(v)} />))
    await clickMic()
    const recognition = FakeRecognition.instances[0]
    expect(recognition.continuous).toBe(true)
    expect(recognition.interimResults).toBe(true)
    expect(recognition.lang).toBe('en-US')
    expect(container.querySelector('[data-testid="status"]').textContent).toBe('listening')

    act(() => recognition.emit('spoken words', 'partial'))
    expect(container.querySelector('[data-testid="value"]').textContent).toBe('typed spoken words')
    expect(container.querySelector('[data-testid="interim"]').textContent).toBe('partial')
    expect(values).toEqual(['typed spoken words'])

    // Re-emitting the same final result index must not duplicate text.
    act(() => recognition.emit('spoken words'))
    expect(container.querySelector('[data-testid="value"]').textContent).toBe('typed spoken words')

    act(() => container.querySelector('button').click())
    expect(recognition.stopped).toBe(1)
    expect(container.querySelector('[data-testid="status"]').textContent).toBe('idle')
  })

  it('recreates recognition with the new language and aborts on unmount', async () => {
    act(() => root.render(<Harness language="en" onValue={() => {}} />))
    await clickMic()
    const first = FakeRecognition.instances[0]
    act(() => first.stop())

    act(() => root.render(<Harness language="ta" onValue={() => {}} />))
    await clickMic()
    const second = FakeRecognition.instances[1]
    expect(second.lang).toBe('ta-IN')

    act(() => root.unmount())
    expect(second.aborted).toBeGreaterThanOrEqual(1)
    root = createRoot(container)
  })

  it('recovers from a denied permission after browser settings change', async () => {
    const listeners = new Set()
    const permission = {
      state: 'denied',
      addEventListener: (_name, listener) => listeners.add(listener),
      removeEventListener: (_name, listener) => listeners.delete(listener),
    }
    Object.defineProperty(navigator, 'permissions', {
      configurable: true,
      value: { query: vi.fn().mockResolvedValue(permission) },
    })
    const getUserMedia = vi.fn().mockRejectedValue(
      Object.assign(new Error('denied'), { name: 'NotAllowedError' }),
    )
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia },
    })

    act(() => root.render(<Harness language="en" onValue={() => {}} />))
    await clickMic()

    expect(getUserMedia).toHaveBeenCalledTimes(1)
    expect(FakeRecognition.instances).toHaveLength(0)
    expect(container.querySelector('[data-testid="error"]').textContent).toBe('not-allowed')

    // The user changes the browser setting to Allow; the Permissions API emits change.
    permission.state = 'granted'
    act(() => listeners.forEach((listener) => listener()))
    expect(container.querySelector('[data-testid="error"]').textContent).toBe('')

    await clickMic()
    expect(getUserMedia).toHaveBeenCalledTimes(1) // already granted: no second prompt
    expect(FakeRecognition.instances).toHaveLength(1)
  })

  it('distinguishes a blocked speech service from a denied microphone', async () => {
    const permission = {
      state: 'granted',
      addEventListener: () => {},
      removeEventListener: () => {},
    }
    Object.defineProperty(navigator, 'permissions', {
      configurable: true,
      value: { query: vi.fn().mockResolvedValue(permission) },
    })

    act(() => root.render(<Harness language="en" onValue={() => {}} />))
    await clickMic()
    const recognition = FakeRecognition.instances[0]
    await act(async () => {
      recognition.onerror?.({ error: 'not-allowed' })
      await Promise.resolve()
      await Promise.resolve()
    })
    expect(container.querySelector('[data-testid="error"]').textContent).toBe('speech-blocked')
  })
})
