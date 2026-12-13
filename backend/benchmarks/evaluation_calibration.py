"""Run the gold-answer calibration set against the real configured AI evaluator.

This makes live provider calls. Without API keys it fails cleanly instead of
fabricating metrics. Results are printed and optionally written as JSON.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.deps import get_ai_provider_manager
from app.schemas import Language, RetrievedChunk
from app.services.gemini_client import GeminiServiceError
from app.services.study_evaluator import StudyEvaluatorService

FIXTURE = Path(__file__).parent / "fixtures" / "evaluation_cases.json"
RESULTS_DIR = Path(__file__).parent / "results"


def run(limit: int | None = None) -> dict:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    evaluator = StudyEvaluatorService(gemini_client=get_ai_provider_manager())
    rows: list[dict] = []

    for question in data["questions"]:
        chunk = RetrievedChunk(
            chunk_id=question["chunk_id"],
            document_id="gold-document",
            document_name=f"{question['subject'].lower()}_gold_notes.pdf",
            page_number=question["page"],
            text=question["material"],
            score=0.9,
        )
        for answer in question["answers"][: limit or None]:
            row = {
                "question_id": question["id"],
                "answer_id": answer["id"],
                "reference": answer["reference"],
                "predicted": None,
                "error": None,
            }
            try:
                result, _, _, evidence, _ = evaluator.evaluate_answer(
                    question=question["question"],
                    topic_title=question["topic"],
                    concept_tag=question["concept_tag"],
                    expected_reasoning_points=question["expected_reasoning_points"],
                    rubric=question["rubric"],
                    student_answer=answer["text"],
                    retrieved_chunks=[chunk],
                    language=Language.EN,
                )
                row["predicted"] = result.status.value
                row["evidence_coverage"] = evidence.evidence_coverage
                row["feedback"] = result.feedback[:280]
            except (GeminiServiceError, ValueError) as exc:
                row["error"] = getattr(exc, "message", str(exc))
            rows.append(row)
            print(f"{question['id']:28} {answer['id']:18} ref={row['reference']:13} pred={row['predicted'] or 'ERROR'}")

    completed = [row for row in rows if row["predicted"]]
    matches = sum(row["predicted"] == row["reference"] for row in completed)
    false_mastered = sum(row["predicted"] == "MASTERED" and row["reference"] != "MASTERED" for row in completed)
    false_misconception = sum(
        row["predicted"] == "MISCONCEPTION" and row["reference"] != "MISCONCEPTION" for row in completed
    )
    confusion = Counter((row["reference"], row["predicted"]) for row in completed)
    summary = {
        "generated_at": datetime.now(UTC).isoformat(),
        "total_cases": len(rows),
        "completed_cases": len(completed),
        "errors": len(rows) - len(completed),
        "accuracy": round(matches / max(1, len(completed)), 4),
        "false_mastered": false_mastered,
        "false_mastered_rate": round(false_mastered / max(1, len(completed)), 4),
        "false_misconception": false_misconception,
        "false_misconception_rate": round(false_misconception / max(1, len(completed)), 4),
        "confusion": {f"{ref}->{pred}": count for (ref, pred), count in sorted(confusion.items())},
        "limitations": [
            "LLM grading is probabilistic; this small gold set is a regression signal, not a guarantee.",
            "Reference labels are author-assigned and should be reviewed by a second human for a formal study.",
            "Provider/model changes can alter results; record the configured models when comparing runs.",
        ],
    }
    return {"summary": summary, "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="Answers per question.")
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()

    result = run(limit=args.limit)
    print()
    print(json.dumps(result["summary"], indent=2))
    if args.save:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        output = RESULTS_DIR / "evaluation_calibration.json"
        output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved {output}")


if __name__ == "__main__":
    main()
