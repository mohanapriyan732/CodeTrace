// @vitest-environment jsdom
import React, { act } from 'react'
import { createRoot } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import Navbar from './Navbar'

if (!window.matchMedia) {
  window.matchMedia = (query) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false,
  })
}

let container
let root

function render(element) {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  act(() => {
    root.render(element)
  })
}

function languageButton() {
  return Array.from(container.querySelectorAll('button')).find(
    (button) => button.getAttribute('aria-label') === 'Navigation language' || button.getAttribute('aria-label') === 'வழிசெலுத்தல் மொழி',
  )
}

beforeEach(() => {
  window.localStorage.clear()
})

afterEach(() => {
  act(() => {
    root?.unmount()
  })
  container?.remove()
})

describe('Navbar language toggle', () => {
  it('switches navigation labels to Tamil and back to English', () => {
    render(<Navbar route="landing" onNavigate={vi.fn()} activeSessionId={null} />)

    expect(container.textContent).toContain('Study Mode')
    expect(container.textContent).toContain('Dashboard')

    act(() => {
      languageButton()?.click()
    })
    expect(container.textContent).toContain('படிப்பு பயன்முறை')
    expect(container.textContent).toContain('கட்டுப்பாட்டகம்')
    expect(container.textContent).not.toContain('Study Mode')
    expect(window.localStorage.getItem('noevanta_ui_language')).toBe('ta')

    act(() => {
      languageButton()?.click()
    })
    expect(container.textContent).toContain('Study Mode')
    expect(container.textContent).not.toContain('படிப்பு பயன்முறை')
    expect(window.localStorage.getItem('noevanta_ui_language')).toBe('en')
  })
})
