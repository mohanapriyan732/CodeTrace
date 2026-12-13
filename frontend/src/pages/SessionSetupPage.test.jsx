// @vitest-environment jsdom
import React, { act } from 'react'
import { createRoot } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../api/client', () => ({
  api: {
    createSession: vi.fn(),
    uploadDocument: vi.fn(),
    updateSessionMetadata: vi.fn(),
  },
}))

import SessionSetupPage from './SessionSetupPage'
import { api } from '../api/client'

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

async function flush() {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
    await Promise.resolve()
  })
}

function findButton(text) {
  return Array.from(container.querySelectorAll('button')).find((b) => b.textContent.includes(text))
}

const pdfFile = { name: 'biology.pdf', size: 2048 }

beforeEach(() => {
  vi.clearAllMocks()
})

afterEach(() => {
  act(() => {
    root?.unmount()
  })
  container?.remove()
})

describe('SessionSetupPage home PDF upload', () => {
  it('creates the session, uploads the PDF, and only then lets the user enter Study Mode', async () => {
    const onStudyReady = vi.fn()
    api.createSession.mockResolvedValue({ id: 's1', subject: 'Biology', assignment: 'Photosynthesis' })
    api.uploadDocument.mockResolvedValue({
      document_id: 'd1',
      session_id: 's1',
      filename: 'biology.pdf',
      page_count: 3,
      chunk_count: 2,
      topic_count: 2,
      embedding_provider: 'local-tfidf-ngram',
      pages_preview: [],
      detected_metadata: {
        subject: 'Biology',
        assignment: 'Photosynthesis',
        programming_languages: [],
        concepts: ['Chlorophyll'],
        confidence: 'high',
        notes: [],
      },
      language_mismatch: null,
      session: null,
    })
    api.updateSessionMetadata.mockResolvedValue({})

    render(
      <SessionSetupPage
        onSessionReady={vi.fn()}
        onStudyReady={onStudyReady}
        initialPrefill={{ file: pdfFile }}
      />,
    )

    const form = container.querySelector('form')
    await act(async () => {
      form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
    })
    await flush()

    expect(api.createSession).toHaveBeenCalledTimes(1)
    expect(api.uploadDocument).toHaveBeenCalledWith('s1', pdfFile)
    // The upload has completed, so the result panel (and only then the
    // "Start Study Mode" action) is available.
    expect(container.textContent).toContain('PDF indexed (3 pages, 2 chunks, 2 topics)')
    expect(container.textContent).toContain('Biology')

    const start = findButton('Start Study Mode')
    expect(start).toBeTruthy()
    await act(async () => {
      start?.click()
    })
    await flush()

    expect(api.updateSessionMetadata).toHaveBeenCalledWith('s1', expect.objectContaining({ detected_metadata_confirmed: true }))
    expect(onStudyReady).toHaveBeenCalledWith('s1')
  })
})
