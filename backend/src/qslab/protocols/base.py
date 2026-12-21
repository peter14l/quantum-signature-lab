"""Typed protocol interfaces, event models, and result records for QDS profiles."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, runtime_checkable

import numpy as np

Role = Literal["direct_bob", "forwarded_charlie"]


@dataclass(frozen=True, slots=True)
class ProtocolEvent:
    """Structured simulation event emitted during distribution, signing, or verification."""

    step: int
    actor: str
    action: str
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ProtocolProfileInfo:
    """Public metadata, assumptions, limitations, and parameter schema for a QDS profile."""

    profile_id: str
    name: str
    citation: str
    status: str
    assumptions: tuple[str, ...]
    limitations: tuple[str, ...]
    parameter_schema: dict[str, Any]


@dataclass(frozen=True, slots=True)
class SecurityModelDescription:
    """Explicit security model, assumptions, and excluded physical effects for a profile."""

    profile_id: str
    assumptions: tuple[str, ...]
    excluded_effects: tuple[str, ...]
    security_statement: str


@dataclass(frozen=True, slots=True)
class DistributionRecord:
    """State produced by the quantum distribution and recipient-symmetrization phase.

    Note: ``alice_secrets`` holds simulator-only private state descriptions and must not
    be exposed in public verification responses.
    """

    profile_id: str
    session_id: str
    sequence_length: int
    config: Any
    alice_secrets: dict[int, tuple[Any, ...]]
    bob_records: dict[int, tuple[Any, ...]]
    charlie_records: dict[int, tuple[Any, ...]]
    events: tuple[ProtocolEvent, ...]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class SignatureArtifact:
    """Classical signature payload released by Alice for a specific candidate message."""

    profile_id: str
    message: int
    session_id: str
    sequence: tuple[Any, ...]
    events: tuple[ProtocolEvent, ...]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class VerificationResult:
    """Outcome of direct or forwarded signature verification by a recipient."""

    accepted: bool
    mismatch_count: int
    checked_positions: int
    mismatch_rate: float
    threshold_used: float
    role: Role
    events: tuple[ProtocolEvent, ...]
    reason: str = ""
    session_id: str = ""
    message: int = 0


@runtime_checkable
class ProtocolProfile(Protocol):
    """Typed interface implemented by every QDS protocol profile."""

    @property
    def info(self) -> ProtocolProfileInfo:
        """Return static metadata and parameter schema for this profile."""
        ...

    def prepare_distribution(
        self,
        *,
        rng: np.random.Generator,
        session_id: str = "default-session",
        config: Any | None = None,
    ) -> DistributionRecord:
        """Run state preparation, quantum transmission, measurement, and symmetrization."""
        ...

    def create_signature(
        self,
        distribution: DistributionRecord,
        message: int,
        *,
        session_id: str,
    ) -> SignatureArtifact:
        """Construct the classical signature artifact for ``message``."""
        ...

    def verify_signature(
        self,
        distribution: DistributionRecord,
        signature: SignatureArtifact,
        *,
        role: Role,
        expected_session_id: str | None = None,
    ) -> VerificationResult:
        """Verify ``signature`` against the recipient's symmetrized measurement record."""
        ...

    def describe_security_model(self) -> SecurityModelDescription:
        """Return explicit assumptions, excluded effects, and non-proof disclaimer."""
        ...
