# Retrieval & Citation Benchmark

Measured on the deterministic local embedding fallback, so this needs no API key and is reproducible.

## Run

```powershell
cd backend
.\.venv\Scripts\python.exe benchmarks\retrieval_benchmark.py
```

Full JSON output:

```powershell
.\.venv\Scripts\python.exe benchmarks\retrieval_benchmark.py --json
```

The regression test is `backend/tests/test_retrieval_benchmark.py`.

## Dataset

`backend/benchmarks/fixtures/retrieval_cases.json` contains five multi-page documents:

| Subject | Document |
|---|---|
| Computer Science | Binary search, overflow, loop invariants |
| Biology | Photosynthesis, respiration, limiting factors |
| Physics | Newton's laws, friction, projectiles, energy |
| Mathematics | Derivatives, power rule, chain rule, optimisation |
| History | Industrial Revolution, steam power, urbanisation, labour reform |

Each document has four pages. There are 15 supported questions with an expected page and an exact supporting quote, plus 5 unsupported questions that are intentionally absent from the document.

## Metrics

- **Recall@K:** at least one expected page appears in the top K retrieved chunks.
- **MRR:** reciprocal rank of the first expected page.
- **Top-1 page accuracy:** the highest-ranked chunk is on an expected page.
- **Exact-quote verification:** `verify_citation` accepts a real quote from a retrieved chunk.
- **Unsupported refusal:** no retrieved chunk passes the 0.2 Ask-material relevance threshold, so the answer is refused rather than given a fallback citation.

## Measured result (K = 3)

| Metric | Result |
|---|---:|
| Documents | 5 |
| Questions | 20 |
| Supported questions | 15 |
| Unsupported questions | 5 |
| Recall@1 | **0.9333** |
| Recall@3 | **1.0000** |
| MRR | **0.9667** |
| Top-1 page accuracy | **0.9333** |
| Exact-quote verification rate | **1.0000** |
| Unsupported refusal rate | **1.0000** |

One supported question (`bio-oxygen-source`) ranked page 3 above the expected page 2, but the correct page was retrieved at rank 2 and its quote verified. All five unsupported questions were refused.

## Interpretation and limits

- The benchmark is deliberately small and synthetic; it is a regression signal, not proof of production accuracy on arbitrary 20-page PDFs.
- It uses the deterministic local embedding path. The deployed app may use Gemini embeddings when configured, which could rank differently.
- It does not measure LLM question quality, only retrieval and citation honesty.
- Do not migrate the vector store unless a larger held-out benchmark shows the current recall is inadequate.
