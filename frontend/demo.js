// Noevanta production demo recorder.
//
// Runs against the real deployed frontend and the real production API.
// No route interception, no mocked data, no credentials, no source changes.
//
// Usage: node demo.js
//   DEMO_BASE_URL  override the frontend URL
//   DEMO_PDF       override the PDF used for the upload scene
//   DEMO_HEADLESS  set to 1 to run without a visible window (not for recording)

import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const BASE_URL = (process.env.DEMO_BASE_URL || 'https://codetrace-frontend-one.vercel.app').replace(/\/$/, '')
const PDF_PATH = process.env.DEMO_PDF || path.resolve(here, '..', 'demo_dsa_binary_search_notes.pdf')
const OUTPUT_DIR = path.join(here, 'demo-output')
const SHOT_DIR = path.join(here, 'screenshots')
const REPORT_PATH = path.join(here, 'recording-report.md')

fs.mkdirSync(OUTPUT_DIR, { recursive: true })
fs.mkdirSync(SHOT_DIR, { recursive: true })

if (!fs.existsSync(PDF_PATH)) {
  console.error(`[demo] PDF not found: ${PDF_PATH}`)
  process.exit(1)
}

const startedAt = Date.now()
const elapsed = () => `${((Date.now() - startedAt) / 1000).toFixed(1)}s`
const log = (message) => console.log(`[demo ${elapsed()}] ${message}`)

const completed = []
const notes = []
const apiCalls = []
const consoleErrors = []
let currentStep = 'startup'
let videoPath = ''
let failure = null

function scene(name, detail) {
  completed.push({ name, detail })
  log(`SCENE COMPLETE: ${name}`)
}

// Answers are composed from what the real UI is asking about. Nothing is
// pre-scripted per response and no API payload is altered.
function composeAnswer(questionText, { lineCode = '' } = {}) {
  const text = `${questionText} ${lineCode}`.toLowerCase()
  const parts = []
  if (/mid|overflow|half|midpoint/.test(text)) {
    parts.push(
      'The midpoint is computed as low + (high - low) / 2 rather than (low + high) / 2, because low + high can overflow a fixed-width integer when the array is large, while subtracting first keeps every intermediate value inside the representable range.',
    )
  }
  if (/while|loop|terminat|low <= high|low < high/.test(text)) {
    parts.push(
      'The loop runs while low <= high so that an interval which has shrunk to one element (low == high) is still inspected; using low < high would skip that final candidate. Each iteration either returns or moves a boundary past mid, so the interval strictly shrinks and the loop terminates.',
    )
  }
  if (/sorted|precondition|order|monotonic/.test(text)) {
    parts.push(
      'The precondition is that the array is sorted in monotonic order, because the algorithm discards half of the range based on the comparison at mid. On unsorted input that comparison no longer proves where the target can be, so the result is undefined.',
    )
  }
  if (/boundary|pointer|off-by-one|index|low =|high =|out of range/.test(text)) {
    parts.push(
      'The boundaries move to mid + 1 and mid - 1, never to mid, because arr[mid] has already been compared; keeping mid inside the range would not shrink the interval. Initialising high to len(arr) - 1 keeps both ends inside the array and avoids an out-of-range read.',
    )
  }
  if (/return -1|sentinel|absent|not found|missing/.test(text)) {
    parts.push(
      'When the loop ends without a match the target is absent, so returning -1 gives one consistent sentinel instead of an arbitrary index, and callers must check for it before using the position.',
    )
  }
  if (parts.length === 0) {
    parts.push(
      'Binary search keeps the invariant that the target, if it exists, always lies inside the current [low, high] window. Comparing arr[mid] with the target lets the algorithm discard the half that cannot contain it, so the window halves every iteration and the cost is O(log n) time with O(1) extra space.',
    )
  }
  return `${parts.join(' ')} That invariant is what makes the halving argument safe.`
}

const browser = await chromium.launch({
  headless: process.env.DEMO_HEADLESS === '1',
  slowMo: 120,
  args: ['--disable-features=Translate', '--hide-scrollbars'],
})

const context = await browser.newContext({
  viewport: { width: 1920, height: 1080 },
  screen: { width: 1920, height: 1080 },
  recordVideo: { dir: OUTPUT_DIR, size: { width: 1920, height: 1080 } },
  locale: 'en-US',
  timezoneId: 'Asia/Kolkata',
  colorScheme: 'light',
})

