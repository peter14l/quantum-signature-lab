"""Deterministic QDS benchmark runner and JSON/CSV summary exporter."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from qslab.analysis import TrialOutcome, independent_binomial_tail, run_monte_carlo
from qslab.attacks import ForgeryAttack, ImpersonationAttack, ReplayAttack
from qslab.protocols import WALLDEN_P1_PROFILE_ID, WalldenP1Config, get_protocol_profile
from qslab.quantum import ValidationError

_PROFILE_ALIASES: dict[str, str] = {
    "educational-demo": WALLDEN_P1_PROFILE_ID,
}


def resolve_profile_id(requested_profile: str) -> tuple[str, str | None]:
    """Resolve a requested profile identifier or approved alias to a canonical profile ID."""
    canonical = _PROFILE_ALIASES.get(requested_profile, requested_profile)
    note: str | None = None
    if canonical != requested_profile:
        note = (
            f"Requested profile alias {requested_profile!r} mapped to canonical profile "
            f"{canonical!r}."
        )
    get_protocol_profile(canonical)
    return canonical, note


def run_benchmark_suite(
    *,
    trials: int,
    profile_id: str,
    seed: int,
    output_dir: Path | str = Path("artifacts"),
) -> dict[str, Any]:
    """Run all 4 canonical scenarios deterministically and write JSON and CSV summaries."""
    if isinstance(trials, bool) or not isinstance(trials, int) or not (1 <= trials <= 10_000):
        raise ValidationError(f"trials must be an integer in [1, 10000]; got {trials!r}.")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValidationError(f"seed must be an integer >= 0; got {seed!r}.")

    canonical_profile_id, alias_note = resolve_profile_id(profile_id)
    profile = get_protocol_profile(canonical_profile_id)
    config = WalldenP1Config(
        sequence_length=64,
        s_a=0.05,
        s_v=0.10,
        bind_session_id=True,
        channel_noise=0.0,
    )

    def _honest_trial(rng: np.random.Generator, idx: int) -> TrialOutcome:
        sid = f"bench-honest-{idx}"
        dist = profile.prepare_distribution(rng=rng, session_id=sid, config=config)
        sig = profile.create_signature(dist, 0, session_id=sid)
        ver = profile.verify_signature(dist, sig, role="direct_bob", expected_session_id=sid)
        return TrialOutcome(
            accepted=ver.accepted,
            mismatch_count=ver.mismatch_count,
            total_checked=ver.checked_positions,
        )

    def _replay_trial(rng: np.random.Generator, idx: int) -> TrialOutcome:
        attack = ReplayAttack(
            role="direct_bob",
            message=1,
            original_session_id=f"bench-orig-{idx}",
            target_session_id=f"bench-target-{idx}",
        )
        outcome = attack.run(profile, rng=rng, config=config)
        return TrialOutcome(
            accepted=outcome.accepted,
            mismatch_count=outcome.mismatch_count,
            total_checked=outcome.checked_positions,
        )

    def _forgery_trial(rng: np.random.Generator, idx: int) -> TrialOutcome:
        attack = ForgeryAttack(
            attacker_mode="malicious_bob",
            target_message=1,
            session_id=f"bench-forgery-{idx}",
        )
        outcome = attack.run(profile, rng=rng, config=config)
        return TrialOutcome(
            accepted=outcome.accepted,
            mismatch_count=outcome.mismatch_count,
            total_checked=outcome.checked_positions,
        )

    def _impersonation_trial(rng: np.random.Generator, idx: int) -> TrialOutcome:
        attack = ImpersonationAttack(
            claimed_identity="alice",
            has_classical_auth=False,
            knows_signing_record=False,
            target_message=1,
            session_id=f"bench-impersonation-{idx}",
        )
        outcome = attack.run(profile, rng=rng, config=config)
        return TrialOutcome(
            accepted=outcome.accepted,
            mismatch_count=outcome.mismatch_count,
            total_checked=outcome.checked_positions,
        )

    k_fail_forgery = math.ceil(config.s_v * config.sequence_length - 1e-12)
    analytical_probs = {
        "honest": 1.0,
        "replay": 0.0,
        "forgery": 1.0 - independent_binomial_tail(config.sequence_length, k_fail_forgery, 0.125),
        "impersonation": 0.0,
    }

    scenario_runners = {
        "honest": _honest_trial,
        "replay": _replay_trial,
        "forgery": _forgery_trial,
        "impersonation": _impersonation_trial,
    }

    scenario_summaries: list[dict[str, Any]] = []
    for scenario_name, trial_fn in scenario_runners.items():
        mc = run_monte_carlo(
            trials=trials,
            seed=seed,
            trial_fn=trial_fn,
            complexity_notes=(
                f"Benchmark scenario {scenario_name!r}: {trials} seeded trials, "
                f"sequence_length={config.sequence_length}."
            ),
        )
        ci = mc.metrics.confidence_interval
        scenario_summaries.append(
            {
                "scenario": scenario_name,
                "trials": mc.trials,
                "seed": mc.seed,
                "accepted_count": mc.metrics.accepted,
                "rejected_count": mc.metrics.rejected,
                "empirical_success_rate": mc.metrics.acceptance_rate,
                "rejection_rate": mc.metrics.rejection_rate,
                "analytical_probability": analytical_probs[scenario_name],
                "confidence_interval": {
                    "method": ci.method,
                    "confidence_level": ci.confidence_level,
                    "lower": ci.lower,
                    "upper": ci.upper,
                },
                "mean_mismatch_rate": mc.metrics.mean_mismatch_rate,
                "runtime_ms": mc.metrics.runtime_ms,
                "peak_memory_bytes": mc.metrics.peak_memory_bytes,
            }
        )

    scaling_trials = min(trials, 50)
    scaling_summary: list[dict[str, Any]] = []
    for seq_len in (16, 32, 64):
        scale_cfg = WalldenP1Config(
            sequence_length=seq_len,
            s_a=config.s_a,
            s_v=config.s_v,
            bind_session_id=True,
            channel_noise=0.0,
        )

        def _scale_trial(
            rng: np.random.Generator, idx: int, *, _cfg: WalldenP1Config = scale_cfg
        ) -> TrialOutcome:
            sid = f"scale-{_cfg.sequence_length}-{idx}"
            dist = profile.prepare_distribution(rng=rng, session_id=sid, config=_cfg)
            sig = profile.create_signature(dist, 0, session_id=sid)
            ver = profile.verify_signature(dist, sig, role="direct_bob", expected_session_id=sid)
            return TrialOutcome(
                accepted=ver.accepted,
                mismatch_count=ver.mismatch_count,
                total_checked=ver.checked_positions,
            )

        scale_mc = run_monte_carlo(trials=scaling_trials, seed=seed, trial_fn=_scale_trial)
        scaling_summary.append(
            {
                "sequence_length": seq_len,
                "trials": scaling_trials,
                "runtime_ms": scale_mc.metrics.runtime_ms,
                "peak_memory_bytes": scale_mc.metrics.peak_memory_bytes,
            }
        )

    sec_model = profile.describe_security_model()
    summary: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "requested_profile": profile_id,
        "protocol_profile_id": canonical_profile_id,
        "profile_alias_note": alias_note,
        "trials": trials,
        "seed": seed,
        "parameters": {
            "sequence_length": config.sequence_length,
            "s_a": config.s_a,
            "s_v": config.s_v,
            "bind_session_id": config.bind_session_id,
            "channel_noise": config.channel_noise,
        },
        "scenarios": scenario_summaries,
        "scaling_summary": scaling_summary,
        "assumptions": list(sec_model.assumptions),
        "limitations": [
            *profile.info.limitations,
            (
                "Empirical benchmark rates are finite-sample simulation estimates, "
                "not a formal security proof."
            ),
        ],
    }

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    json_path = out_path / "benchmark_summary.json"
    json_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    csv_path = out_path / "benchmark_summary.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "protocol_profile_id",
                "requested_profile",
                "scenario",
                "trials",
                "seed",
                "accepted_count",
                "rejected_count",
                "empirical_success_rate",
                "analytical_probability",
                "ci_method",
                "ci_lower",
                "ci_upper",
                "mean_mismatch_rate",
                "runtime_ms",
                "peak_memory_bytes",
            ]
        )
        for row in scenario_summaries:
            ci_dict = row["confidence_interval"]
            writer.writerow(
                [
                    canonical_profile_id,
                    profile_id,
                    row["scenario"],
                    row["trials"],
                    row["seed"],
                    row["accepted_count"],
                    row["rejected_count"],
                    row["empirical_success_rate"],
                    row["analytical_probability"],
                    ci_dict["method"],
                    ci_dict["lower"],
                    ci_dict["upper"],
                    row["mean_mismatch_rate"],
                    row["runtime_ms"],
                    "" if row["peak_memory_bytes"] is None else row["peak_memory_bytes"],
                ]
            )

    return summary


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m qslab.benchmarks",
        description="Run bounded deterministic QDS simulation benchmarks.",
    )
    parser.add_argument(
        "--trials",
        type=int,
        default=1000,
        help="Number of Monte Carlo trials per scenario (1..10000).",
    )
    parser.add_argument(
        "--profile",
        type=str,
        default=WALLDEN_P1_PROFILE_ID,
        help="Approved protocol profile ID (or alias 'educational-demo').",
    )
    parser.add_argument(
        "--seed",
        type=int,
        required=True,
        help="Explicit non-negative integer seed for deterministic RNG.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts"),
        help="Directory to write benchmark_summary.json and benchmark_summary.csv.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Parse CLI arguments and run the benchmark suite."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    summary = run_benchmark_suite(
        trials=args.trials,
        profile_id=args.profile,
        seed=args.seed,
        output_dir=args.output_dir,
    )
    print(
        f"Benchmark complete for profile={summary['protocol_profile_id']} "
        f"(trials={summary['trials']}, seed={summary['seed']})."
    )
    return 0
