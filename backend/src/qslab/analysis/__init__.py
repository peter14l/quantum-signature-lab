"""Probability utilities, verification metrics, and deterministic Monte Carlo runner."""

from __future__ import annotations

from qslab.analysis.metrics import VerificationMetrics, compute_verification_metrics
from qslab.analysis.probability import (
    ConfidenceInterval,
    empirical_rate,
    independent_binomial_tail,
    wilson_interval,
)
from qslab.analysis.runner import MonteCarloResult, TrialOutcome, run_monte_carlo

__all__ = [
    "ConfidenceInterval",
    "MonteCarloResult",
    "TrialOutcome",
    "VerificationMetrics",
    "compute_verification_metrics",
    "empirical_rate",
    "independent_binomial_tail",
    "run_monte_carlo",
    "wilson_interval",
]
