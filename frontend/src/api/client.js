const LOCAL_API_BASE =
  typeof window !== 'undefined'
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : 'http://127.0.0.1:8000'

const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  LOCAL_API_BASE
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
    const err = new Error(message)
    err.status = res.status
    err.detail = typeof body === 'object' ? body?.detail : null
    throw err
  }
  return body
}

export const api = {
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
  updateSessionMetadata: (sessionId, payload) =>
    request(`/api/sessions/${sessionId}/metadata`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateSessionLanguage: (sessionId, language) =>
    request(`/api/sessions/${sessionId}/language`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ language }),
    }),
  deleteSession: (sessionId) =>
    request(`/api/sessions/${sessionId}`, { method: 'DELETE' }),
  uploadDocument: (sessionId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return request(`/api/sessions/${sessionId}/documents`, {
      method: 'POST',
      body: formData,
    })
  },
  ingestTextMaterial: (sessionId, { title, text }) =>
    request(`/api/sessions/${sessionId}/documents/text`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, text }),
    }),
  deleteDocument: (sessionId, documentId) =>
    request(`/api/sessions/${sessionId}/documents/${documentId}`, { method: 'DELETE' }),
  getStudyTopics: (sessionId) => request(`/api/sessions/${sessionId}/study/topics`),
  refreshStudyTopics: (sessionId, documentId = null, options = {}) =>
    request(
      `/api/sessions/${sessionId}/study/topics/refresh${documentId ? `?document_id=${encodeURIComponent(documentId)}` : ''}${options.force ? `${documentId ? '&' : '?'}force=true` : ''}`,
      { method: 'POST' },
    ),
  updateStudyTopic: (sessionId, topicId, payload) =>
    request(`/api/sessions/${sessionId}/study/topics/${topicId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  generateStudyQuestion: (sessionId, payload = {}) =>
    request(`/api/sessions/${sessionId}/study/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        topic_id: payload.topicId || null,
        concept: payload.concept || null,
        question_type: payload.questionType || null,
        difficulty: payload.difficulty || null,
        language: payload.language || null,
        focus_weak: Boolean(payload.focusWeak),
        review_id: payload.reviewId || null,
      }),
    }),
  evaluateStudyAnswer: (sessionId, { questionId, studentAnswer, language = null, repairOfAttemptId = null }) =>
    request(`/api/sessions/${sessionId}/study/evaluate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question_id: questionId,
        student_answer: studentAnswer,
        language,
        repair_of_attempt_id: repairOfAttemptId,
      }),
    }),
  createRepairQuestion: (sessionId, { attemptId, language = null }) =>
    request(`/api/sessions/${sessionId}/study/repair`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ attempt_id: attemptId, language }),
    }),
  askStudyMaterial: (sessionId, { question, language = null }) =>
    request(`/api/sessions/${sessionId}/study/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, language }),
    }),
  getStudyReviews: (sessionId) => request(`/api/sessions/${sessionId}/study/reviews`),
  getReviews: () => request('/api/reviews'),
  fastForwardReview: (reviewId) => request(`/api/reviews/${reviewId}/fast-forward`, { method: 'POST' }),
  getStudyReceipt: (sessionId, language = null) =>
    request(`/api/sessions/${sessionId}/study/receipt${language ? `?language=${language}` : ''}`),
  submitCode: (sessionId, code, language, confirmLanguageMismatch = false) =>
    request(`/api/sessions/${sessionId}/code`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, language, confirm_language_mismatch: confirmLanguageMismatch }),
    }),
  generateViva: (sessionId, { focusConcept = null, language = null, reviewId = null } = {}) =>
    request(`/api/sessions/${sessionId}/viva/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        focus_concept: focusConcept || null,
        language: language || null,
        review_id: reviewId || null,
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
