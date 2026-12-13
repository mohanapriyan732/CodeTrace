from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request

from app.config import get_settings
from app.db import Database
from app.deps import get_db, get_review_service
from app.schemas import ReviewQueueResponse, ReviewRecordResponse
from app.services.review_service import SpacedRepetitionService
from app.services.security import get_owner_id

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


def demo_tools_enabled() -> bool:
    settings = get_settings()
    return settings.enable_review_demo_tools or settings.environment.lower() != "production"


@router.get("", response_model=ReviewQueueResponse)
def list_reviews(request: Request, db: Database = Depends(get_db)):
    owner_id = get_owner_id(request)
    items = db.list_spaced_reviews(owner_id=owner_id)
    now = datetime.now(UTC)
    active = [item for item in items if item.status == "active"]
    due = [item for item in active if item.next_review_at and item.next_review_at <= now]
    upcoming = [item for item in active if item not in due]
    return ReviewQueueResponse(
        due=due,
        upcoming=upcoming,
        active_count=len(active),
        due_count=len(due),
        mastered_count=sum(1 for item in items if item.status == "mastered"),
        server_now=now,
        demo_tools_enabled=demo_tools_enabled(),
    )


@router.post("/{review_id}/fast-forward", response_model=ReviewRecordResponse)
def fast_forward_review(
    review_id: str,
    request: Request,
    reviews: SpacedRepetitionService = Depends(get_review_service),
):
    if not demo_tools_enabled():
        raise HTTPException(status_code=403, detail="Fast-forward is available only in demo or development mode.")
    owner_id = get_owner_id(request)
    review = reviews.fast_forward(review_id, owner_id)
    if not review:
        raise HTTPException(status_code=404, detail="Active review not found.")
    return review
