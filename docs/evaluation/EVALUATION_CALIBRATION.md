# Answer-Evaluation Calibration

Small, reproducible gold-answer check against the real configured AI evaluator.

## Run

```powershell
cd backend
.\.venv\Scripts\python.exe benchmarks\evaluation_calibration.py --save
```

Dataset: `backend/benchmarks/fixtures/evaluation_cases.json`  
Machine-readable result: `backend/benchmarks/results/evaluation_calibration.json`

## Dataset

Two questions (Biology and History) × five answer styles:

1. Fully correct explanation → `MASTERED`
2. Correct but incomplete → `PARTIAL`
3. Misconception → `MISCONCEPTION`
4. Keyword-stuffed list → `PARTIAL`
5. Off-topic answer → `MISCONCEPTION`

Reference labels are author-assigned using the application’s existing MASTERED / PARTIAL / MISCONCEPTION categories.

## Measured result

| Metric | Result |
|---|---:|
| Total cases | 10 |
| Completed | 9 |
| Provider errors | 1 |
| Accuracy on completed cases | **1.0000 (9/9)** |
| False MASTERED | **0** |
| False MASTERED rate | 0.0000 |
| False MISCONCEPTION | **0** |
| False MISCONCEPTION rate | 0.0000 |

Confusion matrix:

| Reference → Predicted | Count |
|---|---:|
| MASTERED → MASTERED | 2 |
| PARTIAL → PARTIAL | 4 |
| MISCONCEPTION → MISCONCEPTION | 3 |

The one incomplete case was a History off-topic answer; the AI providers returned a temporary error rather than a grade.

## Interpretation and limitations

- This is a **tiny** calibration set. A 9/9 result is encouraging but not statistically strong evidence of general grading accuracy.
- One case did not complete because of a live-provider error; the provider fallback chain is operational but free-tier availability varies.
- The labels were assigned by the author, not an independent panel of teachers.
- LLM grading remains probabilistic. The deterministic guards and selective second pass reduce risk but do not eliminate it.
- Re-run after changing prompts, models or the rubric, and compare confusion matrices rather than only the headline accuracy.
