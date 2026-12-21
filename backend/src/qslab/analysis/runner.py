"""Deterministic Monte Carlo runner for reproducible simulation trials."""

from __future__ import annotations

import time
import tracemalloc
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from qslab.analysis.metrics import VerificationMetrics, compute_verification_metrics


@dataclass(frozen=True)
class TrialOutcome:
    """Outcome of a single simulation trial."""

    accepted: bool
    mismatch_count: int
    total_checked: int
    events: tuple[dict[str, object], ...] = ()

    def __post_init__(self) -> None:
        if (
            isinstance(self.mismatch_count, bool)
            or not isinstance(self.mismatch_count, int)
            or self.mismatch_count < 0
        ):
            raise ValueError(
                f"mismatch_count must be an integer >= 0; got {self.mismatch_count!r}."
            )
        if (
            isinstance(self.total_checked, bool)
            or not isinstance(self.total_checked, int)
            or self.total_checked < 0
        ):
            raise ValueError(f"total_checked must be an integer >= 0; got {self.total_checked!r}.")
        if self.mismatch_count > self.total_checked:
            raise ValueError(
                f"mismatch_count ({self.mismatch_count}) cannot exceed "
                f"total_checked ({self.total_checked})."
            )


@dataclass(frozen=True)
class MonteCarloResult:
    """Complete reproducible result of a Monte Carlo experiment."""

    seed: int
    trials: int
    metrics: VerificationMetrics
    trial_outcomes: tuple[TrialOutcome, ...]


def run_monte_carlo(
    trials: int,
    seed: int,
    trial_fn: Callable[[np.random.Generator, int], TrialOutcome],
    *,
    confidence_level: float = 0.95,
    complexity_notes: str = "",
    measure_memory: bool = True,
) -> MonteCarloResult:
    """Run ``trials`` deterministic simulation trials using child RNGs spawned from ``seed``."""
    if isinstance(trials, bool) or not isinstance(trials, int) or trials < 1:
        raise ValueError(f"trials must be an integer >= 1; got {trials!r}.")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError(f"seed must be an integer >= 0; got {seed!r}.")

    child_seeds = np.random.SeedSequence(seed).spawn(trials)
    outcomes: list[TrialOutcome] = []

    was_tracing = tracemalloc.is_tracing()
    started_tracing = False
    if measure_memory and not was_tracing:
        tracemalloc.start()
        started_tracing = True

    start_time = time.perf_counter()
    try:
        for trial_idx, child_seed in enumerate(child_seeds):
            trial_rng = np.random.default_rng(child_seed)
            outcome = trial_fn(trial_rng, trial_idx)
            outcomes.append(outcome)

        runtime_ms = (time.perf_counter() - start_time) * 1000.0
        peak_memory_bytes: int | None = None
        if measure_memory:
            _, peak_memory_bytes = tracemalloc.get_traced_memory()
    finally:
        if started_tracing:
            tracemalloc.stop()

    outcome_tuple = tuple(outcomes)
    metrics = compute_verification_metrics(
        outcome_tuple,
        confidence_level=confidence_level,
        runtime_ms=runtime_ms,
        peak_memory_bytes=peak_memory_bytes,
        complexity_notes=complexity_notes,
    )

    return MonteCarloResult(
        seed=seed,
        trials=trials,
        metrics=metrics,
        trial_outcomes=outcome_tuple,
    )
