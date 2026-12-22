"""Framework-independent application service for Quantum Signature Lab."""

from __future__ import annotations

import csv
import io
import math
import uuid
from collections import Counter, OrderedDict
from datetime import UTC, datetime
from typing import Any

import numpy as np

from qslab.analysis import TrialOutcome, independent_binomial_tail, run_monte_carlo
from qslab.attacks import ForgeryAttack, ForgeryMode, ImpersonationAttack, ReplayAttack
from qslab.protocols import (
    ProtocolEvent,
    WalldenP1Config,
    get_protocol_profile,
    list_protocol_profiles,
)
from qslab.quantum import (
    HADAMARD,
    StateVector,
    ValidationError,
    apply_unitary,
    computational_basis_state,
    density_matrix_from_state_vector,
    estimate_density_matrix_bytes,
    estimate_statevector_bytes,
    measurement_probabilities,
    pauli_basis_measurement,
    pauli_operator,
    sample_measurements,
    single_qubit_state,
)
from qslab.schemas.models import (
    ComplexNumber,
    ConfidenceIntervalModel,
    ExperimentRequest,
    ExperimentResult,
    ForgeryAttackerConfig,
    HealthResponse,
    ImpersonationAttackerConfig,
    MismatchBinModel,
    PauliGate,
    ProtocolEventModel,
    ProtocolProfileDetail,
    ProtocolProfileSummary,
    ReplayAttackerConfig,
    StateInspectRequest,
    StateInspectResponse,
    StateMeasureRequest,
    StateMeasureResponse,
    StatePreset,
)

SIMULATOR_VERSION = "0.1.0"
MAX_STORED_EXPERIMENTS = 200

_EXPERIMENT_STORE: OrderedDict[str, ExperimentResult] = OrderedDict()

_PROFILE_SUMMARIES: dict[str, str] = {
    "wallden_p1_educational": (
        "Educational BB84-style quantum digital signature profile (Wallden et al. 2015, P1) "
        "with 50/50 recipient symmetrization and explicit idealization disclosures."
    ),
}

_DEFAULT_WALLDEN_P1_PARAMETERS: dict[str, Any] = {
    "sequence_length": 32,
    "s_a": 0.05,
    "s_v": 0.10,
    "message": 0,
    "channel_noise": 0.0,
    "bind_session_id": True,
}


class NotFoundError(Exception):
    """Raised when a requested protocol profile or experiment record does not exist."""


def clear_experiment_store() -> None:
    """Clear the in-memory bounded experiment store (primarily for tests)."""
    _EXPERIMENT_STORE.clear()


def _store_experiment(result: ExperimentResult) -> None:
    while len(_EXPERIMENT_STORE) >= MAX_STORED_EXPERIMENTS:
        _EXPERIMENT_STORE.popitem(last=False)
    _EXPERIMENT_STORE[result.experiment_id] = result


def _prepare_single_qubit_state(
    *,
    preset: StatePreset | None,
    theta: float | None,
    phi: float | None,
    gates: list[PauliGate],
) -> StateVector:
    if preset == "|0>":
        state = computational_basis_state("0")
    elif preset == "|1>":
        state = computational_basis_state("1")
    elif preset == "|+>":
        state = single_qubit_state(math.pi / 2.0, 0.0)
    elif preset == "|->":
        state = single_qubit_state(math.pi / 2.0, math.pi)
    elif preset is None and theta is not None and phi is not None:
        state = single_qubit_state(theta, phi)
    else:
        raise ValidationError("Provide either a valid 'preset' or both 'theta' and 'phi'.")

    for gate in gates:
        unitary = HADAMARD if gate == "H" else pauli_operator(gate)
        state = apply_unitary(unitary, state)
    return state


def _format_event(event: ProtocolEvent, *, step_override: int | None = None) -> ProtocolEventModel:
    detail_str = ", ".join(f"{k}={v}" for k, v in event.detail.items()) if event.detail else ""
    accepted_val = event.detail.get("accepted")
    if accepted_val is True:
        status: str = "pass"
    elif accepted_val is False:
        status = "fail"
    else:
        status = "info"

    return ProtocolEventModel(
        step=event.step if step_override is None else step_override,
        actor=event.actor,
        action=event.action,
        detail=detail_str,
        status=status,  # type: ignore[arg-type]
    )


def get_health() -> HealthResponse:
    """Return service health and simulator version."""
    return HealthResponse(status="ok", version=SIMULATOR_VERSION)


