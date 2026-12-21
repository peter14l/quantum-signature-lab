"""Analytical and empirical probability helpers for quantum-signature evaluation."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ConfidenceInterval:
    """Binomial confidence interval with explicit method metadata."""

    method: str
    lower: float
    upper: float
    confidence_level: float

    def __post_init__(self) -> None:
        if not self.method:
            raise ValueError("ConfidenceInterval.method must be a non-empty string.")
        if not (0.0 < self.confidence_level < 1.0) or not math.isfinite(self.confidence_level):
            raise ValueError(
                f"confidence_level must be finite and in (0, 1); got {self.confidence_level}."
            )
        if not (0.0 <= self.lower <= self.upper <= 1.0):
            raise ValueError(
                f"Interval bounds must satisfy 0 <= lower <= upper <= 1; "
                f"got [{self.lower}, {self.upper}]."
            )


def _validate_binomial_counts(successes: int, trials: int) -> None:
    if isinstance(trials, bool) or not isinstance(trials, int) or trials < 1:
        raise ValueError(f"trials must be an integer >= 1; got {trials!r}.")
    if (
        isinstance(successes, bool)
        or not isinstance(successes, int)
        or successes < 0
        or successes > trials
    ):
        raise ValueError(f"successes must be an integer in [0, {trials}]; got {successes!r}.")


def _inverse_standard_normal_cdf_two_sided(confidence_level: float) -> float:
    """Return z > 0 such that P(|Z| <= z) = confidence_level for Z ~ N(0, 1).

    Uses ``math.erf(z / sqrt(2)) == confidence_level`` solved by bracketing and
    bisection to IEEE-754 float64 precision without external dependencies.
    """
    if (
        not isinstance(confidence_level, (int, float))
        or isinstance(confidence_level, bool)
        or not math.isfinite(confidence_level)
        or not (0.0 < confidence_level < 1.0)
    ):
        raise ValueError(
            f"confidence_level must be finite and in (0, 1); got {confidence_level!r}."
        )

    low = 0.0
    high = 1.0
    while math.erf(high) < confidence_level:
        high *= 2.0

    for _ in range(80):
        mid = 0.5 * (low + high)
        if math.erf(mid) < confidence_level:
            low = mid
        else:
            high = mid

    return 0.5 * (low + high) * math.sqrt(2.0)


def empirical_rate(successes: int, trials: int) -> float:
    """Compute the empirical success rate ``successes / trials``."""
    _validate_binomial_counts(successes, trials)
    return successes / trials


def wilson_interval(
    successes: int,
    trials: int,
    *,
    confidence_level: float = 0.95,
) -> ConfidenceInterval:
    """Compute the Wilson score confidence interval for a binomial proportion."""
    _validate_binomial_counts(successes, trials)
    z = _inverse_standard_normal_cdf_two_sided(confidence_level)
    z_sq = z * z
    n = float(trials)
    p_hat = successes / n

    denom = 1.0 + z_sq / n
    center = (p_hat + z_sq / (2.0 * n)) / denom
    half_width = (z * math.sqrt((p_hat * (1.0 - p_hat)) / n + z_sq / (4.0 * n * n))) / denom

    lower = max(0.0, min(1.0, center - half_width))
    upper = max(0.0, min(1.0, center + half_width))
    if lower > upper:
        lower = upper

    return ConfidenceInterval(
        method="wilson",
        lower=lower,
        upper=upper,
        confidence_level=float(confidence_level),
    )


def independent_binomial_tail(n: int, k_min: int, p: float) -> float:
    """Compute ``P(X >= k_min)`` for ``X ~ Binomial(n, p)``.

    This is an analytical helper for independent, identically distributed
    Bernoulli trials. It is NOT a formal QDS security bound.
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError(f"n must be an integer >= 0; got {n!r}.")
    if isinstance(k_min, bool) or not isinstance(k_min, int):
        raise ValueError(f"k_min must be an integer; got {k_min!r}.")
    if (
        not isinstance(p, (int, float))
        or isinstance(p, bool)
        or not math.isfinite(p)
        or not (0.0 <= p <= 1.0)
    ):
        raise ValueError(f"p must be finite and in [0.0, 1.0]; got {p!r}.")

    if k_min <= 0:
        return 1.0
    if k_min > n:
        return 0.0
    if p == 0.0:
        return 0.0
    if p == 1.0:
        return 1.0

    log_p = math.log(p)
    log_q = math.log1p(-p)
    log_n_fact = math.lgamma(n + 1)

    terms = [
        math.exp(
            log_n_fact - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * log_p + (n - k) * log_q
        )
        for k in range(k_min, n + 1)
    ]
    total = math.fsum(terms)
    return max(0.0, min(1.0, total))
