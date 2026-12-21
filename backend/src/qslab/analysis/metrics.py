"""Verification metrics aggregation for Monte Carlo simulation runs."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from qslab.analysis.probability import (
    ConfidenceInterval,
    empirical_rate,
    wilson_interval,
)

if TYPE_CHECKING:
    from qslab.analysis.runner import TrialOutcome


@dataclass(frozen=True)
class VerificationMetrics:
    """Summary metrics and resource measurements for a set of verification trials."""

    trials: int
    accepted: int
    rejected: int
    acceptance_rate: float
    rejection_rate: float
    confidence_interval: ConfidenceInterval
    mean_mismatch_rate: float
    mismatch_counts: tuple[int, ...]
    runtime_ms: float
    peak_memory_bytes: int | None
    complexity_notes: str


def compute_verification_metrics(
    trial_outcomes: Sequence[TrialOutcome],
    *,
    confidence_level: float = 0.95,
    runtime_ms: float = 0.0,
    peak_memory_bytes: int | None = None,
    complexity_notes: str = "",
) -> VerificationMetrics:
    """Compute empirical rates, Wilson CI, and mismatch summary from trial outcomes."""
    trials = len(trial_outcomes)
    if trials < 1:
        raise ValueError("trial_outcomes must contain at least one TrialOutcome.")
    if not math.isfinite(runtime_ms) or runtime_ms < 0.0:
        raise ValueError(f"runtime_ms must be finite and >= 0.0; got {runtime_ms!r}.")
    if peak_memory_bytes is not None and (
        isinstance(peak_memory_bytes, bool)
        or not isinstance(peak_memory_bytes, int)
        or peak_memory_bytes < 0
    ):
        raise ValueError(
            f"peak_memory_bytes must be None or an integer >= 0; got {peak_memory_bytes!r}."
        )

    accepted = 0
    mismatch_counts: list[int] = []
    mismatch_rates: list[float] = []

    for idx, outcome in enumerate(trial_outcomes):
        if outcome.mismatch_count < 0 or outcome.total_checked < 0:
            raise ValueError(
                f"Trial {idx} has negative counts: mismatch_count={outcome.mismatch_count}, "
                f"total_checked={outcome.total_checked}."
            )
        if outcome.mismatch_count > outcome.total_checked:
            raise ValueError(
                f"Trial {idx} has mismatch_count ({outcome.mismatch_count}) > "
                f"total_checked ({outcome.total_checked})."
            )
        if outcome.accepted:
            accepted += 1
        mismatch_counts.append(outcome.mismatch_count)
        mismatch_rates.append(
            outcome.mismatch_count / outcome.total_checked if outcome.total_checked > 0 else 0.0
        )

    rejected = trials - accepted
    acceptance_rate = empirical_rate(accepted, trials)
    rejection_rate = empirical_rate(rejected, trials)
    ci = wilson_interval(accepted, trials, confidence_level=confidence_level)
    mean_mismatch_rate = math.fsum(mismatch_rates) / trials

    return VerificationMetrics(
        trials=trials,
        accepted=accepted,
        rejected=rejected,
        acceptance_rate=acceptance_rate,
        rejection_rate=rejection_rate,
        confidence_interval=ci,
        mean_mismatch_rate=mean_mismatch_rate,
        mismatch_counts=tuple(mismatch_counts),
        runtime_ms=float(runtime_ms),
        peak_memory_bytes=peak_memory_bytes,
        complexity_notes=complexity_notes,
    )