def list_protocols() -> list[ProtocolProfileSummary]:
    """List all registered QDS protocol profiles."""
    summaries: list[ProtocolProfileSummary] = []
    for info in list_protocol_profiles():
        summaries.append(
            ProtocolProfileSummary(
                profile_id=info.profile_id,
                name=info.name,
                status=info.status,
                citation=info.citation,
                summary=_PROFILE_SUMMARIES.get(info.profile_id, info.name),
            )
        )
    return summaries


def get_protocol_detail(profile_id: str) -> ProtocolProfileDetail:
    """Return detailed metadata, assumptions, and limitations for ``profile_id``."""
    try:
        profile = get_protocol_profile(profile_id)
    except ValidationError as exc:
        raise NotFoundError(str(exc)) from exc

    info = profile.info
    return ProtocolProfileDetail(
        profile_id=info.profile_id,
        name=info.name,
        status=info.status,
        citation=info.citation,
        summary=_PROFILE_SUMMARIES.get(info.profile_id, info.name),
        roles=["direct_bob", "forwarded_charlie"],
        default_parameters=dict(_DEFAULT_WALLDEN_P1_PARAMETERS),
        assumptions=list(info.assumptions),
        limitations=list(info.limitations),
    )


def inspect_state(req: StateInspectRequest) -> StateInspectResponse:
    """Prepare a single-qubit state, apply gates, and return exact state/density representations."""
    state = _prepare_single_qubit_state(
        preset=req.preset,
        theta=req.theta,
        phi=req.phi,
        gates=req.gates,
    )
    dm = density_matrix_from_state_vector(state)

    state_vector = [ComplexNumber(real=float(z.real), imag=float(z.imag)) for z in state.amplitudes]
    density_matrix = [
        [ComplexNumber(real=float(z.real), imag=float(z.imag)) for z in row] for row in dm.matrix
    ]

    return StateInspectResponse(
        num_qubits=state.num_qubits,
        dimension=state.dim,
        state_vector=state_vector,
        density_matrix=density_matrix,
        norm=float(np.linalg.norm(state.amplitudes)),
        trace=float(np.real(np.trace(dm.matrix))),
        purity=float(dm.purity()),
        memory_bytes={
            "statevector": estimate_statevector_bytes(state.num_qubits),
            "density_matrix": estimate_density_matrix_bytes(state.num_qubits),
        },
    )


def measure_state(req: StateMeasureRequest) -> StateMeasureResponse:
    """Compute exact Born probabilities and deterministic sampled shot counts."""
    state = _prepare_single_qubit_state(
        preset=req.preset,
        theta=req.theta,
        phi=req.phi,
        gates=req.gates,
    )
    measurement = pauli_basis_measurement(req.basis)
    exact_probs = measurement_probabilities(measurement, state)
    probabilities = {
        label: float(prob) for label, prob in zip(measurement.labels, exact_probs, strict=True)
    }

    rng = np.random.default_rng(req.seed)
    sample_result = sample_measurements(measurement, state, rng=rng, shots=req.shots)
    counts = {
        label: int(count)
        for label, count in zip(sample_result.labels, sample_result.counts, strict=True)
    }
    empirical_frequencies = {label: count / req.shots for label, count in counts.items()}

    return StateMeasureResponse(
        basis=req.basis,
        shots=req.shots,
        seed=req.seed,
        counts=counts,
        probabilities=probabilities,
        empirical_frequencies=empirical_frequencies,
    )


