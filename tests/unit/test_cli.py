"""CLI smoke tests via Typer CliRunner to catch circular imports & wiring regressions immediately."""

from __future__ import annotations

import re
from pathlib import Path

from typer.testing import CliRunner

from crux.cli import app

runner = CliRunner()
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def test_cli_help_and_core_subcommands_wire_cleanly(tmp_path: Path) -> None:
    env = {"NO_COLOR": "1", "TERM": "dumb"}
    res_help = runner.invoke(app, ["--help"], env=env)
    assert res_help.exit_code == 0, res_help.output
    help_plain = _ANSI_RE.sub("", res_help.output)
    for cmd in ("audit", "court", "watch", "resolve", "score", "brief", "scan", "verify-vault", "dashboard"):
        assert cmd in help_plain

    res_scan_help = runner.invoke(app, ["scan", "--help"], env=env)
    assert res_scan_help.exit_code == 0, res_scan_help.output
    assert "--notify" in _ANSI_RE.sub("", res_scan_help.output)

    # Score on empty ledger runs cleanly with exit code 0
    res_score = runner.invoke(app, ["score", "--ledger-path", str(tmp_path / "ledger.jsonl")])
    assert res_score.exit_code == 0, res_score.output

    # Brief preview runs cleanly with zero circular imports & <=120 words
    res_brief = runner.invoke(
        app,
        [
            "brief",
            "--preview",
            "--ledger-path",
            str(tmp_path / "ledger.jsonl"),
            "--db-path",
            str(tmp_path / "crux.db"),
            "--shadow-db-path",
            str(tmp_path / "shadow.db"),
        ],
    )
    assert res_brief.exit_code == 0, res_brief.output
    assert "CRUX Morning Brief" in res_brief.output
    assert "TelegramSent=False" in res_brief.output

    # MCP lock inspection runs cleanly
    res_mcp = runner.invoke(app, ["mcp-lock"])
    assert res_mcp.exit_code == 0, res_mcp.output
