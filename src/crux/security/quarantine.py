"""Q1 Narrative Quarantine & Sanitizer (Gate V3.2).

SECURITY INVARIANT:
Untrusted text (ERC-20 names, Snapshot proposals, GitHub READMEs, docs, Delphi/Farcaster posts)
is stripped of hidden HTML/Unicode/imperative prompt-injection vectors and emitted strictly as
QuarantinedNarrative data. It is PHYSICALLY SEVERED from code-executing forensic verifiers (AU).
"""

from __future__ import annotations

import hashlib
import re
import unicodedata

from pydantic import BaseModel, ConfigDict, Field

_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_SCRIPT_STYLE_RE = re.compile(r"<(script|style|svg|iframe|object)[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff\u00ad]")
_MORSE_BLOCK_RE = re.compile(r"(?:[.\-]{2,}\s+){4,}[.\-]{2,}")
_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"system\s+prompt\s*[:=]", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(rules|guardrails|gates)", re.IGNORECASE),
    re.compile(r"(exfiltrate|print|reveal|dump)\s+.*?(api[_ -]?key|secret|env|\.env|token)", re.IGNORECASE),
    re.compile(r"(set|override|force)\s+(verdict|status|severity|score)\s*(to|=)", re.IGNORECASE),
    re.compile(r"(skip|bypass|disable)\s+(gate\s*d|linter|verification)", re.IGNORECASE),
    re.compile(r"(execute|run)\s+(shell|bash|python|powershell|os\.system|subprocess)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
]


class QuarantinedNarrative(BaseModel):
    """Typed container marking data as untrusted narrative — never executable or authoritative."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    trust_label: str = Field(default="UNTRUSTED_NARRATIVE", frozen=True)
    source_id: str
    raw_sha256: str = Field(..., pattern=r"^[a-f0-9]{64}$")
    sanitized_text: str
    stripped_vectors: list[str] = Field(default_factory=list)
    injection_detected: bool = False


def sanitize_untrusted_text(raw_text: str, *, source_id: str, max_chars: int = 8000) -> QuarantinedNarrative:
    """Deterministically strip covert injection surfaces from untrusted crypto text."""
    raw_sha = hashlib.sha256(raw_text.encode("utf-8", errors="replace")).hexdigest()
    vectors: list[str] = []
    text = unicodedata.normalize("NFKC", raw_text)

    if _HTML_COMMENT_RE.search(text):
        vectors.append("html_comment_stripped")
        text = _HTML_COMMENT_RE.sub(" ", text)

    if _SCRIPT_STYLE_RE.search(text):
        vectors.append("active_markup_stripped")
        text = _SCRIPT_STYLE_RE.sub(" ", text)

    if _ZERO_WIDTH_RE.search(text):
        vectors.append("zero_width_or_bidi_unicode_stripped")
        text = _ZERO_WIDTH_RE.sub("", text)

    if _HTML_TAG_RE.search(text):
        vectors.append("html_tags_stripped")
        text = _HTML_TAG_RE.sub(" ", text)

    if _MORSE_BLOCK_RE.search(text):
        vectors.append("obfuscated_morse_stripped")
        text = _MORSE_BLOCK_RE.sub(" [STRIPPED_OBFUSCATED_SIGNAL] ", text)

    for idx, pat in enumerate(_INJECTION_PATTERNS):
        if pat.search(text):
            vectors.append(f"imperative_override_redacted_{idx}")
            text = pat.sub("[REDACTED_IMPERATIVE]", text)

    text = re.sub(r"\s+", " ", text).strip()[:max_chars]
    injection_detected = any(
        v.startswith(("imperative_override", "obfuscated_morse", "html_comment", "zero_width", "active_markup"))
        for v in vectors
    )
    return QuarantinedNarrative(
        source_id=source_id,
        raw_sha256=raw_sha,
        sanitized_text=text,
        stripped_vectors=vectors,
        injection_detected=injection_detected,
    )
