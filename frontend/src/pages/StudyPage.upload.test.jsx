// @vitest-environment jsdom
import React, { act } from 'react'
import { createRoot } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../api/client', () => ({
  api: {
    getSessionDetail: vi.fn(),
    getStudyTopics: vi.fn(),
    getStudyReviews: vi.fn(),
    refreshStudyTopics: vi.fn(),
    updateStudyTopic: vi.fn(),
    generateStudyQuestion: vi.fn(),
    evaluateStudyAnswer: vi.fn(),
    createRepairQuestion: vi.fn(),
    askStudyMaterial: vi.fn(),
    getStudyReceipt: vi.fn(),
    uploadDocument: vi.fn(),
    ingestTextMaterial: vi.fn(),
    deleteDocument: vi.fn(),
  },
}))

import StudyPage from './StudyPage'
import { api } from '../api/client'

globalThis.IS_REACT_ACT_ENVIRONMENT = true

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

const sessionDetail = {
  session: {
    id: 's1',
    subject: 'Biology',
    assignment: 'Photosynthesis',
    programming_language: 'unspecified',
    feedback_language: 'en',
  },
  documents: [],
  latest_code: null,
  questions: [],
  attempts: [],
}

const noMaterial = { topics: [], documents: [], note: null, topic_status: 'no_material' }

const topicsWithDoc = {
  session_id: 's1',
  topics: [
    {
      topic_id: 't1',
      document_id: 'd1',
      document_name: 'biology.pdf',
      title: 'Photosynthesis',
      subject: 'Biology',
      summary: 'Light reactions.',
      concepts: ['Chlorophyll'],
      page_start: 1,
      page_end: 3,
      confidence: 'high',
      source: 'ai',
    },
  ],
  documents: [{ id: 'd1', filename: 'biology.pdf', page_count: 3, chunk_count: 2, source_type: 'pdf' }],
  note: null,
  topic_status: 'ready',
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

async function flush() {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
    await Promise.resolve()
  })
}

beforeEach(() => {
  vi.clearAllMocks()
  api.getSessionDetail.mockResolvedValue(sessionDetail)
  api.getStudyTopics.mockResolvedValue(noMaterial)
  api.getStudyReviews.mockResolvedValue({ items: [], due_count: 0, mastery_explanation: '' })
  api.refreshStudyTopics.mockResolvedValue({ topics: [], documents: [], note: null, topic_status: 'ready' })
})

afterEach(() => {
  act(() => {
    root?.unmount()
  })
  container?.remove()
})

describe('StudyPage in-mode PDF upload', () => {
  it('indexes the uploaded PDF and shows its topics without re-uploading', async () => {
    api.getStudyTopics.mockResolvedValueOnce(noMaterial).mockResolvedValueOnce(topicsWithDoc)
    api.uploadDocument.mockResolvedValue({
      filename: 'biology.pdf',
      page_count: 3,
      chunk_count: 2,
      topic_count: 1,
      detected_metadata: null,
      language_mismatch: null,
    })

    render(<StudyPage sessionId="s1" />)
    await flush()

    const input = container.querySelector('input[type="file"]')
    const file = { name: 'biology.pdf', size: 4096 }
    Object.defineProperty(input, 'files', { value: [file] })
    await act(async () => {
      input.dispatchEvent(new Event('change', { bubbles: true }))
    })
    await flush()

    expect(api.uploadDocument).toHaveBeenCalledWith('s1', file)
    expect(container.textContent).toContain('Indexed biology.pdf: 3 pages, 2 chunks.')
    expect(container.textContent).toContain('Photosynthesis')
  })
})
