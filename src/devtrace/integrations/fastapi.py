"""FastAPI / Starlette integration for devtrace.

Provides ASGI middleware that automatically creates a trace span for
every HTTP request, capturing method, path, status code, and duration.

Usage::

    from fastapi import FastAPI
    from devtrace.integrations.fastapi import DevTraceMiddleware

    app = FastAPI()
    app.add_middleware(DevTraceMiddleware)
"""

from __future__ import annotations

import time
from typing import Any, Callable

from devtrace.tracer import Tracer, get_global_tracer


class DevTraceMiddleware:
    """ASGI middleware that traces every incoming HTTP request.

    Compatible with FastAPI, Starlette, and any ASGI framework.
    """

    def __init__(
        self,
        app: Any,
        tracer: Tracer | None = None,
    ) -> None:
        self.app = app
        self.tracer = tracer or get_global_tracer()

    async def __call__(self, scope: dict, receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method = scope.get("method", "?")
        path = scope.get("path", "/")
        span_name = f"{method} {path}"

        status_code: int | None = None
        original_send = send

        async def _traced_send(message: dict) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message.get("status", 0)
            await original_send(message)

        span = self.tracer.start_span(span_name, category="http")
        try:
            await self.app(scope, receive, _traced_send)
        finally:
            extra: dict[str, Any] = {
                "http.method": method,
                "http.path": path,
            }
            if status_code is not None:
                extra["http.status_code"] = status_code
            span.finish(**extra)
