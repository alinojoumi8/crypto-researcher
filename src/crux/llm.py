"""Venice AI / LiteLLM OpenAI-compatible client with Gate V6.1 budget & doom-loop controls."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from .security.doom_loop import DoomLoopBreaker


@dataclass(frozen=True)
class LLMResponse:
    model: str
    content: str
    prompt_tokens: int
    completion_tokens: int


def load_local_env(env_path: Path | str = Path(".env")) -> None:
    """Load key=value pairs from local .env into process env without overwriting explicit env vars."""
    p = Path(env_path)
    if not p.exists():
        return
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


async def chat_completion(
    *,
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    temperature: float = 0.1,
    max_tokens: int = 1200,
    use_litellm_gateway: bool = False,
    breaker: DoomLoopBreaker | None = None,
) -> LLMResponse:
    """Execute a chat completion via Venice AI (default) or external LiteLLM Gateway."""
    load_local_env()

    if use_litellm_gateway:
        base_url = os.getenv("LITELLM_BASE_URL", "http://127.0.0.1:4000").rstrip("/") + "/v1"
        api_key = os.getenv("LITELLM_VIRTUAL_KEY") or os.getenv("LITELLM_MASTER_KEY", "")
        chosen_model = model or "auditor-synthesis"
    else:
        base_url = os.getenv("VENICE_BASE_URL", "https://api.venice.ai/api/v1").rstrip("/")
        api_key = os.getenv("VENICE_API_KEY", "")
        chosen_model = model or os.getenv("VENICE_DEFAULT_MODEL", "deepseek-v4-1-flash-uncensored")

    if not api_key:
        raise RuntimeError("Missing VENICE_API_KEY (or LITELLM key) in environment / .env")

    if breaker is not None:
        breaker.record_call("llm_chat", {"model": chosen_model, "prompt_len": len(user_prompt), "prompt_head": user_prompt[:120]})

    payload: dict[str, Any] = {
        "model": chosen_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if "api.venice.ai" in base_url:
        # Disable Venice's default persona prompt so strict Gate D forensic rules stay deterministic
        payload["venice_parameters"] = {"include_venice_system_prompt": False}

    async with httpx.AsyncClient(follow_redirects=False, timeout=90.0) as client:
        resp = await client.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

    choice = data["choices"][0]["message"]["content"] or ""
    usage = data.get("usage", {})
    return LLMResponse(
        model=str(data.get("model", chosen_model)),
        content=choice.strip(),
        prompt_tokens=int(usage.get("prompt_tokens", 0)),
        completion_tokens=int(usage.get("completion_tokens", 0)),
    )
