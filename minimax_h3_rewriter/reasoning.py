"""Short-lived diagnostics for the two writers with a reasoning output.

The receiving tab owns the record. Never broadcast it, cache it as an answer,
attach it to an exception, or save it in workflow/history metadata.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import contextmanager
from contextvars import ContextVar

EVENT = "minimax_h3_rewriter.reasoning"
MAX_CHARS = 1 << 20
_current = ContextVar("h3_reasoning", default=None)


def current():
    return _current.get()


class Attempt:
    def __init__(self):
        self.reset()

    def reset(self):
        self.text = ""
        self.tokens = None
        self.finish = None
        self.status = None

    def update(self, text, usage=None):
        usage = usage if isinstance(usage, dict) else {}
        self.text = text if isinstance(text, str) else ""
        tokens = usage.get("completion_tokens")
        if type(tokens) is int and tokens >= 0:
            self.tokens = tokens
        self.finish = usage.get("finish_reason") or self.finish

    def failed(self, error):
        code = getattr(error, "code", None)
        if (isinstance(error, asyncio.CancelledError) or code == "cancelled"
                or type(error).__name__ == "InterruptProcessingException"):
            self.status = "interrupted"
        else:
            self.status = "failed"

    def payload(self):
        status = self.status or "completed"
        if status != "interrupted":
            if self.finish in ("length", "max_tokens"):
                status = "limit"
            elif self.finish == "repetition":
                status = "repetition"
        return {"text": self.text[-MAX_CHARS:], "truncated": len(self.text) > MAX_CHARS,
                "tokens": self.tokens, "status": status}


def _recipient():
    from server import PromptServer

    server = PromptServer.instance
    try:
        from comfy_execution.progress import get_progress_state
    except ImportError:
        return server, server.client_id
    return server, getattr(get_progress_state(), "client_id", getattr(server, "client_id", None))


@contextmanager
def capture(node_id, node_type, model, extra_pnginfo=None):
    """Report one generation even when its caller has to raise."""
    try:
        server, sid = _recipient() if node_id is not None else (None, None)
    except Exception:
        server, sid = None, None
    attempt = Attempt()
    handle = _current.set(attempt)
    try:
        yield attempt
    except BaseException as error:
        attempt.failed(error)
        raise
    finally:
        _current.reset(handle)
        if sid:
            try:
                workflow = (extra_pnginfo or {}).get("workflow") or {}
                server.send_sync(EVENT, {"node": str(node_id), "type": node_type,
                                         "workflow": workflow.get("id"), "model": model,
                                         **attempt.payload()}, sid)
            except Exception:
                logging.getLogger(__name__).debug("Could not deliver the reasoning preview.")
