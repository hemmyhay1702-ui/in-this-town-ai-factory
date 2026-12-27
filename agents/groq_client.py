from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any


API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "qwen/qwen3.8-27b"


class GroqAPIError(RuntimeError):
    """Raised when Groq cannot return a usable completion."""


def chat_json(system_prompt: str, user_prompt: str, *, max_tokens: int = 7000) -> dict[str, Any]:
    """Call Groq's OpenAI-compatible chat endpoint and parse a JSON object.

    The API key is read only from the GROQ_API environment variable. No key is
    logged or included in exception messages.
    """
    api_key = os.getenv("GROQ_API", "").strip()
    if not api_key:
        raise GroqAPIError("GROQ_API is not configured.")
    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.75,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "InThisTownAIFactory/0.1 (GitHub Actions; https://github.com/hemmyhay1702-ui/in-this-town-ai-factory)",
        },
        method="POST",
    )
    last_error: Exception | None = None
    # Groq rate limits are shared by concurrent Phase 2/3 workflows. Allow
    # enough time for the rolling one-minute output-token window to clear.
    for attempt in range(4):
        retry_delay = min(2 ** attempt, 8)
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                response_data = json.loads(response.read().decode("utf-8"))
            content = response_data["choices"][0]["message"]["content"]
            result = json.loads(content)
            if not isinstance(result, dict):
                raise GroqAPIError("Groq returned JSON that was not an object.")
            return result
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            # Respect provider throttling windows instead of retrying immediately.
            if exc.code == 429:
                retry_after = exc.headers.get("Retry-After")
                lower_body = body.lower()
                # Output-tokens-per-minute throttles are rolling-window limits.
                # The provider retry hint can be shorter than the time needed
                # for enough token capacity to become available again.
                if "output tokens per minute" in lower_body or "otpm" in lower_body:
                    retry_delay = max(retry_delay, 65.0)
                match = re.search(r"try again in ([0-9.]+)s", body, re.IGNORECASE)
                if retry_after:
                    try:
                        retry_delay = max(retry_delay, float(retry_after) + 1.0)
                    except ValueError:
                        pass
                elif match:
                    retry_delay = max(retry_delay, float(match.group(1)) + 1.0)
                else:
                    retry_delay = max(retry_delay, 30.0)
            # Do not include request headers or secrets in surfaced errors.
            last_error = GroqAPIError(f"Groq API returned HTTP {exc.code}: {body[:1200]}")
            if exc.code not in {408, 429, 500, 502, 503, 504}:
                break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            last_error = GroqAPIError(f"Groq response/network error: {type(exc).__name__}: {exc}")
        if attempt < 2:
            time.sleep(retry_delay)
    raise last_error or GroqAPIError("Groq request failed.")
