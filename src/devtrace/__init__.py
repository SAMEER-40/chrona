"""devtrace - Lightweight function tracing with Chrome DevTools timeline export."""

from devtrace.tracer import Tracer
from devtrace.decorators import trace

__all__ = ["Tracer", "trace"]
__version__ = "0.1.0"
