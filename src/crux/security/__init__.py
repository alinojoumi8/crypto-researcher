"""Hardened security perimeter primitives (Gates V3.1-V3.5, V4.1, V6.1)."""

from .doom_loop import DoomLoopBreaker, DoomLoopExceededError
from .mcp_pin import MCPPinError, compute_tools_sha256, verify_mcp_lock
from .prior_masker import AuditScope, DeterministicTaskSpec, MaskedQuery, mask_user_query
from .quarantine import QuarantinedNarrative, sanitize_untrusted_text
from .ssrf import ProxySecurityError, safe_http_get, safe_http_post, validate_public_https_url

__all__ = [
    "AuditScope",
    "DeterministicTaskSpec",
    "DoomLoopBreaker",
    "DoomLoopExceededError",
    "MCPPinError",
    "MaskedQuery",
    "ProxySecurityError",
    "QuarantinedNarrative",
    "compute_tools_sha256",
    "mask_user_query",
    "safe_http_get",
    "safe_http_post",
    "sanitize_untrusted_text",
    "validate_public_https_url",
    "verify_mcp_lock",
]
