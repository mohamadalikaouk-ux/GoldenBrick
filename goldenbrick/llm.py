"""One-shot structured Claude calls (JSON constrained by a schema) for agents that need a single answer."""
from __future__ import annotations

import json

from .agent import MODEL, empty_usage


class LLMError(RuntimeError):
    """The model call failed, was refused, or returned unusable output. Never replaced by invented data."""


def _usage(u) -> dict:
    out = empty_usage()
    out["input"] = getattr(u, "input_tokens", 0) or 0
    out["output"] = getattr(u, "output_tokens", 0) or 0
    out["cache_read"] = getattr(u, "cache_read_input_tokens", 0) or 0
    out["cache_write"] = getattr(u, "cache_creation_input_tokens", 0) or 0
    return out


def text_call(client, *, system: str, content, effort: str = "low", max_tokens: int = 3000) -> tuple[str, dict]:
    """Plain-text answer. Raises LLMError on refusal, truncation or an empty reply."""
    try:
        resp = client.messages.create(model=MODEL, max_tokens=max_tokens, system=system,
                                      messages=[{"role": "user", "content": content}],
                                      output_config={"effort": effort})
    except Exception as e:
        raise LLMError(f"{type(e).__name__}: {e}") from e
    usage = _usage(resp.usage)
    if resp.stop_reason in ("refusal", "max_tokens"):
        raise LLMError(f"model stopped with '{resp.stop_reason}'")
    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    if not text:
        raise LLMError("empty reply")
    return text, usage


def structured_call(client, *, system: str, content, schema: dict, effort: str = "low",
                    max_tokens: int = 6000) -> tuple[dict, dict]:
    """Return (parsed_json, usage). Raises LLMError on refusal, truncation or invalid JSON."""
    try:
        resp = client.messages.create(
            model=MODEL, max_tokens=max_tokens, system=system,
            messages=[{"role": "user", "content": content}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        )
    except Exception as e:                       # network/API errors surface as a failed task, not fake data
        raise LLMError(f"{type(e).__name__}: {e}") from e
    usage = _usage(resp.usage)
    if resp.stop_reason in ("refusal", "max_tokens"):
        raise LLMError(f"model stopped with '{resp.stop_reason}'")
    text = next((b.text for b in resp.content if b.type == "text"), "")
    try:
        return json.loads(text), usage
    except json.JSONDecodeError as e:
        raise LLMError(f"invalid JSON from model: {e}") from e
