"""Threat models and attack strategy simulations for Quantum Signature Lab."""

from __future__ import annotations

from qslab.attacks.base import (
    AttackerCapabilities,
    AttackOutcome,
    AttackScenario,
    AttackStrategy,
)
from qslab.attacks.forgery import ForgeryAttack, ForgeryMode
from qslab.attacks.impersonation import ClaimedIdentity, ImpersonationAttack
from qslab.attacks.replay import ReplayAttack

__all__ = [
    "AttackOutcome",
    "AttackScenario",
    "AttackStrategy",
    "AttackerCapabilities",
    "ClaimedIdentity",
    "ForgeryAttack",
    "ForgeryMode",
    "ImpersonationAttack",
    "ReplayAttack",
]