def run_experiment(req: ExperimentRequest) -> ExperimentResult:
    """Execute a deterministic Monte Carlo QDS experiment and store its immutable result."""
    try:
        profile = get_protocol_profile(req.protocol_profile_id)
    except ValidationError as exc:
        raise NotFoundError(str(exc)) from exc

    params = req.parameters
    base_config = WalldenP1Config(
        sequence_length=params.sequence_length,
        s_a=params.s_a,
        s_v=params.s_v,
        bind_session_id=params.bind_session_id,
        channel_noise=params.channel_noise,
    )

    sample_events: list[ProtocolEventModel] = []
    extra_assumptions: list[str] = []
    extra_limitations: list[str] = []

    if req.scenario == "honest":

        def trial_fn(rng: np.random.Generator, trial_idx: int) -> TrialOutcome:
            session_id = f"honest-{trial_idx}"
            dist = profile.prepare_distribution(rng=rng, session_id=session_id, config=base_config)
            sig = profile.create_signature(dist, params.message, session_id=session_id)
            expected_sid = session_id if base_config.bind_session_id else None
            ver = profile.verify_signature(
                dist,
                sig,
                role="direct_bob",
                expected_session_id=expected_sid,
            )
            if trial_idx == 0:
                combined = [*dist.events, *sig.events, *ver.events]
                sample_events.extend(
                    _format_event(ev, step_override=idx + 1) for idx, ev in enumerate(combined)
                )
            return TrialOutcome(
                accepted=ver.accepted,
                mismatch_count=ver.mismatch_count,
                total_checked=ver.checked_positions,
            )

    elif req.scenario == "replay":
        assert isinstance(req.attacker, ReplayAttackerConfig)
        replay_cfg = WalldenP1Config(
            sequence_length=params.sequence_length,
            s_a=params.s_a,
            s_v=params.s_v,
            bind_session_id=req.attacker.target_session_bound,
            channel_noise=params.channel_noise,
        )
        intercepted_msg = req.attacker.intercepted_message

        def trial_fn(rng: np.random.Generator, trial_idx: int) -> TrialOutcome:
            attack = ReplayAttack(
                role="direct_bob",
                message=intercepted_msg,
                original_session_id=f"orig-{trial_idx}",
                target_session_id=f"target-{trial_idx}",
            )
            outcome = attack.run(profile, rng=rng, config=replay_cfg)
            if trial_idx == 0:
                extra_assumptions.extend(outcome.capabilities.assumptions)
                extra_limitations.extend(outcome.capabilities.limitations)
                sample_events.extend(
                    _format_event(ev, step_override=idx + 1)
                    for idx, ev in enumerate(outcome.events)
                )
            return TrialOutcome(
                accepted=outcome.accepted,
                mismatch_count=outcome.mismatch_count,
                total_checked=outcome.checked_positions,
            )

    elif req.scenario == "forgery":
        assert isinstance(req.attacker, ForgeryAttackerConfig)
        forgery_mode: ForgeryMode = (
            "external_guess" if req.attacker.strategy == "random_guess" else "malicious_bob"
        )
        forged_msg = req.attacker.forged_message
        known_frac = req.attacker.known_fraction if forgery_mode == "malicious_bob" else 0.0

        def trial_fn(rng: np.random.Generator, trial_idx: int) -> TrialOutcome:
            attack = ForgeryAttack(
                attacker_mode=forgery_mode,
                target_message=forged_msg,
                session_id=f"forgery-{trial_idx}",
                known_fraction=known_frac,
            )
            outcome = attack.run(profile, rng=rng, config=base_config)
            if trial_idx == 0:
                extra_assumptions.extend(outcome.capabilities.assumptions)
                extra_limitations.extend(outcome.capabilities.limitations)
                sample_events.extend(
                    _format_event(ev, step_override=idx + 1)
                    for idx, ev in enumerate(outcome.events)
                )
            return TrialOutcome(
                accepted=outcome.accepted,
                mismatch_count=outcome.mismatch_count,
                total_checked=outcome.checked_positions,
            )

    else:  # req.scenario == "impersonation"
        assert isinstance(req.attacker, ImpersonationAttackerConfig)
        has_auth = req.attacker.spoof_authenticated_channel
        knows_record = False
        target_role = req.attacker.target_role

        def trial_fn(rng: np.random.Generator, trial_idx: int) -> TrialOutcome:
            attack = ImpersonationAttack(
                claimed_identity=target_role,
                has_classical_auth=has_auth,
                knows_signing_record=knows_record,
                target_message=params.message,
                session_id=f"impersonation-{trial_idx}",
            )
            outcome = attack.run(profile, rng=rng, config=base_config)
            if trial_idx == 0:
                extra_assumptions.extend(outcome.capabilities.assumptions)
                extra_limitations.extend(outcome.capabilities.limitations)
                sample_events.extend(
                    _format_event(ev, step_override=idx + 1)
                    for idx, ev in enumerate(outcome.events)
                )
            return TrialOutcome(
                accepted=outcome.accepted,
                mismatch_count=outcome.mismatch_count,
                total_checked=outcome.checked_positions,
            )

    complexity_notes = (
        f"Monte Carlo simulation over {req.trials} independent seeded trials; "
        f"each trial prepares and measures {params.sequence_length} single-qubit BB84 states "
        "per candidate message in O(L) time and O(1) qubit state-vector memory."
    )
    mc_result = run_monte_carlo(
        trials=req.trials,
        seed=req.seed,
        trial_fn=trial_fn,
        complexity_notes=complexity_notes,
    )

    counts_by_mismatch = Counter(mc_result.metrics.mismatch_counts)
    mismatch_bins = [
        MismatchBinModel(
            label=str(mismatch_val),
            count=count,
            fraction=count / req.trials,
        )
        for mismatch_val, count in sorted(counts_by_mismatch.items())
    ]

    sec_model = profile.describe_security_model()
    assumptions = list(dict.fromkeys([*sec_model.assumptions, *extra_assumptions]))
    limitations = list(
        dict.fromkeys(
            [
                *profile.info.limitations,
                *extra_limitations,
                (
                    "Empirical Monte Carlo rates are finite-sample estimates, "
                    "not a formal security proof."
                ),
            ]
        )
    )

    analytical_probability: float | None = None
    if params.channel_noise == 0.0:
        seq_len = params.sequence_length
        if req.scenario == "honest":
            analytical_probability = 1.0
        elif req.scenario == "replay":
            assert isinstance(req.attacker, ReplayAttackerConfig)
            analytical_probability = 0.0 if req.attacker.target_session_bound else 1.0
        elif req.scenario == "forgery":
            assert isinstance(req.attacker, ForgeryAttackerConfig)
            k_fail = math.ceil(params.s_v * seq_len - 1e-12)
            if req.attacker.strategy == "random_guess" or req.attacker.known_fraction == 0.0:
                analytical_probability = 1.0 - independent_binomial_tail(seq_len, k_fail, 0.25)
            elif req.attacker.known_fraction == 1.0:
                analytical_probability = 1.0 - independent_binomial_tail(seq_len, k_fail, 0.125)
        elif req.scenario == "impersonation":
            assert isinstance(req.attacker, ImpersonationAttackerConfig)
            if not req.attacker.spoof_authenticated_channel:
                analytical_probability = 0.0
            else:
                k_fail = math.ceil(params.s_a * seq_len - 1e-12)
                analytical_probability = 1.0 - independent_binomial_tail(seq_len, k_fail, 0.25)

    ci = mc_result.metrics.confidence_interval
    result = ExperimentResult(
        experiment_id=f"exp-{uuid.uuid4().hex[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        simulator_version=SIMULATOR_VERSION,
        protocol_profile_id=req.protocol_profile_id,
        scenario=req.scenario,
        seed=req.seed,
        trials=req.trials,
        assumptions=assumptions,
        limitations=limitations,
        parameters=req.parameters.model_dump(),
        attacker=req.attacker.model_dump() if req.attacker is not None else None,
        empirical_success_rate=mc_result.metrics.acceptance_rate,
        accepted_count=mc_result.metrics.accepted,
        rejected_count=mc_result.metrics.rejected,
        rejection_rate=mc_result.metrics.rejection_rate,
        confidence_interval=ConfidenceIntervalModel(
            method=ci.method,
            confidence_level=ci.confidence_level,
            lower=ci.lower,
            upper=ci.upper,
        ),
        analytical_probability=analytical_probability,
        security_bound=None,
        mismatch_distribution=mismatch_bins,
        runtime_ms=mc_result.metrics.runtime_ms,
        peak_memory_bytes=mc_result.metrics.peak_memory_bytes,
        complexity_notes=mc_result.metrics.complexity_notes,
        events=sample_events,
    )
    _store_experiment(result)
    return result


