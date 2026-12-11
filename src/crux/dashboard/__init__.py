"""Crux v2 Dark-Glass Intelligence Cockpit Web Dashboard."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .app import create_dashboard_app

__all__ = ["create_dashboard_app"]


def __getattr__(name: str):
    if name == "create_dashboard_app":
        from .app import create_dashboard_app

        return create_dashboard_app
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
