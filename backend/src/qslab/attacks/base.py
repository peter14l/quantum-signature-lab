"""Shared domain models and strategy protocol for QDS threat and attack simulations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Protocol, runtime_checkable

import numpy as np

from qslab.protocols import ProtocolEvent, ProtocolProfile

AttackScenario = Literal["replay", "forgery", "impersonation"]


@dataclass(frozen=True, slots=True)
class AttackerCapabilities:
    """Explicit disclosure of attacker role, capabilities, knowledge, and model limits."""

    attacker_role: str
    capabilities: tuple[str, ...]
    known_information: tuple[str, ...]
    assumptions: tuple[str, ...]
    limitations: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class AttackOutcome:
    """Structured result of running a single QDS attack strategy simulation."""

    scenario: AttackScenario
    accepted: bool
    mismatch_count: int
    checked_positions: int
    mismatch_rate: float
    threshold_used: float
    capabilities: AttackerCapabilities
    events: tuple[ProtocolEvent, ...]
    notes: str


@runtime_checkable
class AttackStrategy(Protocol):
    """Typed strategy interface implemented by all QDS attack models."""

    @property
    def scenario(self) -> AttackScenario:
        """Return the canonical attack scenario identifier."""
        ...

    def run(
        self,
        profile: ProtocolProfile | None = None,
        *,
        rng: np.random.Generator,
        config: Any | None = None,
    ) -> AttackOutcome:
        """Execute the attack simulation against ``profile`` using explicit ``rng``."""
        ...
