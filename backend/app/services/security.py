import re
import time
import uuid
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(your\s+)?(system|developer)\s+(prompt|instructions)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
    re.compile(r"reveal\s+(the\s+)?(system\s+prompt|hidden\s+instructions|solution\s+code)", re.IGNORECASE),
    re.compile(r"mark\s+(this|my)\s+answer\s+as\s+mastered", re.IGNORECASE),
    re.compile(r"give\s+me\s+\+?25\s+points", re.IGNORECASE),
    re.compile(r"<\s*/?\s*system\s*>", re.IGNORECASE),
    re.compile(r"</?(?:untrusted_[a-z_]+)\s*>", re.IGNORECASE),
    re.compile(r"override\s+(?:the\s+)?(?:grading|score|safety|rules)", re.IGNORECASE),
]


def detect_prompt_injection(text: str) -> bool:
    if not text:
        return False
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def sanitize_untrusted_text(text: str, max_chars: int = 12000) -> str:
    """Wrap and neutralize untrusted content so it cannot impersonate XML/system blocks."""
    cleaned = (text or "").replace("\x00", "")
    cleaned = re.sub(
        r"<\s*/?\s*(system|instruction|developer|assistant|untrusted_[a-z_]+)\s*>",
        "[tag-removed]",
        cleaned,
        flags=re.IGNORECASE,
    )
    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars] + "\n...[truncated]"
    return cleaned


def validate_pdf_upload(filename: str, content: bytes, max_bytes: int) -> None:
    if not filename or not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf files are supported.",
        )
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"PDF exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
        )
    if not content.lstrip()[:8].startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header.",
        )


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = 30, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        bucket = self._hits[key]
        cutoff = now - self.window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait a moment before retrying.",
            )
        bucket.append(now)


rate_limiter = SlidingWindowRateLimiter()


def enforce_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    rate_limiter.check(client_ip)


def get_owner_id(request: Request, response: object | None = None) -> str:
    owner_id = request.cookies.get("codetrace_owner_id")
    if owner_id:
        return owner_id
    owner_id = str(uuid.uuid4())
    if response is not None:
        is_https = (
            request.url.scheme == "https"
            or request.headers.get("x-forwarded-proto") == "https"
        )
        response.set_cookie(
            "codetrace_owner_id",
            owner_id,
            httponly=True,
            secure=is_https,
            samesite="none" if is_https else "lax",
            max_age=7 * 24 * 60 * 60,
            path="/",
        )
    return owner_id
