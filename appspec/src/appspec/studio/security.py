"""Security utilities for AppSpec Studio: rate limiting, prompt sanitisation,
API-key auth, and response-hardening headers."""

from __future__ import annotations

import collections
import os
import re
import time

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# ── Configuration (env-tunable) ──────────────────────────────────────────────

RATE_LIMIT = int(os.environ.get("APPSPEC_RATE_LIMIT", "10"))  # requests / window
RATE_WINDOW = 60  # seconds
RATE_MAX_TRACKED_IPS = int(os.environ.get("APPSPEC_RATE_MAX_IPS", "10000"))

PROMPT_MAX_LINES = 20
PROMPT_MAX_CHARS = 500

MAX_CONCURRENT = int(os.environ.get("APPSPEC_MAX_CONCURRENT", "3"))
GEN_TIMEOUT = int(os.environ.get("APPSPEC_TIMEOUT", "300"))
SESSION_MAX = int(os.environ.get("APPSPEC_SESSION_MAX", "50"))

API_KEY = os.environ.get("APPSPEC_API_KEY", "")

# m-stash (https://m-stash.com) provides Studio sign-in and per-user "My Apps".
# The publishable key is safe in browser code; set APPSPEC_MSTASH_APP_KEY="" to disable.
MSTASH_APP_KEY = os.environ.get(
    "APPSPEC_MSTASH_APP_KEY", "pk_wcbRViyXwG5zFBCBp9OGjvi5vAmX52ZS"
).strip()
MSTASH_API = os.environ.get("APPSPEC_MSTASH_API", "https://m-stash.com").strip().rstrip("/")

# Upper bound on a client-supplied spec reopened via /api/generations/from-spec.
SPEC_MAX_BYTES = int(os.environ.get("APPSPEC_SPEC_MAX_BYTES", str(1024 * 1024)))

# Upper bound on a user-edited plan sent back to /generate/stream.
PLAN_MAX_BYTES = int(os.environ.get("APPSPEC_PLAN_MAX_BYTES", str(64 * 1024)))


# ── Rate limiter (per-IP sliding window, bounded memory) ─────────────────────

class RateLimiter:
    """Per-IP sliding-window limiter with bounded memory.

    The previous implementation stored a list of hit timestamps per IP in a
    plain dict that was never pruned, so the dict grew without bound (one entry
    per unique client IP, forever). This uses an ``OrderedDict`` capped at
    ``max_ips`` entries — idle IPs are evicted LRU-style and buckets that drain
    to empty are dropped — so memory stays bounded under churn or abuse.
    """

    def __init__(
        self,
        limit: int = RATE_LIMIT,
        window: int = RATE_WINDOW,
        max_ips: int = RATE_MAX_TRACKED_IPS,
    ) -> None:
        self._limit = limit
        self._window = window
        self._max_ips = max(1, max_ips)
        self._hits: collections.OrderedDict[str, list[float]] = collections.OrderedDict()

    def check(self, ip: str) -> bool:
        """Return ``True`` if the request is allowed, ``False`` if throttled."""
        now = time.time()
        hits = [t for t in self._hits.get(ip, []) if now - t < self._window]

        if len(hits) >= self._limit:
            # Preserve the pruned window so the client stays throttled.
            self._hits[ip] = hits
            self._hits.move_to_end(ip)
            self._evict()
            return False

        hits.append(now)
        self._hits[ip] = hits
        self._hits.move_to_end(ip)
        self._evict()
        return True

    def _evict(self) -> None:
        # Drop the least-recently-used IPs once we exceed the cap.
        while len(self._hits) > self._max_ips:
            self._hits.popitem(last=False)


# ── Prompt sanitisation ──────────────────────────────────────────────────────

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|above|prior)\s+(instructions|prompts|rules)", re.IGNORECASE),
    re.compile(r"(disregard|forget|override)\s+(your|the|all)\s+(instructions|rules|prompt|system)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an|no longer)", re.IGNORECASE),
    re.compile(r"(output|print|reveal|show|repeat)\s+(the\s+)?(system\s+prompt|instructions|rules)", re.IGNORECASE),
    re.compile(r"```\s*(system|prompt|instruction)", re.IGNORECASE),
    re.compile(r"<\s*(script|img|iframe|svg|object|embed)\b", re.IGNORECASE),
    re.compile(r"javascript\s*:", re.IGNORECASE),
]

_ALLOWED_CHARS = re.compile(r"[^\x20-\x7E\n\t\u00C0-\u024F\u0400-\u04FF]")


def looks_like_injection(text: str) -> bool:
    return any(pat.search(text) for pat in _INJECTION_PATTERNS)


def sanitize_prompt(prompt: str) -> tuple[str, str | None]:
    """Clean and validate a user prompt. Returns ``(cleaned, error_or_None)``."""
    prompt = prompt.strip()
    if not prompt:
        return prompt, "Prompt cannot be empty"

    if looks_like_injection(prompt):
        return "", (
            "That prompt looks like an injection attempt. "
            "Please describe an application instead."
        )

    lines = prompt.splitlines()
    if len(lines) > PROMPT_MAX_LINES:
        prompt = "\n".join(lines[:PROMPT_MAX_LINES])

    prompt = _ALLOWED_CHARS.sub("", prompt)
    return prompt, None


# ── API-key auth (optional — open when unset) ────────────────────────────────

def check_api_key(request: Request) -> JSONResponse | None:
    """Return a 401 response if an API key is configured but not supplied."""
    if not API_KEY:
        return None
    if request.headers.get("x-api-key", "") == API_KEY:
        return None
    return JSONResponse({"error": "Invalid or missing API key"}, status_code=401)


# ── Security headers middleware ──────────────────────────────────────────────

# The studio UI (and generated preview pages) load Tailwind/Highlight/marked
# from CDNs and run inline bootstrap scripts, so script/style-src must permit
# 'unsafe-inline' plus the specific CDN hosts. A nonce-based policy was
# previously half-wired (a per-request nonce was generated but the template
# never referenced it, and 'unsafe-inline' remained — so the nonce was inert).
# That dead machinery is removed in favour of one coherent, static policy.
_MSTASH_SRC = (
    f" {MSTASH_API}"
    if MSTASH_APP_KEY.startswith("pk_") and MSTASH_API.startswith("https://")
    else ""
)

_CSP_HTML = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com "
    f"https://cdnjs.cloudflare.com https://cdn.jsdelivr.net{_MSTASH_SRC}; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com "
    "https://cdnjs.cloudflare.com https://cdn.jsdelivr.net; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data: https://cdn.jsdelivr.net; "
    "connect-src 'self' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com "
    f"https://cdn.tailwindcss.com{_MSTASH_SRC}"
)

# Preview pages render LLM/user-authored specs as HTML. Sandboxing them into an
# opaque origin keeps their scripts away from the Studio's storage (and the
# m-stash session token kept there).
_CSP_PREVIEW = (
    _CSP_HTML.replace(_MSTASH_SRC, "")
    + "; sandbox allow-scripts allow-forms allow-modals allow-popups allow-downloads"
)

_CSP_API = "default-src 'none'; frame-ancestors 'none'"


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        is_html = "text/html" in response.headers.get("content-type", "")
        if request.url.path.startswith("/preview/"):
            csp = _CSP_PREVIEW
        else:
            csp = _CSP_HTML if is_html else _CSP_API
        response.headers["Content-Security-Policy"] = csp
        return response
