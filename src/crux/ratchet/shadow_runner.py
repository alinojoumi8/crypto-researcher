"""Prospective Forward-Only Playbook Shadow Ratchet & Meta-Postmortem PR Drafter (CRUX-20, CRUX-21, Gate V5.1).

ANTI-LEAKAGE INVARIANT (Gate V5.1):
Historical LLM back-replay is PHYSICALLY FORBIDDEN (`LookaheadLeakageError`).
Every candidate playbook carries an immutable `created_at_utc` timestamp; shadow predictions are ONLY
accepted for events strictly observed AFTER `created_at_utc`, and promotion ALWAYS requires human PR approval.
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from ..ledger.scoring import ResolvedForecast, compute_calibration_report

_CALIBRATION_ALPHA_RE = re.compile(r"^\s*baseline_shrinkage_alpha\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*$", re.MULTILINE)


def _derive_prediction_from_candidate_playbook(
    candidate_path: str,
    *,
    p_champion: Decimal,
    p_baseline: Decimal,
) -> Decimal | None:
    """Read an explicit calibration rule from the candidate playbook file itself, if declared.

    Returns `None` when the candidate playbook does not specify an executable calibration rule
    (never fabricates a hardcoded universal blend across distinct candidates).
    """
    path = Path(candidate_path)
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    m = _CALIBRATION_ALPHA_RE.search(text)
    if not m:
        return None
    try:
        alpha = Decimal(m.group(1))
    except InvalidOperation:
        return None
    if not (Decimal("0") <= alpha <= Decimal("1")):
        return None
    p_chall = (p_champion * (Decimal("1") - alpha) + p_baseline * alpha).quantize(Decimal("0.0001"))
    return max(Decimal("0.01"), min(Decimal("0.99"), p_chall))


class LookaheadLeakageError(RuntimeError):
    """Raised when a caller attempts to evaluate a candidate playbook on pre-creation historical data."""


@dataclass(frozen=True)
class ShadowCandidate:
    candidate_id: str
    parent_playbook: str
    candidate_path: str
    playbook_sha256: str
    created_at_utc: datetime
    status: str  # SHADOW_ACTIVE | READY_FOR_HUMAN_PR | PROMOTED | REJECTED
    trial_number: int


@dataclass(frozen=True)
class PairedShadowObservation:
    obs_id: str
    candidate_id: str
    protocol_slug: str
    observed_at_utc: datetime
    p_champion: Decimal
    p_challenger: Decimal
    p_baseline: Decimal
    outcome: int | None


class ShadowRatchetStore:
    """SQLite WAL registry tracking cumulative N_trials and forward-only champion vs. challenger shadow runs."""

    def __init__(self, db_path: Path | str = Path(".crux-runtime/shadow_ratchet.db")) -> None:
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS shadow_candidates (
                    candidate_id TEXT PRIMARY KEY,
                    parent_playbook TEXT NOT NULL,
                    candidate_path TEXT NOT NULL,
                    playbook_sha256 TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    status TEXT NOT NULL,
                    trial_number INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS shadow_observations (
                    obs_id TEXT PRIMARY KEY,
                    candidate_id TEXT NOT NULL,
                    protocol_slug TEXT NOT NULL,
                    observed_at_utc TEXT NOT NULL,
                    p_champion TEXT NOT NULL,
                    p_challenger TEXT NOT NULL,
                    p_baseline TEXT NOT NULL,
                    outcome INTEGER,
                    FOREIGN KEY(candidate_id) REFERENCES shadow_candidates(candidate_id)
                );
                """
            )

    def get_cumulative_n_trials(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) FROM shadow_candidates").fetchone()
        return int(row[0]) if row else 0

    def register_candidate(
        self,
        *,
        candidate_id: str,
        parent_playbook: str,
        candidate_path: Path | str,
        created_at_utc: datetime | None = None,
    ) -> ShadowCandidate:
        p = Path(candidate_path)
        content = p.read_bytes() if p.exists() else candidate_id.encode("utf-8")
        sha = hashlib.sha256(content).hexdigest()
        ts = created_at_utc or datetime.now(timezone.utc)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        trial_num = self.get_cumulative_n_trials() + 1

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO shadow_candidates
                (candidate_id, parent_playbook, candidate_path, playbook_sha256, created_at_utc, status, trial_number)
                VALUES (?, ?, ?, ?, ?, 'SHADOW_ACTIVE', ?)
                """,
                (candidate_id, parent_playbook, str(p), sha, ts.isoformat(), trial_num),
            )
        return ShadowCandidate(
            candidate_id=candidate_id,
            parent_playbook=parent_playbook,
            candidate_path=str(p),
            playbook_sha256=sha,
            created_at_utc=ts,
            status="SHADOW_ACTIVE",
            trial_number=trial_num,
        )

    def get_candidate(self, candidate_id: str) -> ShadowCandidate:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM shadow_candidates WHERE candidate_id = ?", (candidate_id,)).fetchone()
        if row is None:
            raise KeyError(f"Unknown shadow candidate: {candidate_id}")
        return ShadowCandidate(
            candidate_id=row["candidate_id"],
            parent_playbook=row["parent_playbook"],
            candidate_path=row["candidate_path"],
            playbook_sha256=row["playbook_sha256"],
            created_at_utc=datetime.fromisoformat(row["created_at_utc"]),
            status=row["status"],
            trial_number=int(row["trial_number"]),
        )

    def list_candidates(self) -> list[ShadowCandidate]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM shadow_candidates ORDER BY trial_number ASC").fetchall()
        return [
            ShadowCandidate(
                candidate_id=r["candidate_id"],
                parent_playbook=r["parent_playbook"],
                candidate_path=r["candidate_path"],
                playbook_sha256=r["playbook_sha256"],
                created_at_utc=datetime.fromisoformat(r["created_at_utc"]),
                status=r["status"],
                trial_number=int(r["trial_number"]),
            )
            for r in rows
        ]

    def record_prospective_observation(
        self,
        *,
        obs_id: str,
        candidate_id: str,
        protocol_slug: str,
        observed_at_utc: datetime,
        p_champion: Decimal,
        p_challenger: Decimal,
        p_baseline: Decimal,
        outcome: int | None = None,
    ) -> PairedShadowObservation:
        """Record a paired champion vs. challenger prediction STRICTLY after candidate creation (Gate V5.1)."""
        cand = self.get_candidate(candidate_id)
        obs_ts = observed_at_utc if observed_at_utc.tzinfo else observed_at_utc.replace(tzinfo=timezone.utc)
        if obs_ts < cand.created_at_utc:
            raise LookaheadLeakageError(
                f"GATE V5.1 BLOCKED HISTORICAL BACK-REPLAY: observation {obs_ts.isoformat()} precedes "
                f"candidate {candidate_id} creation ({cand.created_at_utc.isoformat()}). "
                "Only prospective forward out-of-sample events are permitted."
            )
        if outcome is not None and outcome not in (0, 1):
            raise ValueError(f"Outcome must be 0, 1, or None; got {outcome}")

        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO shadow_observations
                (obs_id, candidate_id, protocol_slug, observed_at_utc, p_champion, p_challenger, p_baseline, outcome)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    obs_id,
                    candidate_id,
                    protocol_slug,
                    obs_ts.isoformat(),
                    str(p_champion),
                    str(p_challenger),
                    str(p_baseline),
                    outcome,
                ),
            )
        return PairedShadowObservation(
            obs_id=obs_id,
            candidate_id=candidate_id,
            protocol_slug=protocol_slug,
            observed_at_utc=obs_ts,
            p_champion=p_champion,
            p_challenger=p_challenger,
            p_baseline=p_baseline,
            outcome=outcome,
        )

    def resolve_observation(self, *, obs_id: str, outcome: int) -> None:
        if outcome not in (0, 1):
            raise ValueError("Unconditional Brier outcome must be 0 or 1")
        with self._connect() as conn:
            conn.execute("UPDATE shadow_observations SET outcome = ? WHERE obs_id = ?", (outcome, obs_id))

    def resolve_matching_observations(self, *, forecast_key: str, outcome: int) -> int:
        """Resolve all prospective shadow observations linked to `forecast_key` (`contract_id:pred_id`)."""
        if outcome not in (0, 1):
            raise ValueError("Unconditional Brier outcome must be 0 or 1")
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE shadow_observations SET outcome = ? WHERE (obs_id = ? OR obs_id LIKE ?) AND outcome IS NULL",
                (outcome, forecast_key, f"%::{forecast_key}"),
            )
            return int(cur.rowcount or 0)

    def record_live_shadow_forecast_for_active_candidates(
        self,
        *,
        forecast_key: str,
        protocol_slug: str,
        observed_at_utc: datetime,
        p_champion: Decimal,
        p_baseline: Decimal,
        candidate_predictions: dict[str, Decimal] | None = None,
    ) -> list[PairedShadowObservation]:
        """Record prospective shadow observations ONLY from actual candidate outputs or declared candidate rules.

        Never fabricates a uniform synthetic blend for candidates that have neither an explicit
        prospective prediction nor a declared calibration parameter inside `candidate_path`.
        """
        obs_ts = observed_at_utc if observed_at_utc.tzinfo else observed_at_utc.replace(tzinfo=timezone.utc)
        recorded: list[PairedShadowObservation] = []
        for cand in self.list_candidates():
            if cand.status != "SHADOW_ACTIVE":
                continue
            if obs_ts < cand.created_at_utc:
                continue
            p_chall: Decimal | None = None
            if candidate_predictions and cand.candidate_id in candidate_predictions:
                p_chall = max(Decimal("0.01"), min(Decimal("0.99"), candidate_predictions[cand.candidate_id]))
            else:
                p_chall = _derive_prediction_from_candidate_playbook(
                    cand.candidate_path,
                    p_champion=p_champion,
                    p_baseline=p_baseline,
                )
            if p_chall is None:
                continue
            obs = self.record_prospective_observation(
                obs_id=f"{cand.candidate_id}::{forecast_key}",
                candidate_id=cand.candidate_id,
                protocol_slug=protocol_slug,
                observed_at_utc=obs_ts,
                p_champion=p_champion,
                p_challenger=p_chall,
                p_baseline=p_baseline,
                outcome=None,
            )
            recorded.append(obs)
        return recorded

    def get_resolved_pairs(self, candidate_id: str) -> list[PairedShadowObservation]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM shadow_observations
                WHERE candidate_id = ? AND outcome IS NOT NULL
                ORDER BY observed_at_utc ASC
                """,
                (candidate_id,),
            ).fetchall()
        return [
            PairedShadowObservation(
                obs_id=r["obs_id"],
                candidate_id=r["candidate_id"],
                protocol_slug=r["protocol_slug"],
                observed_at_utc=datetime.fromisoformat(r["observed_at_utc"]),
                p_champion=Decimal(r["p_champion"]),
                p_challenger=Decimal(r["p_challenger"]),
                p_baseline=Decimal(r["p_baseline"]),
                outcome=int(r["outcome"]),
            )
            for r in rows
        ]

    def update_status(self, candidate_id: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE shadow_candidates SET status = ? WHERE candidate_id = ?", (status, candidate_id))


def draft_meta_postmortem_pr(
    *,
    resolved_forecasts: list[ResolvedForecast],
    base_playbook_path: Path = Path("crux-vault/playbooks/forensic-base.md"),
    candidates_dir: Path = Path("crux-vault/playbooks/candidates"),
    store: ShadowRatchetStore | None = None,
) -> tuple[ShadowCandidate, Path]:
    """Generate a weekly Meta-Postmortem candidate playbook PR targeting worst Brier error clusters."""
    now = datetime.now(timezone.utc)
    rep = compute_calibration_report(resolved_forecasts)
    candidates_dir.mkdir(parents=True, exist_ok=True)

    # Identify worst squared-error forecasts for targeted checklist tightening
    worst = sorted(
        resolved_forecasts,
        key=lambda f: (f.p_model - Decimal(f.outcome)) ** 2,
        reverse=True,
    )[:5]

    base_text = base_playbook_path.read_text(encoding="utf-8") if base_playbook_path.exists() else "# Crux Forensic Playbook\n"
    ratchet = store or ShadowRatchetStore()
    next_trial = ratchet.get_cumulative_n_trials() + 1
    cand_id = f"cand-{now.strftime('%Y%m%d-%H%M%S')}-t{next_trial}"
    cand_path = candidates_dir / f"{cand_id}.md"

    addendum_lines = [
        "",
        f"## Candidate Meta-Postmortem Patch (`{cand_id}` — HUMAN PR APPROVAL REQUIRED)",
        f"- **Generated (UTC):** {now.strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"- **Baseline Calibration Snapshot:** `n={rep.n_total}`, `Kish N_eff={rep.kish_n_eff}`, `Brier={rep.brier_model}`, `BSS={rep.brier_skill_score}`, `ECE={rep.ece_10bin}`",
        "- **Evaluation Policy (Gate V5.1):** Must run strictly in prospective forward shadow mode; ZERO historical back-replay allowed.",
        "",
        "### Targeted Calibration Refinements",
    ]
    if worst:
        for w in worst:
            sq_err = ((w.p_model - Decimal(w.outcome)) ** 2).quantize(Decimal("0.0001"))
            addendum_lines.append(
                f"- Tighten prior calibration on `{w.protocol_slug}` (`{w.contract_id}/{w.pred_id}`: predicted `{w.p_model}` vs outcome `{w.outcome}`, sq_err `{sq_err}`): weight live Polymarket/Deribit `p_baseline` (`{w.p_baseline}`) >= 40% when control-plane or liquidity telemetry is incomplete."
            )
    else:
        addendum_lines.append(
            "- Shrink extreme probability assignments (`p > 0.85` or `p < 0.15`) by 10% toward live Polymarket/Deribit `p_baseline` until Kish `N_eff >= 40`."
        )

    cand_path.write_text(base_text.rstrip() + "\n" + "\n".join(addendum_lines) + "\n", encoding="utf-8")
    cand = ratchet.register_candidate(
        candidate_id=cand_id,
        parent_playbook=str(base_playbook_path),
        candidate_path=cand_path,
        created_at_utc=now,
    )
    return cand, cand_path
