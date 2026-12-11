import { test, expect } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const projectRoot = path.resolve(here, '../..')
const samplePdf = path.join(projectRoot, 'demo_dsa_binary_search_notes.pdf')

test('binary search PDF viva wrong answer, hint, correct answer and mastery', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Start Viva Session' }).click()
  await page.getByRole('combobox', { name: 'Programming Language' }).selectOption({ label: 'C++' })
  await page.locator('input[type="file"]').setInputFiles(samplePdf)
  await page.getByRole('button', { name: 'Launch Viva Workspace' }).click()

  await expect(page.getByRole('heading', { name: 'Code Editor' })).toBeVisible()
  await page.getByRole('button', { name: 'Load Binary Search Sample' }).click()
  await page.getByRole('button', { name: 'Submit Code' }).click()
  await expect(page.getByText('Code saved to session')).toBeVisible()

  await page.getByRole('button', { name: 'Generate Viva Question' }).click()
  await expect(page.getByText(/Line \d+/).first()).toBeVisible({ timeout: 60000 })
  await expect(page.getByText(/Verified p\./)).toBeVisible({ timeout: 60000 })

  const answer = page.locator('#student-answer')
  await answer.fill('It makes the code faster.')
  await page.getByRole('button', { name: 'Submit Explanation' }).click()
  await expect(page.getByText(/MISCONCEPTION|PARTIAL/)).toBeVisible({ timeout: 60000 })

  await page.getByRole('button', { name: 'Need Socratic Hint' }).click()
  await expect(page.getByText('Socratic Hint')).toBeVisible({ timeout: 60000 })

  const hintText = await page.getByText(/Socratic Hint/).locator('..').textContent()
  expect(hintText).not.toContain('low = mid + 1')
  expect(hintText).not.toContain('high = mid - 1')

  await answer.fill(
    'The midpoint calculation avoids overflow by subtracting high-low; the pointer updates low=mid+1 or high=mid-1 so an already checked mid is excluded and the search interval strictly shrinks.',
  )
  await page.getByRole('button', { name: 'Submit Explanation' }).click()
  await expect(page.getByText('MASTERED')).toBeVisible({ timeout: 60000 })
  await expect(page.getByText(/Concept Mastery:/)).toBeVisible()
  await expect(page.getByText(/Verified p\./)).toBeVisible()
})
