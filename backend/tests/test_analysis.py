"""Unit tests for qslab.analysis probability, metrics, and Monte Carlo runner."""

from __future__ import annotations

import math

import numpy as np
import pytest

from qslab.analysis import (
    ConfidenceInterval,
    MonteCarloResult,
    TrialOutcome,
    VerificationMetrics,
    compute_verification_metrics,
    empirical_rate,
    independent_binomial_tail,
    run_monte_carlo,
    wilson_interval,
)


def test_wilson_interval_edge_and_golden_cases() -> None:
    z_95 = 1.959963984540054
    z_sq = z_95 * z_95

    # 0/N: lower must clamp cleanly to 0.0, upper = z^2 / (N + z^2)
    ci_zero = wilson_interval(0, 100, confidence_level=0.95)
    assert ci_zero.method == "wilson"
    assert ci_zero.confidence_level == 0.95
    assert ci_zero.lower == 0.0
    assert math.isclose(ci_zero.upper, z_sq / (100.0 + z_sq), rel_tol=1e-9, abs_tol=1e-12)

    # N/N: upper must clamp cleanly to 1.0, lower = N / (N + z^2)
    ci_all = wilson_interval(100, 100, confidence_level=0.95)
    assert ci_all.upper == 1.0
    assert math.isclose(ci_all.lower, 100.0 / (100.0 + z_sq), rel_tol=1e-9, abs_tol=1e-12)

    # 1/1: upper = 1.0, lower = 1 / (1 + z^2)
    ci_one = wilson_interval(1, 1, confidence_level=0.95)
    assert ci_one.upper == 1.0
    expected_lower_one = 1.0 / (1.0 + z_sq)
    assert math.isclose(ci_one.lower, expected_lower_one, rel_tol=1e-9, abs_tol=1e-12)

    # Symmetric 50/100 case
    ci_half = wilson_interval(50, 100, confidence_level=0.95)
    assert math.isclose(ci_half.lower + ci_half.upper, 1.0, abs_tol=1e-12)
    assert 0.40 < ci_half.lower < 0.41
    assert 0.59 < ci_half.upper < 0.60


