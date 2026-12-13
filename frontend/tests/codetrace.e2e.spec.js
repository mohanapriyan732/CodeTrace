import { test, expect } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const projectRoot = path.resolve(here, '../..')
const samplePdf = path.join(projectRoot, 'demo_dsa_binary_search_notes.pdf')

async function startSession(page, { language = 'C++' } = {}) {
  await page.goto('/')
  await expect(page).toHaveTitle(/Noevanta/)
  await expect(page.getByRole('button', { name: 'Noevanta home' })).toBeVisible()
  await page.getByRole('button', { name: 'Start Learning' }).click()
  await page.getByRole('combobox', { name: 'Programming Language' }).selectOption({ label: language })
  await page.locator('input[type="file"]').setInputFiles(samplePdf)
  await page.getByRole('button', { name: /Create session & analyze PDF/ }).click()
  await expect(page.getByText(/PDF indexed/)).toBeVisible({ timeout: 120000 })
}

test('binary search PDF viva: wrong answer, hint, correct answer and mastery', async ({ page }) => {
  await startSession(page)
  await page.getByRole('button', { name: 'Programming Viva' }).click()

  await expect(page.getByRole('heading', { name: 'Code Editor' })).toBeVisible()
  await page.getByRole('button', { name: 'Load Binary Search Sample' }).click()
  await page.getByRole('button', { name: 'Submit Code' }).click()
  await expect(page.getByText('Code saved to session')).toBeVisible()

  await page.getByRole('button', { name: 'Generate Viva Question' }).click()
  await expect(page.getByText(/Line \d+/).first()).toBeVisible({ timeout: 90000 })
  await expect(page.getByText(/Verified p\./).first()).toBeVisible({ timeout: 90000 })
  await expect(page.getByRole('button', { name: 'Speak your answer' })).toBeVisible()

  const answer = page.locator('#student-answer')
  await answer.fill('It makes the code faster.')
  await page.getByRole('button', { name: 'Submit Explanation' }).click()
  await expect(page.getByText(/^MISCONCEPTION \(/).first()).toBeVisible({ timeout: 90000 })

  await page.getByRole('button', { name: 'Need Socratic Hint' }).click()
  await expect(page.getByText('Socratic Hint').first()).toBeVisible({ timeout: 90000 })

  const hintText = await page.getByText('Socratic Hint').first().locator('..').textContent()
  expect(hintText).not.toContain('low = mid + 1')
  expect(hintText).not.toContain('high = mid - 1')

  await answer.fill(
    'The sum low + high can exceed the maximum value of a fixed-width integer before the division, wrapping to a negative index. Computing low + (high - low) // 2 keeps the intermediate value within the valid index range and is mathematically equivalent to floor((low + high) / 2). Also, because arr[mid] was already compared, low = mid + 1 or high = mid - 1 excludes it and strictly shrinks the interval, so the loop cannot repeat forever when low == high.',
  )
  await page.getByRole('button', { name: 'Submit Explanation' }).click()
  await expect(page.getByText(/^MASTERED \(/).first()).toBeVisible({ timeout: 90000 })
  await expect(page.getByText(/Mastery:/).first()).toBeVisible()
})

test('landing brand, theme switch, mobile navigation and responsive layout', async ({ page }) => {
  await page.goto('/')
  await expect(page).toHaveTitle(/Noevanta/)
  await expect(page.getByRole('button', { name: 'Noevanta home' })).toBeVisible()

  const widths = [360, 390, 430, 768, 1024, 1280, 1440]
  const menuButton = page.locator('button[aria-controls="mobile-navigation"]')
  const primaryNav = page.getByRole('navigation', { name: 'Primary' })
  const mobileNav = page.getByRole('navigation', { name: 'Mobile' })

  // Desktop: full navigation in a single row, no hamburger.
  await page.setViewportSize({ width: 1440, height: 900 })
  await expect(primaryNav).toBeVisible()
  await expect(menuButton).toBeHidden()
  expect((await primaryNav.boundingBox()).height).toBeLessThan(50)

  // The hero emblem is compact and Step 4 is above the fold.
  const emblem = page.locator('[data-variant="icon"][data-interactive="true"]').first()
  const emblemBox = await emblem.boundingBox()
  expect(emblemBox.width).toBeLessThanOrEqual(70)
  expect((await page.getByText('Step 4').boundingBox()).y).toBeLessThan(900)

  // Tablet is below lg: hamburger only, no inline links.
  await page.setViewportSize({ width: 768, height: 1024 })
  await expect(menuButton).toBeVisible()
  await expect(primaryNav).toBeHidden()

  // 1024px is the lg boundary: navigation must still be one row.
  await page.setViewportSize({ width: 1024, height: 900 })
  await expect(primaryNav).toBeVisible()
  await expect(menuButton).toBeHidden()
  expect((await primaryNav.boundingBox()).height).toBeLessThan(50)

  await page.getByRole('button', { name: 'Switch to dark theme' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 })
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    expect(overflow, `horizontal overflow at ${width}px (dark)`).toBeLessThanOrEqual(1)
  }

  await page.getByRole('button', { name: 'Switch to light theme' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 })
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    expect(overflow, `horizontal overflow at ${width}px (light)`).toBeLessThanOrEqual(1)
  }

  // Mobile: hamburger opens the dropdown, Escape closes it, a link navigates and closes it.
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(menuButton).toBeVisible()
  await expect(primaryNav).toBeHidden()
  await menuButton.click()
  await expect(menuButton).toHaveAttribute('aria-expanded', 'true')
  await expect(mobileNav).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1)

  await page.keyboard.press('Escape')
  await expect(menuButton).toHaveAttribute('aria-expanded', 'false')

  await menuButton.click()
  await mobileNav.getByRole('button', { name: 'Study Mode' }).click()
  await expect(page).toHaveURL(/\/setup$/)
  await expect(menuButton).toHaveAttribute('aria-expanded', 'false')
})

