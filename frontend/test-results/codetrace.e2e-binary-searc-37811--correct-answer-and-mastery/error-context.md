# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: codetrace.e2e.spec.js >> binary search PDF viva wrong answer, hint, correct answer and mastery
- Location: tests\codetrace.e2e.spec.js:9:1

# Error details

```
Test timeout of 120000ms exceeded.
```

```
Error: locator.selectOption: Test timeout of 120000ms exceeded.
Call log:
  - waiting for getByRole('combobox', { name: 'Programming Language' })

```

# Page snapshot

```yaml
- generic [ref=e3]:
  - banner [ref=e4]:
    - generic [ref=e5]:
      - button "CodeTrace Understand → Trace → Explain → Prove" [ref=e6] [cursor=pointer]:
        - generic [ref=e12]:
          - generic [ref=e13]: CodeTrace
          - generic [ref=e14]: Understand → Trace → Explain → Prove
      - navigation [ref=e15]:
        - button "Home" [ref=e16] [cursor=pointer]
        - button "Dashboard" [ref=e20] [cursor=pointer]
        - button "New Session" [ref=e27] [cursor=pointer]
        - button "Execution Replay" [ref=e31] [cursor=pointer]
  - main [ref=e35]:
    - generic [ref=e36]:
      - generic [ref=e37]:
        - heading "Session Setup & Study Material" [level=1] [ref=e38]
        - paragraph [ref=e39]: Configure your assignment context and upload a PDF lecture note or lab manual for page-cited RAG grounding.
      - generic [ref=e40]:
        - generic [ref=e41]:
          - generic [ref=e42]:
            - generic [ref=e43]: Subject
            - textbox [required] [ref=e44]: Data Structures & Algorithms
          - generic [ref=e45]:
            - generic [ref=e46]: Programming Language
            - combobox [ref=e47]:
              - option "Python" [selected]
              - option "JavaScript"
              - option "C++"
              - option "Java"
        - generic [ref=e48]:
          - generic [ref=e49]: Assignment / Topic
          - textbox [required] [ref=e50]: Binary Search Implementation & Loop Invariants
        - generic [ref=e51]:
          - generic [ref=e52]: Preferred Viva & Feedback Language
          - generic [ref=e53]:
            - button "English Standard technical viva" [ref=e54] [cursor=pointer]:
              - generic [ref=e55]: English
              - generic [ref=e56]: Standard technical viva
            - button "தமிழ் (Tamil) Questions & hints in Tamil" [ref=e57] [cursor=pointer]:
              - generic [ref=e58]: தமிழ் (Tamil)
              - generic [ref=e59]: Questions & hints in Tamil
        - generic [ref=e60]:
          - generic [ref=e61]: Upload Lecture Notes / Lab Manual (PDF, max 10 MB)
          - generic [ref=e62] [cursor=pointer]:
            - generic [ref=e66]: Click to select a PDF file
            - generic [ref=e67]: Text is extracted page-by-page with PyMuPDF to preserve exact page citations
        - button "Launch Viva Workspace" [ref=e69] [cursor=pointer]
```

# Test source

```ts
  1  | import { test, expect } from '@playwright/test'
  2  | import path from 'node:path'
  3  | import { fileURLToPath } from 'node:url'
  4  | 
  5  | const here = path.dirname(fileURLToPath(import.meta.url))
  6  | const projectRoot = path.resolve(here, '../..')
  7  | const samplePdf = path.join(projectRoot, 'demo_dsa_binary_search_notes.pdf')
  8  | 
  9  | test('binary search PDF viva wrong answer, hint, correct answer and mastery', async ({ page }) => {
  10 |   await page.goto('/')
  11 |   await page.getByRole('button', { name: 'Start Viva Session' }).click()
> 12 |   await page.getByRole('combobox', { name: 'Programming Language' }).selectOption('cpp')
     |                                                                      ^ Error: locator.selectOption: Test timeout of 120000ms exceeded.
  13 |   await page.locator('input[type="file"]').setInputFiles(samplePdf)
  14 |   await page.getByRole('button', { name: 'Launch Viva Workspace' }).click()
  15 | 
  16 |   await expect(page.getByRole('heading', { name: 'Code Editor' })).toBeVisible()
  17 |   await page.getByRole('button', { name: 'Load Binary Search Sample' }).click()
  18 |   await page.getByRole('button', { name: 'Submit Code' }).click()
  19 |   await expect(page.getByText('Code saved to session')).toBeVisible()
  20 | 
  21 |   await page.getByRole('button', { name: 'Generate Viva Question' }).click()
  22 |   await expect(page.getByText(/Line \d+/).first()).toBeVisible({ timeout: 60000 })
  23 |   await expect(page.getByText(/Verified p\./)).toBeVisible({ timeout: 60000 })
  24 | 
  25 |   const answer = page.locator('#student-answer')
  26 |   await answer.fill('It makes the code faster.')
  27 |   await page.getByRole('button', { name: 'Submit Explanation' }).click()
  28 |   await expect(page.getByText(/MISCONCEPTION|PARTIAL/)).toBeVisible({ timeout: 60000 })
  29 | 
  30 |   await page.getByRole('button', { name: 'Need Socratic Hint' }).click()
  31 |   await expect(page.getByText('Socratic Hint')).toBeVisible({ timeout: 60000 })
  32 | 
  33 |   const hintText = await page.getByText(/Socratic Hint/).locator('..').textContent()
  34 |   expect(hintText).not.toContain('low = mid + 1')
  35 |   expect(hintText).not.toContain('high = mid - 1')
  36 | 
  37 |   await answer.fill(
  38 |     'The midpoint calculation avoids overflow by subtracting high-low; the pointer updates low=mid+1 or high=mid-1 so an already checked mid is excluded and the search interval strictly shrinks.',
  39 |   )
  40 |   await page.getByRole('button', { name: 'Submit Explanation' }).click()
  41 |   await expect(page.getByText('MASTERED')).toBeVisible({ timeout: 60000 })
  42 |   await expect(page.getByText(/Concept Mastery:/)).toBeVisible()
  43 |   await expect(page.getByText(/Verified p\./)).toBeVisible()
  44 | })
  45 | 
```