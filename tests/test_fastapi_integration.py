"""Tests for the FastAPI / ASGI middleware integration."""

from __future__ import annotations

import pytest

from devtrace.integrations.fastapi import DevTraceMiddleware
from devtrace.tracer import Tracer


@pytest.fixture
def tracer():
    return Tracer()


def _make_http_scope(method: str = "GET", path: str = "/test") -> dict:
    """Create a minimal ASGI HTTP scope."""
    return {
        "type": "http",
        "method": method,
        "path": path,
        "query_string": b"",
        "headers": [],
    }


def _make_ws_scope(path: str = "/ws") -> dict:
    """Create a minimal ASGI WebSocket scope."""
    return {
        "type": "websocket",
        "path": path,
        "query_string": b"",
        "headers": [],
    }


class TestDevTraceMiddleware:
    """Test the ASGI middleware."""

    @pytest.mark.asyncio
    async def test_http_request_traced(self, tracer: Tracer):
        """An HTTP request should produce a trace span."""
        response_started = False

        async def inner_app(scope, receive, send):
            nonlocal response_started
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})
            response_started = True

        middleware = DevTraceMiddleware(inner_app, tracer=tracer)
        scope = _make_http_scope("GET", "/api/items")

        sent_messages = []

        async def receive():
            return {"type": "http.request", "body": b""}

        async def send(msg):
            sent_messages.append(msg)

        await middleware(scope, receive, send)

        assert response_started
        events = tracer.events
        assert len(events) == 1
        event = events[0]
        assert event.name == "GET /api/items"
        assert event.category == "http"
        assert event.args["http.method"] == "GET"
        assert event.args["http.path"] == "/api/items"
        assert event.args["http.status_code"] == 200

    @pytest.mark.asyncio
    async def test_post_request_traced(self, tracer: Tracer):
        async def inner_app(scope, receive, send):
            await send({"type": "http.response.start", "status": 201, "headers": []})
            await send({"type": "http.response.body", "body": b"created"})

        middleware = DevTraceMiddleware(inner_app, tracer=tracer)
        scope = _make_http_scope("POST", "/api/items")

        async def receive():
            return {"type": "http.request", "body": b"{}"}

        async def send(msg):
            pass

        await middleware(scope, receive, send)

        events = tracer.events
        assert len(events) == 1
        assert events[0].name == "POST /api/items"
        assert events[0].args["http.status_code"] == 201

    @pytest.mark.asyncio
    async def test_non_http_passthrough(self, tracer: Tracer):
        """Non-HTTP scopes (e.g. WebSocket) should pass through untraced."""
        called = False

        async def inner_app(scope, receive, send):
            nonlocal called
            called = True

        middleware = DevTraceMiddleware(inner_app, tracer=tracer)
        scope = _make_ws_scope()

        await middleware(scope, lambda: None, lambda msg: None)

        assert called
        assert len(tracer.events) == 0

    @pytest.mark.asyncio
    async def test_500_error_traced(self, tracer: Tracer):
        """Even if the app raises, the span should still be recorded."""

        async def inner_app(scope, receive, send):
            await send({"type": "http.response.start", "status": 500, "headers": []})
            raise RuntimeError("server error")

        middleware = DevTraceMiddleware(inner_app, tracer=tracer)
        scope = _make_http_scope("GET", "/fail")

        async def receive():
            return {"type": "http.request", "body": b""}

        async def send(msg):
            pass

        with pytest.raises(RuntimeError, match="server error"):
            await middleware(scope, receive, send)

        events = tracer.events
        assert len(events) == 1
        assert events[0].args["http.status_code"] == 500

    @pytest.mark.asyncio
    async def test_exception_before_response_start(self, tracer: Tracer):
        """If the app raises before sending response.start, status_code is not set."""

        async def inner_app(scope, receive, send):
            raise RuntimeError("early failure")

        middleware = DevTraceMiddleware(inner_app, tracer=tracer)
        scope = _make_http_scope("GET", "/crash")

        async def receive():
            return {"type": "http.request", "body": b""}

        async def send(msg):
            pass

        with pytest.raises(RuntimeError, match="early failure"):
            await middleware(scope, receive, send)

        events = tracer.events
        assert len(events) == 1
        assert "http.status_code" not in events[0].args

    @pytest.mark.asyncio
    async def test_uses_global_tracer_by_default(self):
        """When no tracer is passed, middleware uses the global tracer."""
        async def inner_app(scope, receive, send):
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b""})

        middleware = DevTraceMiddleware(inner_app)
        # Just verify it instantiates without error
        assert middleware.tracer is not None