def test_wilson_interval_and_empirical_rate_validation() -> None:
    for bad_trials in (0, -1, True):
        with pytest.raises(ValueError):
            wilson_interval(0, bad_trials)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            empirical_rate(0, bad_trials)  # type: ignore[arg-type]

    for bad_successes in (-1, 11, False):
        if isinstance(bad_successes, bool):
            with pytest.raises(ValueError):
                wilson_interval(bad_successes, 10)  # type: ignore[arg-type]
        else:
            with pytest.raises(ValueError):
                wilson_interval(bad_successes, 10)
            with pytest.raises(ValueError):
                empirical_rate(bad_successes, 10)

    for bad_cl in (0.0, 1.0, -0.1, 1.1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            wilson_interval(5, 10, confidence_level=bad_cl)

    assert empirical_rate(3, 12) == 0.25


def test_confidence_interval_validation() -> None:
    with pytest.raises(ValueError):
        ConfidenceInterval(method="", lower=0.1, upper=0.5, confidence_level=0.95)
    with pytest.raises(ValueError):
        ConfidenceInterval(method="wilson", lower=0.6, upper=0.5, confidence_level=0.95)
    with pytest.raises(ValueError):
        ConfidenceInterval(method="wilson", lower=-0.1, upper=0.5, confidence_level=0.95)
    with pytest.raises(ValueError):
        ConfidenceInterval(method="wilson", lower=0.1, upper=0.5, confidence_level=1.0)


def test_independent_binomial_tail_golden_and_boundary_cases() -> None:
    # P(X >= 2) for Binomial(3, 0.5) = 3/8 + 1/8 = 0.5
    assert math.isclose(independent_binomial_tail(3, 2, 0.5), 0.5, abs_tol=1e-12)

    # P(X >= 3) for Binomial(4, 0.25) = 4*(0.25^3)*0.75 + 0.25^4 = 13/256
    assert math.isclose(independent_binomial_tail(4, 3, 0.25), 13.0 / 256.0, abs_tol=1e-12)

    # Boundary cases
    assert independent_binomial_tail(5, 0, 0.3) == 1.0
    assert independent_binomial_tail(5, -2, 0.3) == 1.0
    assert independent_binomial_tail(5, 6, 0.3) == 0.0
    assert independent_binomial_tail(5, 1, 0.0) == 0.0
    assert independent_binomial_tail(5, 5, 1.0) == 1.0
    assert independent_binomial_tail(0, 0, 0.5) == 1.0
    assert independent_binomial_tail(0, 1, 0.5) == 0.0

    # Invalid inputs
    with pytest.raises(ValueError):
        independent_binomial_tail(-1, 0, 0.5)
    with pytest.raises(ValueError):
        independent_binomial_tail(5, 1, -0.01)
    with pytest.raises(ValueError):
        independent_binomial_tail(5, 1, 1.01)
    with pytest.raises(ValueError):
        independent_binomial_tail(5, 1, float("nan"))


def test_compute_verification_metrics_and_trial_outcome_validation() -> None:
    outcomes = (
        TrialOutcome(accepted=True, mismatch_count=1, total_checked=10),
        TrialOutcome(accepted=False, mismatch_count=4, total_checked=10),
        TrialOutcome(accepted=True, mismatch_count=0, total_checked=10),
    )
    metrics = compute_verification_metrics(
        outcomes,
        confidence_level=0.95,
        runtime_ms=12.5,
        peak_memory_bytes=2048,
        complexity_notes="O(trials)",
    )
    assert isinstance(metrics, VerificationMetrics)
    assert metrics.trials == 3
    assert metrics.accepted == 2
    assert metrics.rejected == 1
    assert math.isclose(metrics.acceptance_rate, 2.0 / 3.0)
    assert math.isclose(metrics.rejection_rate, 1.0 / 3.0)
    assert math.isclose(metrics.mean_mismatch_rate, (0.1 + 0.4 + 0.0) / 3.0)
    assert metrics.mismatch_counts == (1, 4, 0)
    assert metrics.runtime_ms == 12.5
    assert metrics.peak_memory_bytes == 2048
    assert metrics.complexity_notes == "O(trials)"

    with pytest.raises(ValueError):
        compute_verification_metrics(())
    with pytest.raises(ValueError):
        compute_verification_metrics(outcomes, runtime_ms=-1.0)
    with pytest.raises(ValueError):
        compute_verification_metrics(outcomes, peak_memory_bytes=-1)
    with pytest.raises(ValueError):
        TrialOutcome(accepted=True, mismatch_count=5, total_checked=4)
    with pytest.raises(ValueError):
        TrialOutcome(accepted=True, mismatch_count=-1, total_checked=4)


def test_run_monte_carlo_determinism_validation_and_resources() -> None:
    def trial_fn(rng: np.random.Generator, trial_idx: int) -> TrialOutcome:
        flips = rng.integers(0, 2, size=20)
        mismatches = int(np.sum(flips))
        accepted = mismatches <= 10
        return TrialOutcome(
            accepted=accepted,
            mismatch_count=mismatches,
            total_checked=20,
            events=({"trial": trial_idx, "mismatches": mismatches},),
        )

    res1 = run_monte_carlo(
        trials=25,
        seed=42,
        trial_fn=trial_fn,
        confidence_level=0.95,
        complexity_notes="25 Bernoulli trials",
        measure_memory=True,
    )
    res2 = run_monte_carlo(
        trials=25,
        seed=42,
        trial_fn=trial_fn,
        confidence_level=0.95,
        complexity_notes="25 Bernoulli trials",
        measure_memory=True,
    )
    res_other = run_monte_carlo(
        trials=25,
        seed=99,
        trial_fn=trial_fn,
        measure_memory=False,
    )

    assert isinstance(res1, MonteCarloResult)
    assert res1.seed == 42
    assert res1.trials == 25
    assert res1.trial_outcomes == res2.trial_outcomes
    assert res1.metrics.accepted == res2.metrics.accepted
    assert res1.metrics.rejected == res2.metrics.rejected
    assert res1.metrics.acceptance_rate == res2.metrics.acceptance_rate
    assert res1.metrics.rejection_rate == res2.metrics.rejection_rate
    assert res1.metrics.confidence_interval == res2.metrics.confidence_interval
    assert res1.metrics.mean_mismatch_rate == res2.metrics.mean_mismatch_rate
    assert res1.metrics.mismatch_counts == res2.metrics.mismatch_counts
    assert res1.metrics.complexity_notes == "25 Bernoulli trials"

    assert res1.metrics.runtime_ms >= 0.0
    assert res1.metrics.peak_memory_bytes is not None
    assert res1.metrics.peak_memory_bytes >= 0

    assert res_other.metrics.peak_memory_bytes is None
    assert res_other.trial_outcomes != res1.trial_outcomes

    with pytest.raises(ValueError):
        run_monte_carlo(0, 42, trial_fn)
    with pytest.raises(ValueError):
        run_monte_carlo(-3, 42, trial_fn)
    with pytest.raises(ValueError):
        run_monte_carlo(5, -1, trial_fn)
