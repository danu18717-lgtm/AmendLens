"""Process-local safeguards for a temporary public HTTPS tunnel."""
import asyncio
from collections import deque
from dataclasses import dataclass
from math import ceil
import logging
import os
from time import monotonic
from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

INFERENCE_PATHS = {"/api/awareness/structured", "/api/awareness/explain"}
LOGGER = logging.getLogger(__name__)


def bounded_env(name, default, upper):
    value = int(os.getenv(name, str(default)))
    if not 1 <= value <= upper:
        raise ValueError(f"{name} must be between 1 and {upper}")
    return value


@dataclass(frozen=True)
class PublicDeployment:
    origins: tuple[str, ...]
    requests_per_minute: int
    body_bytes: int
    inference_requests: int
    allow_groq: bool = False

    @classmethod
    def from_env(cls, origins):
        mode = os.getenv("AMENDLENS_PUBLIC_MODE", "false").strip().lower()
        if mode in {"false", "0"}:
            return None
        if mode not in {"true", "1"}:
            raise ValueError("AMENDLENS_PUBLIC_MODE must be true or false")
        if not origins:
            raise ValueError("Public mode requires explicit HTTPS AMENDLENS_CORS_ORIGINS")
        for origin in origins:
            url = urlsplit(origin)
            if (url.scheme != "https" or not url.hostname or "*" in url.netloc or url.username is not None
                    or url.password is not None or origin != f"https://{url.netloc}"):
                raise ValueError("Public CORS origins must be exact HTTPS origins without paths")
            # Accessing port validates its format and range.
            if url.port == 0:
                raise ValueError("Public CORS origin has an invalid port")
        allow_groq_raw = os.getenv("AMENDLENS_PUBLIC_ALLOW_GROQ", "false").strip().lower()
        if allow_groq_raw not in {"true", "1", "false", "0"}:
            raise ValueError("AMENDLENS_PUBLIC_ALLOW_GROQ must be true or false")
        return cls(tuple(origins),
                   bounded_env("AMENDLENS_PUBLIC_REQUESTS_PER_MINUTE", 120, 6000),
                   bounded_env("AMENDLENS_PUBLIC_MAX_BODY_BYTES", 65536, 262144),
                   bounded_env("AMENDLENS_PUBLIC_INFERENCE_REQUESTS", 1, 4),
                   allow_groq_raw in {"true", "1"})


class PublicAPILimits:
    def __init__(self, app, deployment):
        self.app = app
        self.deployment = deployment
        self.arrivals = deque()
        self.active_inferences = 0

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            await self.app(scope, receive, send)
            return

        async def reject(status, detail, retry_after=None):
            headers = {"Retry-After": str(retry_after)} if retry_after is not None else None
            await JSONResponse({"detail": detail}, status_code=status, headers=headers)(scope, receive, send)

        headers = Headers(scope=scope)
        if any(origin not in self.deployment.origins for origin in headers.getlist("origin")):
            await reject(403, "origin_not_allowed")
            return
        now = monotonic()
        while self.arrivals and now - self.arrivals[0] >= 60:
            self.arrivals.popleft()
        if len(self.arrivals) >= self.deployment.requests_per_minute:
            await reject(429, "rate_limit_exceeded", max(1, ceil(60 - (now - self.arrivals[0]))))
            return
        self.arrivals.append(now)

        lengths = headers.getlist("content-length")
        if lengths:
            if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit():
                await reject(400, "invalid_content_length")
                return
            length = lengths[0].lstrip("0") or "0"
            max_body = self.deployment.body_bytes
            if len(length) > len(str(max_body)) or int(length) > max_body:
                await reject(413, "request_body_too_large")
                return

        inference = scope["method"] == "POST" and scope["path"].rstrip("/") in INFERENCE_PATHS
        if inference:
            if self.active_inferences >= self.deployment.inference_requests:
                await reject(503, "awareness_busy", 1)
                return
            self.active_inferences += 1
        try:
            body = bytearray()
            try:
                async with asyncio.timeout(10):
                    while True:
                        message = await receive()
                        if message["type"] == "http.disconnect":
                            return
                        chunk = message.get("body", b"")
                        if len(body) + len(chunk) > self.deployment.body_bytes:
                            await reject(413, "request_body_too_large")
                            return
                        body.extend(chunk)
                        if not message.get("more_body", False):
                            break
            except TimeoutError:
                await reject(408, "request_body_timeout")
                return

            async def replay():
                nonlocal body
                if body is None:
                    return await receive()
                message = {"type": "http.request", "body": bytes(body), "more_body": False}
                body = None
                return message

            started = False

            async def track(message):
                nonlocal started
                if message["type"] == "http.response.start":
                    started = True
                    raw_headers = list(message.get("headers", []))
                    names = {name.lower() for name, _ in raw_headers}
                    if b"x-content-type-options" not in names:
                        raw_headers.append((b"x-content-type-options", b"nosniff"))
                    if b"cache-control" not in names:
                        raw_headers.append((b"cache-control", b"no-store"))
                    message = {**message, "headers": raw_headers}
                await send(message)

            try:
                await self.app(scope, replay, track)
            except Exception:
                # Avoid writing request text, query strings or exception payloads to logs.
                LOGGER.error("Public API request failed")
                if not started:
                    await reject(500, "awareness_processing_failed" if inference else "request_failed")
        finally:
            if inference:
                self.active_inferences -= 1
