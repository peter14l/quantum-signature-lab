"""Replay attack strategy against QDS session-binding configurations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

from qslab.attacks.base import AttackerCapabilities, AttackOutcome, AttackScenario
from qslab.protocols import (
    ProtocolEvent,
    ProtocolProfile,
    Role,
    get_protocol_profile,
)
from qslab.quantum import ValidationError


def _validate_role(role: str) -> Role:
    if role not in ("direct_bob", "forwarded_charlie"):
        raise ValidationError(f"role must be 'direct_bob' or 'forwarded_charlie'; got {role!r}.")
    return role  # type: ignore[return-value]


def _validate_message(message: int) -> Literal[0, 1]:
    if isinstance(message, bool) or not isinstance(message, int) or message not in (0, 1):
        raise ValidationError(f"message must be 0 or 1; got {message!r}.")
    return message  # type: ignore[return-value]


def _validate_session_id(session_id: str, field_name: str) -> str:
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValidationError(f"{field_name} must be a non-empty string.")
    return session_id


@dataclass(frozen=True, slots=True)
class ReplayAttack:
    """Replay a previously valid ``SignatureArtifact`` from one session into another."""

    role: Role = "direct_bob"
    message: Literal[0, 1] = 1
    original_session_id: str = "session-1"
    target_session_id: str = "session-2"

    def __post_init__(self) -> None:
        _validate_role(self.role)
        _validate_message(self.message)
        _validate_session_id(self.original_session_id, "original_session_id")
        _validate_session_id(self.target_session_id, "target_session_id")

    @property
    def scenario(self) -> AttackScenario:
        """Return ``'replay'``."""
        return "replay"

    def run(
        self,
        profile: ProtocolProfile | None = None,
        *,
        rng: np.random.Generator,
        config: Any | None = None,
    ) -> AttackOutcome:
        """Run honest distribution/signing in ``original_session_id`` and replay in target."""
        if not isinstance(rng, np.random.Generator):
            raise ValidationError("rng must be a numpy.random.Generator instance.")

        active_profile = (
            get_protocol_profile("wallden_p1_educational") if profile is None else profile
        )

        dist = active_profile.prepare_distribution(
            rng=rng,
            session_id=self.original_session_id,
            config=config,
        )
        original_sig = active_profile.create_signature(
            dist,
            self.message,
            session_id=self.original_session_id,
        )

        replay_event = ProtocolEvent(
            step=1,
            actor="replay_attacker",
            action="signature_replayed",
            detail={
                "original_session_id": self.original_session_id,
                "target_session_id": self.target_session_id,
                "target_role": self.role,
                "message": self.message,
            },
        )

        verification = active_profile.verify_signature(
            dist,
            original_sig,
            role=self.role,
            expected_session_id=self.target_session_id,
        )

        combined_events: list[ProtocolEvent] = [replay_event]
        for idx, ev in enumerate(verification.events, start=2):
            combined_events.append(
                ProtocolEvent(
                    step=idx,
                    actor=ev.actor,
                    action=ev.action,
                    detail=dict(ev.detail),
                )
            )

        bind_session_id = bool(getattr(dist.config, "bind_session_id", True))
        capabilities = AttackerCapabilities(
            attacker_role="eavesdropper_replaying_classical_signature",
            capabilities=(
                "Intercepts a previously valid SignatureArtifact from an earlier session.",
                "Resubmits the exact classical (basis, bit) sequence to a target role.",
            ),
            known_information=(
                f"Full SignatureArtifact for message={self.message} from "
                f"original_session_id={self.original_session_id!r}.",
                f"Target verification role={self.role!r} and "
                f"target_session_id={self.target_session_id!r}.",
            ),
            assumptions=(
                f"Protocol config bind_session_id={bind_session_id}.",
                "Verification evaluates the replayed artifact against the stored distribution "
                "record without independent quantum-state regeneration.",
            ),
            limitations=(
                "Attacker cannot alter quantum measurement records held by recipients.",
                "Empirical simulation outcome illustrates session-binding mechanics only and "
                "is not a formal security proof.",
            ),
        )

        if bind_session_id and self.original_session_id != self.target_session_id:
            notes = (
                f"Replay rejected: bind_session_id=True enforced session binding "
                f"(expected {self.target_session_id!r}, got {self.original_session_id!r})."
            )
        elif not bind_session_id:
            notes = (
                f"Replay accepted={verification.accepted}: bind_session_id=False disables "
                f"session_id binding, so the valid artifact from {self.original_session_id!r} "
                f"is accepted in {self.target_session_id!r} with mismatch_rate="
                f"{verification.mismatch_rate:.6f}."
            )
        else:
            notes = (
                f"Replay executed with same original and target session_id="
                f"{self.original_session_id!r}; accepted={verification.accepted}."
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
