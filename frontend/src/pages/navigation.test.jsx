// @vitest-environment jsdom
import React, { act } from 'react'
import { createRoot } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../api/client', () => ({
  api: {
    getSessionDetail: vi.fn(),
    getStudyTopics: vi.fn(),
    getStudyReviews: vi.fn(),
    getDashboardOverview: vi.fn(),
    listSessions: vi.fn(),
    getReviews: vi.fn(),
    deleteSession: vi.fn(),
    updateSessionLanguage: vi.fn(),
  },
}))

import App from '../App'
import StudyPage from './StudyPage'
import DashboardPage from './DashboardPage'
import { api } from '../api/client'

globalThis.IS_REACT_ACT_ENVIRONMENT = true

// jsdom does not implement matchMedia; NoevantaLogo reads a reduced-motion query.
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
    document_count: 0,
    code_submitted: false,
  },
  documents: [],
  latest_code: null,
  questions: [],
  attempts: [],
  mastery: [],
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
  })
}

beforeEach(() => {
  vi.clearAllMocks()
  api.getSessionDetail.mockResolvedValue(sessionDetail)
  api.getStudyTopics.mockResolvedValue({ topics: [], documents: [] })
  api.getStudyReviews.mockResolvedValue({ items: [] })
  api.getReviews.mockResolvedValue({
    due: [],
    upcoming: [],
    active_count: 0,
    due_count: 0,
    mastered_count: 0,
    server_now: new Date().toISOString(),
    demo_tools_enabled: false,
  })
  api.listSessions.mockResolvedValue([])
  api.getDashboardOverview.mockResolvedValue({
    total_sessions: 0,
    total_documents: 0,
    total_questions: 0,
    total_attempts: 0,
    total_study_attempts: 0,
    repaired_misconceptions: 0,
    status_breakdown: { MASTERED: 0, PARTIAL: 0, MISCONCEPTION: 0 },
    study_status_breakdown: { MASTERED: 0, PARTIAL: 0, MISCONCEPTION: 0 },
    average_mastery: null,
    top_concepts: [],
  })
  window.history.replaceState({}, '', '/')
  window.localStorage.clear()
})

afterEach(() => {
  act(() => {
    root?.unmount()
  })
  container?.remove()
})

describe('Study Mode navigation', () => {
  it('loads the session detail exactly once when entering Study Mode', async () => {
    window.history.replaceState({}, '', '/study/s1')
    window.localStorage.setItem('codetrace_active_session', 's1')

    render(<App />)
    await flush()

    expect(api.getSessionDetail).toHaveBeenCalledTimes(1)
    expect(api.getSessionDetail).toHaveBeenCalledWith('s1')
    expect(api.getStudyTopics).toHaveBeenCalledTimes(1)
    expect(api.getStudyReviews).toHaveBeenCalledTimes(1)
  })

  it('reports an inaccessible session instead of rendering stale data', async () => {
    const onInvalidSession = vi.fn()
    const error = new Error('Session not found.')
    error.status = 404
    api.getSessionDetail.mockRejectedValue(error)

    render(<StudyPage sessionId="missing" onInvalidSession={onInvalidSession} />)
    await flush()

    expect(onInvalidSession).toHaveBeenCalledTimes(1)
  })
})

describe('Dashboard loading', () => {
  it('renders the page shell immediately, before any request resolves', () => {
    api.getDashboardOverview.mockReturnValue(new Promise(() => {}))
    api.listSessions.mockReturnValue(new Promise(() => {}))
    api.getReviews.mockReturnValue(new Promise(() => {}))

    render(<DashboardPage onOpenSession={() => {}} onOpenStudy={() => {}} onNavigate={() => {}} onReviewNow={() => {}} />)

    expect(container.textContent).toContain('Student & Mastery Dashboard')
    expect(container.textContent).not.toContain('Loading dashboard metrics...')
  })

  it('keeps sessions visible when the metrics request fails', async () => {
    api.getDashboardOverview.mockRejectedValue(new Error('metrics unavailable'))
    api.listSessions.mockResolvedValue([
      {
        id: 's1',
        subject: 'Biology',
        assignment: 'Photosynthesis',
        programming_language: 'unspecified',
        feedback_language: 'en',
        document_count: 2,
      },
    ])

    render(<DashboardPage onOpenSession={() => {}} onOpenStudy={() => {}} onNavigate={() => {}} onReviewNow={() => {}} />)
    await flush()

    expect(container.textContent).toContain('metrics unavailable')
    expect(container.textContent).toContain('Photosynthesis')
    // No fabricated metric values while the metrics request is failing.
    expect(container.textContent).not.toContain('Indexed Materials')
  })

  it('renders sessions and reviews independently of slow metrics', async () => {
    let resolveOverview
    api.getDashboardOverview.mockReturnValue(
      new Promise((resolve) => {
        resolveOverview = resolve
      }),
    )
    api.listSessions.mockResolvedValue([
      {
        id: 's1',
        subject: 'Biology',
        assignment: 'Photosynthesis',
        programming_language: 'unspecified',
        feedback_language: 'en',
        document_count: 1,
      },
    ])

    render(<DashboardPage onOpenSession={() => {}} onOpenStudy={() => {}} onNavigate={() => {}} onReviewNow={() => {}} />)
    await flush()

    expect(container.textContent).toContain('Photosynthesis')
    expect(container.textContent).not.toContain('Indexed Materials')

    await act(async () => {
      resolveOverview({
        total_sessions: 1,
        total_documents: 1,
        total_questions: 0,
        total_attempts: 0,
        total_study_attempts: 0,
        repaired_misconceptions: 0,
        status_breakdown: { MASTERED: 0, PARTIAL: 0, MISCONCEPTION: 0 },
        study_status_breakdown: { MASTERED: 0, PARTIAL: 0, MISCONCEPTION: 0 },
        average_mastery: null,
        top_concepts: [],
      })
      await Promise.resolve()
    })

    expect(container.textContent).toContain('Indexed Materials')
  })
})
