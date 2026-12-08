"""Provider selection helpers for AIShoppingService.

Kept separate from agent.py so provider wiring (env/config inspection,
OpenAI SDK construction) can evolve without touching the core service.
Selection order: explicit callable > OpenAI > Featherless > none
(deterministic fallback).
"""

from __future__ import annotations

from typing import Any
from dataclasses import dataclass
import hashlib
import math
import re

OPENAI_DEFAULT_MODEL = "gpt-4o-mini"
FEATHERLESS_DEFAULT_MODEL = "meta-llama/Meta-Llama-3.1-8B-Instruct"
FEATHERLESS_BASE_URL = "https://api.featherless.ai/v1"


def select_provider(config: Any) -> dict:
    """Inspect config and describe the provider to use.

    Returns {"name": 'openai'|'featherless'|'', "model": str,
             "client_kwargs": dict}. Empty name means: no credentials, the
    service must use its deterministic fallback.
    """
    provider = (getattr(config, "AI_PROVIDER", "") or "").strip().lower()
    model = (getattr(config, "AI_MODEL", "") or "").strip()
    openai_key = getattr(config, "OPENAI_API_KEY", "") or ""
    featherless_key = getattr(config, "FEATHERLESS_API_KEY", "") or ""
    featherless_base = getattr(config, "FEATHERLESS_BASE_URL", "") or FEATHERLESS_BASE_URL

    if provider and provider not in {"openai", "featherless"}:
        raise ValueError("AI_PROVIDER must be 'openai' or 'featherless'.")
    if provider == "openai" and not openai_key:
        raise RuntimeError("AI_PROVIDER=openai requires OPENAI_API_KEY.")
    if provider == "featherless" and not featherless_key:
        raise RuntimeError("AI_PROVIDER=featherless requires FEATHERLESS_API_KEY.")

    timeout = float(getattr(config, "AI_TIMEOUT_SECONDS", 20.0))
    retries = getattr(config, "AI_MAX_RETRIES", 1)
    if not math.isfinite(timeout) or not 1 <= timeout <= 60:
        raise ValueError("AI_TIMEOUT_SECONDS must be between 1 and 60 seconds")
    if type(retries) is not int or not 0 <= retries <= 2:
        raise ValueError("AI_MAX_RETRIES must be an integer between 0 and 2")
    transport = {"timeout": timeout, "max_retries": retries}

    if provider == "openai" or (not provider and openai_key):
        return {
            "name": "openai",
            "model": model or OPENAI_DEFAULT_MODEL,
            "client_kwargs": {"api_key": openai_key, **transport},
        }
    if provider == "featherless" or (not provider and featherless_key):
        return {
            "name": "featherless",
            "model": model or FEATHERLESS_DEFAULT_MODEL,
            "client_kwargs": {"api_key": featherless_key, "base_url": featherless_base, **transport},
        }
    return {"name": "", "model": "", "client_kwargs": {}}


def build_client(client_kwargs: dict) -> Any:
    """Build an OpenAI SDK client (works for Featherless via base_url)."""
    try:
        import openai  # deferred import: only needed in provider-backed mode
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("openai SDK required for provider-backed mode") from exc
    return openai.OpenAI(**client_kwargs)


@dataclass(frozen=True)
class CompletionUsage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


@dataclass(frozen=True)
class CompletionObservation:
    kind: str
    provider: str | None
    requested_model: str | None
    reported_model: str | None
    response_id: str | None
    usage: CompletionUsage | None
    output_sha256: str | None


def _metadata_label(value):
    return value if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:/@+\-]{1,200}', value) else None


def _observation(response, content, model, provider):
    usage = getattr(response, 'usage', None)
    counts = tuple(getattr(usage, key, None) for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
    valid = all(type(number) is int and 0 <= number <= 10**9 for number in counts)
    usage = CompletionUsage(*counts) if valid and counts[2] >= counts[0] + counts[1] else None
    return CompletionObservation('provider-api-response', _metadata_label(provider),
        _metadata_label(model), _metadata_label(getattr(response, 'model', None)),
        _metadata_label(getattr(response, 'id', None)), usage,
        hashlib.sha256(content.encode('utf-8')).hexdigest() if isinstance(content, str) else None)


def complete(client: Any, model: str, messages: list[dict], response_format='json_object', *, provider='', observer=None) -> str | None:
    """Prompt JSON for incompatible gateways; all outputs still require validation."""
    if observer is not None and not callable(observer):
        raise ValueError('A callable completion observer is required')
    options = {'response_format': {'type': 'json_object'}} if response_format == 'json_object' else {}
    if provider == 'featherless' and model.startswith('Qwen/Qwen3'):
        # A single structured ranking response does not require an interleaved
        # reasoning/tool loop. Keep the bounded output budget for the final JSON.
        # https://featherless.ai/docs/chat-template-kwargs
        options['extra_body'] = {'chat_template_kwargs': {'enable_thinking': False}}
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.2,
        max_tokens=768,
        **options,
    )
    content = response.choices[0].message.content
    if observer is not None:
        # No prompt, credential, raw reply, reasoning or executable instruction is
        # passed to the sink. A failing sink cannot cause another SDK request.
        observer(_observation(response, content, model, provider))
    return content
