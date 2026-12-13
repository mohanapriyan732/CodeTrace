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

function deferred() {
  let resolve
  let reject
  const promise = new Promise((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

const missingTopicsResponse = {
  session_id: 's1',
  topics: [],
  documents: [
    { id: 'd1', filename: 'biology.pdf', page_count: 3, chunk_count: 2, source_type: 'pdf' },
  ],
  note: 'Material is indexed, but its topic map has not been generated yet. Retry topic extraction.',
  topic_status: 'missing',
}

const recoveredTopicsResponse = {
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
  documents: missingTopicsResponse.documents,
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

function findButton(text) {
  return Array.from(container.querySelectorAll('button')).find((b) => b.textContent.includes(text))
}

beforeEach(() => {
  vi.clearAllMocks()
  api.getSessionDetail.mockResolvedValue(sessionDetail)
  api.getStudyTopics.mockResolvedValue({ topics: [], documents: [], note: null, topic_status: 'no_material' })
  api.getStudyReviews.mockResolvedValue({ items: [], due_count: 0, mastery_explanation: '' })
  api.refreshStudyTopics.mockResolvedValue({ topics: [], documents: [], note: null, topic_status: 'ready' })
})

afterEach(() => {
  act(() => {
    root?.unmount()
  })
  container?.remove()
})

describe('StudyPage topic-map recovery', () => {
  it('auto-extracts topics once when a material exists without a topic map', async () => {
    let resolveRefresh
    api.getStudyTopics.mockResolvedValue(missingTopicsResponse)
    api.refreshStudyTopics.mockReturnValue(
      new Promise((res) => {
        resolveRefresh = res
      }),
    )

    render(<StudyPage sessionId="s1" />)
    await flush()

    expect(api.refreshStudyTopics).toHaveBeenCalledTimes(1)
    expect(api.refreshStudyTopics).toHaveBeenCalledWith('s1')
    expect(container.textContent).toContain('Extracting topics from your saved material…')

    await act(async () => {
      resolveRefresh(recoveredTopicsResponse)
    })
    await flush()

    expect(container.textContent).toContain('Photosynthesis')
    expect(container.textContent).not.toContain('Topics are not ready')
  })

  it('shows a retry affordance and recovers when automatic extraction fails', async () => {
    api.getStudyTopics.mockResolvedValue(missingTopicsResponse)
    api.refreshStudyTopics.mockRejectedValue(new Error('provider unavailable'))

    render(<StudyPage sessionId="s1" />)
    await flush()

    expect(container.textContent).toContain('Topics are not ready')
    expect(container.textContent).toContain('Retry topic extraction')
    expect(findButton('Retry topic extraction')).toBeTruthy()

    api.refreshStudyTopics.mockResolvedValue(recoveredTopicsResponse)
    await act(async () => {
      findButton('Retry topic extraction')?.click()
    })
    await flush()

    expect(api.refreshStudyTopics).toHaveBeenLastCalledWith('s1', null, { force: true })
    expect(container.textContent).toContain('Photosynthesis')
  })

  it('recovers from topic_status=missing even when the topics document list is empty', async () => {
    api.getSessionDetail.mockResolvedValue({ ...sessionDetail, documents: missingTopicsResponse.documents })
    api.getStudyTopics.mockResolvedValue({ ...missingTopicsResponse, documents: [] })
    api.refreshStudyTopics.mockResolvedValue(recoveredTopicsResponse)

    render(<StudyPage sessionId="s1" />)
    await flush()

    expect(api.refreshStudyTopics).toHaveBeenCalledTimes(1)
    expect(api.refreshStudyTopics).toHaveBeenCalledWith('s1')
    expect(container.textContent).toContain('Photosynthesis')
  })

  it('does not run two initial loads under StrictMode', async () => {
    render(
      <React.StrictMode>
        <StudyPage sessionId="s1" />
      </React.StrictMode>,
    )
    await flush()

    expect(api.getSessionDetail).toHaveBeenCalledTimes(1)
    expect(api.getStudyTopics).toHaveBeenCalledTimes(1)
    expect(api.getStudyReviews).toHaveBeenCalledTimes(1)
  })

  it('does not auto-refresh when the material already has topics', async () => {
    api.getStudyTopics.mockResolvedValue(recoveredTopicsResponse)

    render(<StudyPage sessionId="s1" />)
    await flush()

    expect(api.refreshStudyTopics).not.toHaveBeenCalled()
    expect(container.textContent).toContain('Photosynthesis')
  })
})
