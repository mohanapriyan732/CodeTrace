const LOCAL_API_BASE =
  typeof window !== 'undefined'
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : 'http://127.0.0.1:8000'

const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.PROD ? '' : LOCAL_API_BASE)
).replace(/\/$/, '')

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    credentials: 'include',
    ...options,
  })
  const isJson = res.headers.get('content-type')?.includes('application/json')
  const body = isJson ? await res.json() : await res.text()
  if (!res.ok) {
    const message = typeof body === 'object' && body?.detail ? body.detail : `Request failed (${res.status})`
    throw new Error(message)
  }
  return body
}

export const api = {
  getDemoAccessStatus: () => request('/api/demo/access-status'),
  submitDemoAccess: (code) =>
    request('/api/demo/access', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code }),
    }),
  logoutDemoAccess: () =>
    request('/api/demo/logout', {
      method: 'POST',
    }),
  health: () => request('/health'),
  getDashboardOverview: () => request('/api/dashboard/overview'),
  listSessions: () => request('/api/sessions'),
  createSession: (payload) =>
    request('/api/sessions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getSessionDetail: (sessionId) => request(`/api/sessions/${sessionId}`),
  getSessionCode: (sessionId) => request(`/api/sessions/${sessionId}/code`),
  uploadDocument: (sessionId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return request(`/api/sessions/${sessionId}/documents`, {
      method: 'POST',
      body: formData,
    })
  },
  submitCode: (sessionId, code, language) =>
    request(`/api/sessions/${sessionId}/code`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, language }),
    }),
  generateViva: (sessionId, { focusConcept = null, language = null } = {}) =>
    request(`/api/sessions/${sessionId}/viva/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        focus_concept: focusConcept || null,
        language: language || null,
      }),
    }),
  evaluateAnswer: (sessionId, { questionId, studentAnswer, language = null }) =>
    request(`/api/sessions/${sessionId}/viva/evaluate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question_id: questionId,
        student_answer: studentAnswer,
        language: language || null,
      }),
    }),
  requestHint: (sessionId, { questionId, studentAnswer = '', language = null }) =>
    request(`/api/sessions/${sessionId}/viva/hint`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question_id: questionId,
        student_answer: studentAnswer || null,
        language: language || null,
      }),
    }),
  listReplayScenarios: () => request('/api/replay/scenarios'),
  getReplayScenario: (scenarioId) => request(`/api/replay/scenarios/${scenarioId}`),
  analyzeSessionReplay: (sessionId, language = null) =>
    request('/api/replay/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId, language }),
    }),
}
