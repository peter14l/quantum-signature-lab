"""Impersonation attack modeling classical identity authentication separately from QDS."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

from qslab.attacks.base import AttackerCapabilities, AttackOutcome, AttackScenario
from qslab.protocols import (
    ProtocolEvent,
    ProtocolProfile,
    Role,
    SignatureArtifact,
    get_protocol_profile,
)
from qslab.quantum import ValidationError

ClaimedIdentity = Literal["alice", "bob"]
BB84Symbol = tuple[Literal["Z", "X"], int]


def _validate_identity(identity: str) -> ClaimedIdentity:
    if identity not in ("alice", "bob"):
        raise ValidationError(f"claimed_identity must be 'alice' or 'bob'; got {identity!r}.")
    return identity  # type: ignore[return-value]


def _validate_bool(value: Any, field_name: str) -> bool:
    if not isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a bool; got {type(value).__name__}.")
    return value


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


@dataclass(frozen=True, slots=True)
class ImpersonationAttack:
    """Impersonate ``claimed_identity`` with explicit classical authentication gate."""

    claimed_identity: ClaimedIdentity = "alice"
    has_classical_auth: bool = False
    knows_signing_record: bool = False
    target_message: Literal[0, 1] = 1
    session_id: str = "session-1"

    def __post_init__(self) -> None:
        _validate_identity(self.claimed_identity)
        _validate_bool(self.has_classical_auth, "has_classical_auth")
        _validate_bool(self.knows_signing_record, "knows_signing_record")
        _validate_message(self.target_message)
        _validate_session_id(self.session_id)

    @property
    def scenario(self) -> AttackScenario:
        """Return ``'impersonation'``."""
        return "impersonation"

    def run(
        self,
        profile: ProtocolProfile | None = None,
        *,
        rng: np.random.Generator,
        config: Any | None = None,
    ) -> AttackOutcome:
        """Evaluate classical identity gate first, then quantum-state verification if passed."""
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

        target_role: Role = (
            "direct_bob" if self.claimed_identity == "alice" else "forwarded_charlie"
        )
        threshold = float(dist.config.s_a if target_role == "direct_bob" else dist.config.s_v)

        known_info: list[str] = [
            f"Claimed identity={self.claimed_identity!r} targeting role={target_role!r}.",
            f"has_classical_auth={self.has_classical_auth}.",
        ]
        if self.knows_signing_record:
            known_info.append("Possesses Alice's classical signing record for target_message.")
        else:
            known_info.append("Does NOT possess Alice's signing record; must guess randomly.")

        capabilities = AttackerCapabilities(
            attacker_role=f"impersonator_claiming_{self.claimed_identity}",
            capabilities=(
                "Attempts to send a signature while claiming a legitimate participant identity.",
                (
                    "Bypasses or holds valid classical authentication credentials."
                    if self.has_classical_auth
                    else "Lacks valid classical authentication credentials."
                ),
            ),
            known_information=tuple(known_info),
            assumptions=(
                "Classical channel authentication is modeled as an explicit pre-verification gate.",
                "Quantum-state verification alone does not authenticate network identity.",
            ),
            limitations=(
                "Classical authentication cryptography is abstracted as a boolean flag.",
                "Empirical simulation outcome is NOT a formal security proof.",
            ),
        )

        if not self.has_classical_auth:
            auth_fail_event = ProtocolEvent(
                step=1,
                actor="classical_auth_gate",
                action="identity_authentication_failed",
                detail={
                    "claimed_identity": self.claimed_identity,
                    "target_role": target_role,
                    "has_classical_auth": False,
                    "reason": "Rejected at classical identity gate prior to quantum verification.",
                },
            )
            notes = (
                f"Impersonation of {self.claimed_identity!r} rejected at the classical identity "
                f"authentication gate before quantum verification (has_classical_auth=False)."
            )
            return AttackOutcome(
                scenario=self.scenario,
                accepted=False,
                mismatch_count=0,
                checked_positions=0,
                mismatch_rate=0.0,
                threshold_used=threshold,
                capabilities=capabilities,
                events=(auth_fail_event,),
                notes=notes,
            )

        auth_pass_event = ProtocolEvent(
            step=1,
            actor="classical_auth_gate",
            action="identity_authentication_passed",
            detail={
                "claimed_identity": self.claimed_identity,
                "target_role": target_role,
                "has_classical_auth": True,
                "knows_signing_record": self.knows_signing_record,
            },
        )

        if self.knows_signing_record:
            sig = active_profile.create_signature(
                dist,
                self.target_message,
                session_id=dist.session_id,
            )
        else:
            forged_seq = tuple(_random_bb84_symbol(rng) for _ in range(dist.sequence_length))
            sig = SignatureArtifact(
                profile_id=dist.profile_id,
                message=self.target_message,
                session_id=dist.session_id,
                sequence=forged_seq,
                events=(),
            )

        verification = active_profile.verify_signature(
            dist,
            sig,
            role=target_role,
            expected_session_id=dist.session_id,
        )

        combined_events: list[ProtocolEvent] = [auth_pass_event]
        for idx, ev in enumerate(verification.events, start=2):
            combined_events.append(
                ProtocolEvent(
                    step=idx,
                    actor=ev.actor,
                    action=ev.action,
                    detail=dict(ev.detail),
                )
            )

        record_source = (
            "real signing record" if self.knows_signing_record else "random forged record"
        )
        notes = (
            f"Impersonation of {self.claimed_identity!r} passed classical auth gate and proceeded "
            f"to quantum verification ({target_role}) using {record_source}: "
            f"accepted={verification.accepted}, mismatch_rate={verification.mismatch_rate:.6f}."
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
