from datetime import UTC, datetime, timedelta

from app.db import Database
from app.schemas import ReviewOutcome

STAGE_INTERVALS = {1: 1, 2: 3, 3: 7}


def _parse(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def schedule_after_review(stage: int, passed: bool) -> tuple[int, str, int | None]:
    """Return (stage, status, interval_days) for a completed review."""
    if not passed:
        return 1, "active", 1
    if stage == 1:
        return 2, "active", 3
    if stage == 2:
        return 3, "active", 7
    return 3, "mastered", None


class SpacedRepetitionService:
    """Owns spaced-repetition scheduling; routes only orchestrate I/O."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def enroll_weak_concept(
        self,
        *,
        session_id: str,
        concept_tag: str,
        topic_id: str | None,
        topic_title: str,
        material_id: str | None,
        material_title: str | None,
        origin: str,
        last_score: int | None,
        last_status: str | None,
        now: datetime | None = None,
    ) -> dict:
        current = now or datetime.now(UTC)
        return self.db.enroll_or_reset_spaced_review(
            session_id=session_id,
            concept_tag=concept_tag,
            topic_id=topic_id,
            topic_title=topic_title or concept_tag,
            material_id=material_id or "",
            material_title=material_title or "",
            origin=origin,
            next_review_at=(current + timedelta(days=1)).isoformat(),
            last_score=last_score,
            last_status=last_status,
        )

    def complete_review(
        self,
        review_id: str,
        *,
        passed: bool,
        score: int | None,
        last_status: str | None,
        question_id: str,
        now: datetime | None = None,
    ) -> ReviewOutcome | None:
        review = self.db.get_spaced_review(review_id)
        if not review:
            return None

        current_stage = int(review["stage"] or 1)
        if review["status"] != "active" or review["last_question_id"] == question_id:
            return ReviewOutcome(
                action="unchanged",
                review_id=review_id,
                stage=current_stage,
                status=review["status"],
                next_review_at=_parse(review["next_review_at"]),
                interval_days=STAGE_INTERVALS.get(current_stage),
            )

        stage, status, interval = schedule_after_review(current_stage, passed)
        current = now or datetime.now(UTC)
        next_review = (current + timedelta(days=interval)).isoformat() if interval else None
        updated = self.db.update_spaced_review(
            review_id,
            stage=stage,
            status=status,
            next_review_at=next_review,
            last_score=score,
            last_status=last_status,
            last_question_id=question_id,
        )
        if not updated:
            return None

        action = "mastered" if status == "mastered" else ("advanced" if passed else "reset")
        return ReviewOutcome(
            action=action,
            review_id=review_id,
            stage=stage,
            status=status,
            next_review_at=_parse(next_review),
            interval_days=interval,
        )

    def fast_forward(self, review_id: str, owner_id: str):
        return self.db.fast_forward_spaced_review(review_id, owner_id)
