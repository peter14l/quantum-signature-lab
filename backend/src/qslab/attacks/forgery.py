"""Forgery attack strategies (external guessing and malicious Bob) for QDS."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

from qslab.attacks.base import AttackerCapabilities, AttackOutcome, AttackScenario
from qslab.protocols import (
    ProtocolEvent,
    ProtocolProfile,
    SignatureArtifact,
    get_protocol_profile,
)
from qslab.quantum import ValidationError

ForgeryMode = Literal["external_guess", "malicious_bob"]
BB84Symbol = tuple[Literal["Z", "X"], int]


def _validate_mode(mode: str) -> ForgeryMode:
    if mode not in ("external_guess", "malicious_bob"):
        raise ValidationError(
            f"attacker_mode must be 'external_guess' or 'malicious_bob'; got {mode!r}."
        )
    return mode  # type: ignore[return-value]


def _validate_message(message: int) -> Literal[0, 1]:
    if isinstance(message, bool) or not isinstance(message, int) or message not in (0, 1):
        raise ValidationError(f"target_message must be 0 or 1; got {message!r}.")
    return message  # type: ignore[return-value]


def _validate_session_id(session_id: str) -> str:
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValidationError("session_id must be a non-empty string.")
    return session_id


def _random_bb84_symbol(rng: np.random.Generator) -> BB84Symbol:
    basis: Literal["Z", "X"] = "Z" if int(rng.integers(0, 2)) == 0 else "X"
    bit = int(rng.integers(0, 2))
    return (basis, bit)


def _validate_known_fraction(known_fraction: float) -> float:
    if (
        isinstance(known_fraction, bool)
        or not isinstance(known_fraction, (int, float))
        or not math.isfinite(known_fraction)
        or not (0.0 <= float(known_fraction) <= 1.0)
    ):
        raise ValidationError(
            f"known_fraction must be a finite float in [0.0, 1.0]; got {known_fraction!r}."
        )
    return float(known_fraction)


@dataclass(frozen=True, slots=True)
class ForgeryAttack:
    """Attempt to forge a signature for ``target_message`` without Alice's secret."""

    attacker_mode: ForgeryMode = "malicious_bob"
    target_message: Literal[0, 1] = 1
    session_id: str = "session-1"
    known_fraction: float = 1.0

    def __post_init__(self) -> None:
        _validate_mode(self.attacker_mode)
        _validate_message(self.target_message)
        _validate_session_id(self.session_id)
        _validate_known_fraction(self.known_fraction)

    @property
    def scenario(self) -> AttackScenario:
        """Return ``'forgery'``."""
        return "forgery"

    def run(
        self,
        profile: ProtocolProfile | None = None,
        *,
        rng: np.random.Generator,
        config: Any | None = None,
    ) -> AttackOutcome:
        """Construct a forged ``SignatureArtifact`` and submit it to ``forwarded_charlie``."""
        if not isinstance(rng, np.random.Generator):
            raise ValidationError("rng must be a numpy.random.Generator instance.")

        active_profile = (
            get_protocol_profile("wallden_p1_educational") if profile is None else profile
        )

        dist = active_profile.prepare_distribution(
            rng=rng,
            session_id=self.session_id,
            config=config,
        )

        forged_seq: list[BB84Symbol] = []
        known_positions = 0

        if self.attacker_mode == "external_guess":
            for _ in range(dist.sequence_length):
                forged_seq.append(_random_bb84_symbol(rng))
        else:
            bob_record = dist.bob_records.get(self.target_message, ())
            max_known = round(self.known_fraction * dist.sequence_length)
            for idx in range(dist.sequence_length):
                if idx < max_known and idx < len(bob_record) and bob_record[idx] is not None:
                    basis, outcome = bob_record[idx]
                    # Having observed |basis, outcome>, Bob knows |basis, 1 - outcome> is
                    # eliminated in the noiseless regime, so guessing (basis, outcome) minimizes
                    # expected mismatches with Charlie's record.
                    forged_seq.append((basis, outcome))
                    known_positions += 1
                else:
                    forged_seq.append(_random_bb84_symbol(rng))

        forged_artifact = SignatureArtifact(
            profile_id=dist.profile_id,
            message=self.target_message,
            session_id=dist.session_id,
            sequence=tuple(forged_seq),
            events=(),
        )

        construct_event = ProtocolEvent(
            step=1,
            actor=self.attacker_mode,
            action="forged_signature_constructed",
            detail={
                "attacker_mode": self.attacker_mode,
                "target_message": self.target_message,
                "sequence_length": dist.sequence_length,
                "known_positions": known_positions,
            },
        )

        verification = active_profile.verify_signature(
            dist,
            forged_artifact,
            role="forwarded_charlie",
            expected_session_id=dist.session_id,
        )

        combined_events: list[ProtocolEvent] = [construct_event]
        for idx, ev in enumerate(verification.events, start=2):
            combined_events.append(
                ProtocolEvent(
                    step=idx,
                    actor=ev.actor,
                    action=ev.action,
                    detail=dict(ev.detail),
                )
            )

        if self.attacker_mode == "external_guess":
            capabilities = AttackerCapabilities(
                attacker_role="external_attacker_without_quantum_record",
                capabilities=(
                    "Submits an arbitrary classical (basis, bit) sequence to forwarded_charlie.",
                ),
                known_information=(
                    f"Target message={self.target_message}, session_id={dist.session_id!r}, "
                    f"sequence_length={dist.sequence_length}.",
                    "No access to Alice's secrets or either recipient's measurement records.",
                ),
                assumptions=(
                    "Attacker can deliver a forged signature to Charlie in the target session.",
                ),
                limitations=(
                    "Guesses uniformly at random per position; expected mismatch rate ~0.25.",
                    "Empirical simulation outcome is NOT a formal proof of unforgeability.",
                ),
            )
        else:
            capabilities = AttackerCapabilities(
                attacker_role="malicious_bob_using_symmetrized_record",
                capabilities=(
                    "Uses Bob's own symmetrized measurement record (basis, outcome) to eliminate "
                    "the orthogonal state in the measured basis.",
                    "Forwards the forged signature to Charlie for forwarded verification.",
                ),
                known_information=(
                    f"Bob's symmetrized measurement record for message={self.target_message} "
                    f"({known_positions}/{dist.sequence_length} positions).",
                    "Does NOT know Alice's private preparation sequence or which positions were "
                    "swapped during recipient symmetrization.",
                ),
                assumptions=(
                    "Bob follows honest quantum measurement and symmetrization before attempting "
                    "to forge a forwarded signature.",
                ),
                limitations=(
                    "Cannot distinguish his own pre-swap outcomes from Charlie's swapped outcomes.",
                    "Empirical simulation outcome is NOT a formal proof of unforgeability.",
                ),
            )

        notes = (
            f"Forgery ({self.attacker_mode}) for message={self.target_message}: "
            f"accepted={verification.accepted}, mismatch_rate={verification.mismatch_rate:.6f} "
            f"(threshold s_v={verification.threshold_used:.6f}). "
            "Empirical trial result is illustrative and not a formal security proof."
        )

        return AttackOutcome(
            scenario=self.scenario,
            accepted=verification.accepted,
            mismatch_count=verification.mismatch_count,
            checked_positions=verification.checked_positions,
            mismatch_rate=verification.mismatch_rate,
            threshold_used=verification.threshold_used,
            capabilities=capabilities,
            events=tuple(combined_events),
            notes=notes,
        )