test('dashboard shows the bilingual spaced repetition queue', async ({ page }) => {
  await page.goto('/dashboard')
  await expect(page.getByRole('heading', { name: /Spaced Repetition/ })).toBeVisible({ timeout: 30000 })
  await expect(page.getByText('Strengthen what you have learned through timely revision.')).toBeVisible()

  await page.getByRole('button', { name: 'தமிழ்' }).click()
  await expect(page.getByRole('heading', { name: /இடைவெளி மீள்பயிற்சி/ })).toBeVisible()

  await page.setViewportSize({ width: 390, height: 844 })
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  expect(overflow).toBeLessThanOrEqual(1)
})

test('quick start forwards uploads and sample topics into setup', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Quick start' })).toBeVisible()

  await page.getByRole('button', { name: 'தமிழ் இலக்கியம் (Study Mode)' }).click()
  await expect(page).toHaveURL(/\/setup$/)
  await expect(page.getByPlaceholder('e.g. Database Management Systems')).toHaveValue('தமிழ் இலக்கியம்')
  await expect(page.getByPlaceholder('e.g. SQL Joins / React Hooks')).toHaveValue('தமிழ் இலக்கியம்')
  await expect(page.getByRole('button', { name: /^Tamil/ })).toHaveAttribute('aria-pressed', 'true')

  await page.goto('/')
  await page.getByRole('button', { name: 'Binary Search (C++ Viva)' }).click()
  await expect(page.getByPlaceholder('e.g. Database Management Systems')).toHaveValue('Data Structures & Algorithms')
  await expect(page.getByPlaceholder('e.g. SQL Joins / React Hooks')).toHaveValue('Binary Search')
  await expect(page.getByRole('combobox', { name: 'Programming Language' })).toHaveValue('cpp')

  await page.goto('/')
  await page.getByRole('button', { name: 'OS Deadlocks (PDF Notes)' }).click()
  await expect(page.getByPlaceholder('e.g. Database Management Systems')).toHaveValue('Operating Systems')
  await expect(page.getByPlaceholder('e.g. SQL Joins / React Hooks')).toHaveValue('OS Deadlocks')

  await page.goto('/')
  await page.locator('input[type="file"]').setInputFiles(samplePdf)
  await expect(page).toHaveURL(/\/setup$/)
  await expect(page.getByText(/Selected: demo_dsa_binary_search_notes\.pdf/)).toBeVisible()
})

test('hero emblem supports pointer drag with 3D parallax and springs back', async ({ page }) => {
  await page.goto('/')
  const logo = page.locator('[data-variant="icon"][data-interactive="true"]')
  await expect(logo).toBeVisible()
  const globe = logo.locator('div').first()
  const before = await globe.evaluate((el) => el.style.transform)

  const box = await logo.boundingBox()
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width / 2 + 60, box.y + box.height / 2 + 30, { steps: 6 })
  const during = await globe.evaluate((el) => el.style.transform)
  expect(during).not.toBe(before)
  expect(during).toMatch(/rotateX\(-?\d/)
  expect(during).toMatch(/rotateY\(-?\d/)
  await page.mouse.up()

  await expect
    .poll(async () => globe.evaluate((el) => el.style.transform), { timeout: 4000 })
    .toContain('rotateX(0deg)')
  await expect
    .poll(async () => globe.evaluate((el) => el.style.transform), { timeout: 4000 })
    .toContain('rotateY(0deg)')
})

test('study mode is material-first and refuses out-of-scope questions', async ({ page }) => {
  await startSession(page)
  await page.getByRole('button', { name: 'Start Study Mode' }).click()

  await expect(page.getByRole('heading', { name: 'Study material' })).toBeVisible()
  await page.getByRole('button', { name: 'All topics (mixed practice)' }).click()
  await page.getByRole('button', { name: 'Generate question' }).click()

  await expect(page.getByText(/Verified p\./).first()).toBeVisible({ timeout: 90000 })
  await expect(page.getByRole('button', { name: 'Speak your answer' })).toBeVisible()
  const answer = page.locator('#study-answer')
  await answer.fill('Binary search is faster than linear search.')
  await page.getByRole('button', { name: 'Submit explanation' }).click()
  await expect(page.getByText(/MASTERED|PARTIAL|MISCONCEPTION/).first()).toBeVisible({ timeout: 90000 })

  await page.getByRole('button', { name: 'Ask material' }).click()
  await page.getByLabel('Question about your material').fill('What is the capital of France?')
  await page.getByRole('button', { name: 'Ask', exact: true }).click()
  await expect(page.getByText('Not covered in your material')).toBeVisible({ timeout: 90000 })
  await expect(page.getByText(/Verified evidence/)).toHaveCount(0)

  await page.getByRole('button', { name: 'Weak topics' }).click()
  await expect(page.getByRole('heading', { name: 'Weak topics & spaced review' })).toBeVisible()
})
