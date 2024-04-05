"""devtrace - Lightweight function tracing with Chrome DevTools timeline export."""

from devtrace.tracer import Span, Tracer, TraceEvent, get_global_tracer
from devtrace.decorators import trace
from devtrace.async_tracing import patch_event_loop, unpatch_event_loop

__all__ = [
    "Span",
    "Tracer",
    "TraceEvent",
    "get_global_tracer",
    "patch_event_loop",
    "trace",
    "unpatch_event_loop",
]
__version__ = "0.2.0"
