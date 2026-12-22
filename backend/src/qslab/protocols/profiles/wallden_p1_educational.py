"""Educational QDS profile grounded in Wallden et al. (2015), Protocol P1."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

from qslab.protocols.base import (
    DistributionRecord,
    ProtocolEvent,
    ProtocolProfileInfo,
    Role,
    SecurityModelDescription,
    SignatureArtifact,
    VerificationResult,
)
from qslab.quantum import (
    DensityMatrix,
    ProjectiveMeasurement,
    StateVector,
    ValidationError,
    computational_basis_state,
    density_matrix_from_state_vector,
    maximally_mixed_state,
    measure,
    pauli_basis_measurement,
    single_qubit_state,
)

PROFILE_ID = "wallden_p1_educational"
BB84Basis = Literal["Z", "X"]
BB84Symbol = tuple[BB84Basis, int]

_CANDIDATE_MESSAGES: tuple[int, ...] = (0, 1)

_BB84_STATES: dict[BB84Symbol, StateVector] = {
    ("Z", 0): computational_basis_state("0"),
    ("Z", 1): computational_basis_state("1"),
    ("X", 0): single_qubit_state(math.pi / 2.0, 0.0),
    ("X", 1): single_qubit_state(math.pi / 2.0, math.pi),
}

_BB84_MEASUREMENTS: dict[BB84Basis, ProjectiveMeasurement] = {
    "Z": pauli_basis_measurement("Z"),
    "X": pauli_basis_measurement("X"),
}


@dataclass(frozen=True, slots=True)
class WalldenP1Config:
    """Validated configuration parameters for ``wallden_p1_educational``."""

    sequence_length: int = 32
    s_a: float = 0.05
    s_v: float = 0.10
    bind_session_id: bool = True
    channel_noise: float = 0.0

    def __post_init__(self) -> None:
        if isinstance(self.sequence_length, bool) or not isinstance(self.sequence_length, int):
            raise ValidationError(
                f"sequence_length must be an integer; got {type(self.sequence_length).__name__}."
            )
        if not (4 <= self.sequence_length <= 512):
            raise ValidationError(
                f"sequence_length must be in [4, 512]; got {self.sequence_length}."
            )
        if self.sequence_length % 2 != 0:
            raise ValidationError(
                f"sequence_length must be even for 50/50 recipient symmetrization; "
                f"got {self.sequence_length}."
            )

        if isinstance(self.s_a, bool) or not isinstance(self.s_a, (int, float)):
            raise ValidationError(f"s_a must be a real number; got {self.s_a!r}.")
        if isinstance(self.s_v, bool) or not isinstance(self.s_v, (int, float)):
            raise ValidationError(f"s_v must be a real number; got {self.s_v!r}.")
        if not (math.isfinite(self.s_a) and math.isfinite(self.s_v)):
            raise ValidationError("s_a and s_v must be finite real numbers.")
        if not (0.0 < float(self.s_a) < float(self.s_v) < 0.5):
            raise ValidationError(
                f"Thresholds must satisfy 0.0 < s_a < s_v < 0.5; "
                f"got s_a={self.s_a}, s_v={self.s_v}."
            )

        if not isinstance(self.bind_session_id, bool):
            raise ValidationError(
                f"bind_session_id must be a bool; got {type(self.bind_session_id).__name__}."
            )

        if isinstance(self.channel_noise, bool) or not isinstance(self.channel_noise, (int, float)):
            raise ValidationError(
                f"channel_noise must be a real number; got {self.channel_noise!r}."
            )
        if not math.isfinite(self.channel_noise):
            raise ValidationError("channel_noise must be a finite real number.")
        if not (0.0 <= float(self.channel_noise) <= 0.5):
            raise ValidationError(f"channel_noise must be in [0.0, 0.5]; got {self.channel_noise}.")


def _resolve_config(config: WalldenP1Config | Mapping[str, Any] | None) -> WalldenP1Config:
    if config is None:
        return WalldenP1Config()
    if isinstance(config, WalldenP1Config):
        return config
    if isinstance(config, Mapping):
        try:
            return WalldenP1Config(**config)
        except TypeError as exc:
            raise ValidationError(f"Invalid WalldenP1Config parameters: {exc}") from exc
    raise ValidationError(
        f"config must be WalldenP1Config, a mapping, or None; got {type(config).__name__}."
    )


def _apply_symmetric_channel_noise(
    state: StateVector,
    noise: float,
) -> StateVector | DensityMatrix:
    """Apply symmetric single-qubit depolarizing noise with same-basis flip probability ``noise``.

    For ``noise == 0.0``, returns the pure ``StateVector`` unchanged.
    For ``noise > 0.0``, returns ``(1 - 2*noise)|psi><psi| + 2*noise*(I/2)``.
    """
    if noise == 0.0:
        return state
    pure_dm = density_matrix_from_state_vector(state)
    mixed_dm = maximally_mixed_state(1)
    weight = 2.0 * noise
    noisy_matrix = (1.0 - weight) * pure_dm.matrix + weight * mixed_dm.matrix
    return DensityMatrix(noisy_matrix)


def _validate_message(message: int) -> int:
    if isinstance(message, bool) or not isinstance(message, int) or message not in (0, 1):
        raise ValidationError(f"message must be 0 or 1; got {message!r}.")
    return message


def _validate_session_id(session_id: str) -> str:
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValidationError("session_id must be a non-empty string.")
    return session_id


class WalldenP1EducationalProfile:
    """Educational QDS profile implementing Wallden et al. (2015) Protocol P1 mechanics."""

    _INFO = ProtocolProfileInfo(
        profile_id=PROFILE_ID,
        name="Wallden et al. (2015) Protocol P1 — Educational Model",
        citation=(
            "P. Wallden, V. Dunjko, A. Kent, and E. Andersson, "
            "'Quantum digital signatures with quantum-key-distribution components', "
            "Phys. Rev. A 91, 042304 (2015)"
        ),
        status="approved_educational",
        assumptions=(
            "Single-qubit BB84 states {|0>, |1>, |+>, |->} with immediate projective measurement.",
            "Ideal authenticated classical channels for symmetrization and signature forwarding.",
            "Recipient symmetrization via random 50/50 record swap before signing.",
            "Optional session_id binding for educational replay experiments.",
        ),
        limitations=(
            "Educational small-L simulation model; NOT a formal security proof or production QDS.",
            "Omits optical loss, dark counts, multi-photon pulses, and detector imperfections.",
            "Does not compute composable finite-key security bounds.",
        ),
        parameter_schema={
            "type": "object",
            "properties": {
                "sequence_length": {
                    "type": "integer",
                    "minimum": 4,
                    "maximum": 512,
                    "multipleOf": 2,
                    "default": 32,
                },
                "s_a": {
                    "type": "number",
                    "exclusiveMinimum": 0.0,
                    "exclusiveMaximum": 0.5,
                    "default": 0.05,
                },
                "s_v": {
                    "type": "number",
                    "exclusiveMinimum": 0.0,
                    "exclusiveMaximum": 0.5,
                    "default": 0.10,
                },
                "bind_session_id": {"type": "boolean", "default": True},
                "channel_noise": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 0.5,
                    "default": 0.0,
                },
            },
        },
    )

    @property
    def info(self) -> ProtocolProfileInfo:
        """Return static metadata and parameter schema for ``wallden_p1_educational``."""
        return self._INFO

    def prepare_distribution(
        self,
        *,
        rng: np.random.Generator,
        session_id: str = "default-session",
        config: WalldenP1Config | Mapping[str, Any] | None = None,
    ) -> DistributionRecord:
        """Prepare BB84 sequences for ``m in {0, 1}``, measure, and symmetrize records."""
        if not isinstance(rng, np.random.Generator):
            raise ValidationError("rng must be a numpy.random.Generator instance.")
        resolved_session = _validate_session_id(session_id)
        cfg = _resolve_config(config)
        length = cfg.sequence_length

        alice_secrets: dict[int, tuple[BB84Symbol, ...]] = {}
        bob_records: dict[int, tuple[BB84Symbol, ...]] = {}
        charlie_records: dict[int, tuple[BB84Symbol, ...]] = {}
        events: list[ProtocolEvent] = []
        step = 1

        for msg in _CANDIDATE_MESSAGES:
            alice_seq: list[BB84Symbol] = []
            bob_raw: list[BB84Symbol] = []
            charlie_raw: list[BB84Symbol] = []

            for _ in range(length):
                a_basis: BB84Basis = "Z" if int(rng.integers(0, 2)) == 0 else "X"
                a_bit = int(rng.integers(0, 2))
                alice_seq.append((a_basis, a_bit))

                prepared_state = _BB84_STATES[(a_basis, a_bit)]

                bob_input = _apply_symmetric_channel_noise(prepared_state, cfg.channel_noise)
                b_basis: BB84Basis = "Z" if int(rng.integers(0, 2)) == 0 else "X"
                b_outcome = measure(_BB84_MEASUREMENTS[b_basis], bob_input, rng=rng)
                bob_raw.append((b_basis, b_outcome.outcome_index))

                charlie_input = _apply_symmetric_channel_noise(prepared_state, cfg.channel_noise)
                c_basis: BB84Basis = "Z" if int(rng.integers(0, 2)) == 0 else "X"
                c_outcome = measure(_BB84_MEASUREMENTS[c_basis], charlie_input, rng=rng)
                charlie_raw.append((c_basis, c_outcome.outcome_index))

            events.append(
                ProtocolEvent(
                    step=step,
                    actor="alice",
                    action="state_prepared",
                    detail={"message": msg, "sequence_length": length},
                )
            )
            step += 1

            events.append(
                ProtocolEvent(
                    step=step,
                    actor="channel",
                    action="state_transmitted",
                    detail={
                        "message": msg,
                        "recipients": ["bob", "charlie"],
                        "channel_noise": cfg.channel_noise,
                    },
                )
            )
            step += 1

            events.append(
                ProtocolEvent(
                    step=step,
                    actor="bob_and_charlie",
                    action="measurement_performed",
                    detail={"message": msg, "positions_measured": length},
                )
            )
            step += 1

            # Recipient symmetrization: swap half of Bob's and Charlie's records at random.
            perm = rng.permutation(length)
            swap_indices = {int(idx) for idx in perm[: length // 2]}
            bob_sym: list[BB84Symbol] = []
            charlie_sym: list[BB84Symbol] = []
            for idx in range(length):
                if idx in swap_indices:
                    bob_sym.append(charlie_raw[idx])
                    charlie_sym.append(bob_raw[idx])
                else:
                    bob_sym.append(bob_raw[idx])
                    charlie_sym.append(charlie_raw[idx])

            alice_secrets[msg] = tuple(alice_seq)
            bob_records[msg] = tuple(bob_sym)
            charlie_records[msg] = tuple(charlie_sym)

            events.append(
                ProtocolEvent(
                    step=step,
                    actor="bob_and_charlie",
                    action="symmetrization_swapped",
                    detail={"message": msg, "swapped_count": length // 2},
                )
            )
            step += 1

        return DistributionRecord(
            profile_id=PROFILE_ID,
            session_id=resolved_session,
            sequence_length=length,
            config=cfg,
            alice_secrets=alice_secrets,
            bob_records=bob_records,
            charlie_records=charlie_records,
            events=tuple(events),
            metadata={"candidate_messages": _CANDIDATE_MESSAGES},
        )

    def create_signature(
        self,
        distribution: DistributionRecord,
        message: int,
        *,
        session_id: str,
    ) -> SignatureArtifact:
        """Release Alice's classical ``(basis, bit)`` sequence for ``message``."""
        if distribution.profile_id != PROFILE_ID:
            raise ValidationError(
                f"Expected distribution for profile {PROFILE_ID!r}; "
                f"got {distribution.profile_id!r}."
            )
        msg = _validate_message(message)
        resolved_session = _validate_session_id(session_id)
        if msg not in distribution.alice_secrets:
            raise ValidationError(f"Distribution record does not contain candidate message {msg}.")

        seq = distribution.alice_secrets[msg]
        event = ProtocolEvent(
            step=1,
            actor="alice",
            action="signature_created",
            detail={
                "message": msg,
                "session_id": resolved_session,
                "sequence_length": len(seq),
            },
        )
        return SignatureArtifact(
            profile_id=PROFILE_ID,
            message=msg,
            session_id=resolved_session,
            sequence=seq,
            events=(event,),
        )

    def verify_signature(
        self,
        distribution: DistributionRecord,
        signature: SignatureArtifact,
        *,
        role: Role,
        expected_session_id: str | None = None,
    ) -> VerificationResult:
        """Verify ``signature`` for ``direct_bob`` (< s_a) or ``forwarded_charlie`` (< s_v)."""
        if distribution.profile_id != PROFILE_ID:
            raise ValidationError(
                f"Expected distribution for profile {PROFILE_ID!r}; "
                f"got {distribution.profile_id!r}."
            )
        if signature.profile_id != PROFILE_ID:
            raise ValidationError(
                f"Expected signature for profile {PROFILE_ID!r}; got {signature.profile_id!r}."
            )
        if role not in ("direct_bob", "forwarded_charlie"):
            raise ValidationError(
                f"role must be 'direct_bob' or 'forwarded_charlie'; got {role!r}."
            )
        if not isinstance(distribution.config, WalldenP1Config):
            raise ValidationError("distribution.config must be a WalldenP1Config instance.")

        cfg = distribution.config
        msg = _validate_message(signature.message)
        if len(signature.sequence) != distribution.sequence_length:
            raise ValidationError(
                f"Signature length {len(signature.sequence)} does not match distribution "
                f"sequence_length {distribution.sequence_length}."
            )

        threshold = float(cfg.s_a if role == "direct_bob" else cfg.s_v)

        if (
            cfg.bind_session_id
            and expected_session_id is not None
            and signature.session_id != expected_session_id
        ):
            reason = (
                f"Session ID mismatch: expected {expected_session_id!r}, "
                f"got {signature.session_id!r}."
            )
            reject_event = ProtocolEvent(
                step=1,
                actor=role,
                action="signature_rejected",
                detail={
                    "reason": "session_id_mismatch",
                    "expected_session_id": expected_session_id,
                    "actual_session_id": signature.session_id,
                },
            )
            return VerificationResult(
                accepted=False,
                mismatch_count=0,
                checked_positions=distribution.sequence_length,
                mismatch_rate=0.0,
                threshold_used=threshold,
                role=role,
                events=(reject_event,),
                reason=reason,
                session_id=signature.session_id,
                message=msg,
            )

        recipient_records = (
            distribution.bob_records[msg]
            if role == "direct_bob"
            else distribution.charlie_records[msg]
        )

        mismatch_count = 0
        for sig_item, rec_item in zip(signature.sequence, recipient_records, strict=True):
            sig_basis, sig_bit = sig_item
            rec_basis, rec_bit = rec_item
            if sig_basis == rec_basis and sig_bit != rec_bit:
                mismatch_count += 1

        checked_positions = len(signature.sequence)
        mismatch_rate = mismatch_count / checked_positions
        accepted = mismatch_rate < threshold

        mismatch_event = ProtocolEvent(
            step=1,
            actor=role,
            action="mismatch_counted",
            detail={
                "message": msg,
                "mismatch_count": mismatch_count,
                "checked_positions": checked_positions,
                "mismatch_rate": mismatch_rate,
                "threshold_used": threshold,
            },
        )
        decision_action = "signature_accepted" if accepted else "signature_rejected"
        reason = (
            f"Accepted: mismatch_rate={mismatch_rate:.6f} < threshold={threshold:.6f}."
            if accepted
            else f"Rejected: mismatch_rate={mismatch_rate:.6f} >= threshold={threshold:.6f}."
        )
        decision_event = ProtocolEvent(
            step=2,
            actor=role,
            action=decision_action,
            detail={
                "message": msg,
                "accepted": accepted,
                "mismatch_rate": mismatch_rate,
                "threshold_used": threshold,
                "reason": reason,
            },
        )

        return VerificationResult(
            accepted=accepted,
            mismatch_count=mismatch_count,
            checked_positions=checked_positions,
            mismatch_rate=mismatch_rate,
            threshold_used=threshold,
            role=role,
            events=(mismatch_event, decision_event),
            reason=reason,
            session_id=signature.session_id,
            message=msg,
        )

    def describe_security_model(self) -> SecurityModelDescription:
        """Return explicit assumptions, excluded physical effects, and non-proof statement."""
        return SecurityModelDescription(
            profile_id=PROFILE_ID,
            assumptions=self._INFO.assumptions,
            excluded_effects=(
                "Optical channel loss, detector dark counts, and multi-photon pulses.",
                "Cryptographic implementation of classical message authentication.",
                "Composable finite-key security bounds (epsilon parameters).",
            ),
            security_statement=(
                "Educational simulation of Wallden et al. (2015) Protocol P1 in a small-L "
                "single-qubit regime. Empirical simulation outcomes illustrate protocol "
                "mechanics and do NOT constitute a formal security proof or production QDS."
            ),
        )