def get_experiment(experiment_id: str) -> ExperimentResult:
    """Retrieve a previously executed experiment result by ``experiment_id``."""
    result = _EXPERIMENT_STORE.get(experiment_id)
    if result is None:
        raise NotFoundError(f"Experiment {experiment_id!r} was not found in the in-memory store.")
    return result


def export_experiment_json(experiment_id: str) -> str:
    """Serialize an experiment record as formatted JSON."""
    result = get_experiment(experiment_id)
    return result.model_dump_json(indent=2)


def export_experiment_csv(experiment_id: str) -> str:
    """Serialize an experiment record as a two-column ``field,value`` CSV."""
    result = get_experiment(experiment_id)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["field", "value"])
    rows: list[tuple[str, str]] = [
        ("experiment_id", result.experiment_id),
        ("created_at", result.created_at),
        ("simulator_version", result.simulator_version),
        ("protocol_profile_id", result.protocol_profile_id),
        ("scenario", result.scenario),
        ("seed", str(result.seed)),
        ("trials", str(result.trials)),
        ("empirical_success_rate", str(result.empirical_success_rate)),
        (
            "confidence_interval",
            f"{result.confidence_interval.method} "
            f"({result.confidence_interval.confidence_level}): "
            f"[{result.confidence_interval.lower}, {result.confidence_interval.upper}]",
        ),
        (
            "analytical_probability",
            "null" if result.analytical_probability is None else str(result.analytical_probability),
        ),
        (
            "security_bound",
            "null" if result.security_bound is None else str(result.security_bound),
        ),
        ("runtime_ms", str(result.runtime_ms)),
        ("complexity_notes", result.complexity_notes),
        ("assumptions", " | ".join(result.assumptions)),
        ("limitations", " | ".join(result.limitations)),
    ]
    for field_name, value in rows:
        writer.writerow([field_name, value])
    return buf.getvalue()