const page = await context.newPage()
page.setDefaultTimeout(120000)
page.setDefaultNavigationTimeout(120000)

page.on('console', (message) => {
  if (message.type() === 'error') consoleErrors.push(message.text().slice(0, 300))
})
page.on('pageerror', (error) => consoleErrors.push(`pageerror: ${String(error.message).slice(0, 300)}`))
page.on('response', (response) => {
  const url = response.url()
  if (!url.includes('/api/') && !url.includes('onrender.com')) return
  apiCalls.push({ method: response.request().method(), path: url.split('?')[0], status: response.status() })
})

async function screenshot(name) {
  const file = path.join(SHOT_DIR, `${name}.png`)
  await page.screenshot({ path: file })
  log(`screenshot ${name}.png`)
}

async function hold(ms) {
  await page.waitForTimeout(ms)
}

async function apiStep(pattern, action, { timeout = 300000 } = {}) {
  const [response] = await Promise.all([
    page.waitForResponse((r) => r.url().includes(pattern), { timeout }),
    action(),
  ])
  log(`${response.request().method()} ${pattern} -> ${response.status()}`)
  if (!response.ok()) throw new Error(`${pattern} returned HTTP ${response.status()}`)
  return response
}

try {
  // ---------------------------------------------------------------- Scene 1
  currentStep = 'landing'
  log(`opening ${BASE_URL}`)
  await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' })
  await page.getByRole('button', { name: 'Start Learning' }).waitFor({ state: 'visible' })
  const title = await page.title()
  if (!/Noevanta/.test(title)) throw new Error(`unexpected page title: ${title}`)
  await page.mouse.move(960, 1000)
  await screenshot('01-landing')
  await hold(8000)
  scene('Scene 1 — Landing page', `deployed app at ${BASE_URL}`)

  // ---------------------------------------------------------------- Scene 2
  currentStep = 'upload-pdf'
  await page.getByRole('button', { name: 'Start Learning' }).click()
  await page.getByRole('heading', { name: 'New Study Session' }).waitFor()
  await page.getByPlaceholder('e.g. Database Management Systems').fill('Data Structures & Algorithms')
  await page.getByPlaceholder('e.g. SQL Joins / React Hooks').fill('Binary Search')
  await page.getByLabel('Programming Language').selectOption({ label: 'C++' })
  await page.locator('input[type="file"]').setInputFiles(PDF_PATH)
  await screenshot('02-session-setup')
  await hold(2500)

  log('uploading PDF and waiting for real indexing')
  await page.getByRole('button', { name: /Create session & analyze PDF/ }).click()
  await page.getByText(/PDF indexed \(/).waitFor({ state: 'visible', timeout: 300000 })
  const indexedText = await page.getByText(/PDF indexed \(/).innerText()
  log(indexedText.replace(/\s+/g, ' '))
  await screenshot('03-pdf-indexed')
  await hold(6000)

  currentStep = 'study-mode'
  await page.getByRole('button', { name: 'Start Study Mode' }).click()
  await page.getByRole('heading', { name: 'Study material' }).waitFor()
  await screenshot('04-study-mode')
  await hold(4000)

  currentStep = 'generate-study-question'
  log('generating a material-based question')
  await apiStep('/study/generate', () =>
    page.getByRole('button', { name: /Generate question/ }).click(),
  )
  await page.getByText('Question source').waitFor({ state: 'visible', timeout: 300000 })
  await page.locator('#study-answer').waitFor({ state: 'visible' })
  const studyQuestion = await page.locator('div.nv-enter').first().innerText()
  log(`question: ${studyQuestion.replace(/\s+/g, ' ').slice(0, 220)}`)
  await screenshot('05-generated-question')
  await hold(9000)

  currentStep = 'answer-study-question'
  const studyAnswer = composeAnswer(studyQuestion)
  log(`answering (${studyAnswer.length} chars)`)
  await page.locator('#study-answer').click()
  await page.locator('#study-answer').pressSequentially(studyAnswer, { delay: 8 })
  await hold(1500)
  await apiStep('/study/evaluate', () =>
    page.getByRole('button', { name: 'Submit explanation' }).click(),
  )
  await page.getByText('Reasoning checks').waitFor({ state: 'visible', timeout: 300000 })
  await page.getByText('Reasoning checks').scrollIntoViewIfNeeded()
  await screenshot('06-study-evaluation')
  await hold(10000)

  currentStep = 'ask-material'
  log('asking the material a grounded question')
  await page.getByRole('button', { name: 'Ask', exact: true }).first().click()
  const askBox = page.getByLabel('Question about your material')
  await askBox.waitFor()
  await askBox.pressSequentially('What does the document say about the midpoint formula and integer overflow?', { delay: 8 })
  await apiStep('/study/ask', () => page.getByRole('button', { name: 'Ask', exact: true }).last().click())
  await page.getByText('Answered from your material').waitFor({ state: 'visible', timeout: 300000 })
  await page.getByText('Answered from your material').scrollIntoViewIfNeeded()
  await screenshot('07-ask-material')
  await hold(9000)
  scene('Scene 2 — Document-based learning', 'real PDF indexing, generated question with page citation, evaluated answer, grounded Q&A')

  // ---------------------------------------------------------------- Scene 3
  currentStep = 'programming-viva'
  log('opening the programming viva')
  await page.getByRole('button', { name: 'Programming Viva' }).first().click()
  await page.getByRole('heading', { name: 'Code Editor' }).waitFor()
  await screenshot('08-workspace')
  await hold(3000)

  await page.getByRole('button', { name: 'Load Binary Search Sample' }).click()
  await hold(1200)
  await page.getByRole('button', { name: 'Submit Code' }).click()
  await page.getByText('Code saved to session').waitFor({ state: 'visible', timeout: 120000 })
  await screenshot('09-code-submitted')
  await hold(3000)

  log('generating a viva question from the real code')
  await apiStep('/viva/generate', () =>
    page.getByRole('button', { name: /Generate Viva Question/ }).click(),
  )
  await page.locator('#student-answer').waitFor({ state: 'visible', timeout: 300000 })
  const vivaText = await page.locator('div.nv-enter').first().innerText()
  log(`viva: ${vivaText.replace(/\s+/g, ' ').slice(0, 220)}`)
  await screenshot('10-viva-question')
  await hold(9000)

  currentStep = 'weak-answer'
  log('submitting a deliberately incomplete answer to show the real status')
  await page.locator('#student-answer').click()
  await page.locator('#student-answer').pressSequentially('It just returns the middle value of the array.', { delay: 20 })
  await apiStep('/viva/evaluate', () =>
    page.getByRole('button', { name: 'Submit Explanation' }).click(),
  )
  await page.getByText('Concept Mastery:').waitFor({ state: 'visible', timeout: 300000 })
  await page.getByText('Concept Mastery:').scrollIntoViewIfNeeded()
  await screenshot('11-viva-weak-evaluation')
  await hold(8000)

  currentStep = 'socratic-hint'
  await apiStep('/viva/hint', () =>
    page.getByRole('button', { name: 'Need Socratic Hint' }).click(),
  )
  await page.getByText('Socratic Hint', { exact: false }).first().waitFor({ state: 'visible', timeout: 300000 })
  await screenshot('12-socratic-hint')
  await hold(8000)

  currentStep = 'corrected-answer'
  const lineCode = (await page.locator('pre').first().innerText()).replace(/^\d+:\s*/, '')
  const vivaAnswer = composeAnswer(vivaText, { lineCode })
  await page.locator('#student-answer').click()
  await page.locator('#student-answer').pressSequentially(vivaAnswer, { delay: 8 })
  await hold(1200)
  await apiStep('/viva/evaluate', () =>
    page.getByRole('button', { name: 'Submit Explanation' }).click(),
  )
  await page.getByText('Concept Mastery:').waitFor({ state: 'visible', timeout: 300000 })
  await page.getByText('Concept Mastery:').scrollIntoViewIfNeeded()
  await screenshot('13-viva-corrected-evaluation')
  await hold(10000)

  // Speech control is real and enabled; automation has no microphone audio, so
  // it is shown and hovered rather than clicked.
  const mic = page.getByRole('button', { name: /Speak|speak|Dictate|dictate|Start/ }).first()
  if (await mic.count()) {
    await mic.hover()
    await hold(2500)
    await screenshot('14-speech-control')
    notes.push('Spoken answers: microphone control shown and hovered; dictation not exercised because automation cannot supply real microphone audio.')
  } else {
    notes.push('Spoken answers: microphone control not found in the viva answer box.')
  }
  scene('Scene 3 — AI-powered viva', 'submitted code, generated viva, real weak-answer evaluation, Socratic hint, corrected answer')

  // ---------------------------------------------------------------- Scene 4
  currentStep = 'dashboard'
  log('opening the dashboard')
  await page.getByRole('button', { name: 'Dashboard' }).first().click()
  await page.getByRole('heading', { name: 'Student & Mastery Dashboard' }).waitFor()
  await page.getByRole('heading', { name: /Spaced Repetition/ }).waitFor({ state: 'visible', timeout: 120000 })
  await screenshot('15-dashboard')
  await hold(6000)
  await page.mouse.wheel(0, 420)
  await hold(3000)
  await screenshot('16-spaced-repetition')
  await hold(4000)
  await page.mouse.wheel(0, -420)
  await hold(1000)
  scene('Scene 4a — Dashboard', 'live metrics, session history and spaced-repetition queue')

  // ---------------------------------------------------------------- Scene 5
  currentStep = 'receipt'
  log('building the understanding receipt')
  await page.getByRole('button', { name: 'Study Mode' }).first().click()
  await page.getByRole('heading', { name: 'Study material' }).waitFor()
  await page.getByRole('button', { name: 'Receipt', exact: true }).click()
  await page.getByRole('button', { name: /Build receipt/ }).waitFor()
  await apiStep('/study/receipt', () =>
    page.getByRole('button', { name: /Build receipt/ }).click(),
  )
  await page.getByRole('heading', { name: 'Understanding Receipt' }).waitFor()
  await page.getByText('Understanding Receipt').scrollIntoViewIfNeeded()
  await hold(2000)
  await screenshot('17-understanding-receipt')
  await hold(12000)
  scene('Scene 5 — Understanding Receipt', 'recorded attempts, verified sources, strengths and weak concepts')

  currentStep = 'done'
} catch (error) {
  failure = error
  log(`FAILED at ${currentStep}: ${error.message}`)
  try {
    await screenshot(`FAILED-${currentStep}`)
    const body = (await page.locator('body').innerText()).replace(/\s+/g, ' ').slice(0, 600)
    notes.push(`Failure page text: ${body}`)
  } catch (screenshotError) {
    log(`could not capture failure state: ${screenshotError.message}`)
  }
} finally {
  const video = page.video()
  try {
    await context.close()
  } catch (closeError) {
    log(`context close error: ${closeError.message}`)
  }
  try {
    if (video) videoPath = await video.path()
  } catch (pathError) {
    log(`video path error: ${pathError.message}`)
  }
  await browser.close().catch(() => {})
}

const durationSeconds = (Date.now() - startedAt) / 1000
const apiFailures = apiCalls.filter((call) => call.status >= 400)

const report = `# Noevanta demo recording report

- **Target:** ${BASE_URL} (deployed frontend + production API)
- **PDF used:** ${path.basename(PDF_PATH)} (${(fs.statSync(PDF_PATH).size / 1024).toFixed(1)} KB)
- **Browser:** Chromium (Playwright), ${process.env.DEMO_HEADLESS === '1' ? 'headless' : 'headed'}, viewport 1920x1080
- **Video:** ${videoPath || 'not available'}
- **Run duration:** ${durationSeconds.toFixed(1)} s
- **Result:** ${failure ? `FAILED at ${currentStep}: ${failure.message}` : 'completed'}
- **API calls observed:** ${apiCalls.length} (${apiFailures.length} with status >= 400)
- **Console errors:** ${consoleErrors.length}

## Scenes completed

${completed.length ? completed.map((item) => `- **${item.name}** — ${item.detail}`).join('\n') : '- none'}

## Not demonstrated

${notes.length ? notes.map((note) => `- ${note}`).join('\n') : '- nothing'}

## API responses

${apiCalls.length ? apiCalls.map((call) => `- ${call.method} ${call.path} -> ${call.status}`).join('\n') : '- none'}

## Console errors

${consoleErrors.length ? consoleErrors.map((line) => `- ${line}`).join('\n') : '- none'}
`

fs.writeFileSync(REPORT_PATH, report, 'utf8')
console.log(`\n[demo] video: ${videoPath}`)
console.log(`[demo] report: ${REPORT_PATH}`)
console.log(`[demo] duration: ${durationSeconds.toFixed(1)}s, api_failures=${apiFailures.length}, console_errors=${consoleErrors.length}`)
process.exit(failure ? 1 : 0)
