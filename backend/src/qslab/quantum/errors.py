"""Domain-specific exceptions for quantum state, operator, and measurement validation."""

from __future__ import annotations


class QuantumError(ValueError):
    """Base error for invalid quantum inputs or violated mathematical invariants."""


class DimensionLimitError(QuantumError):
    """Raised when a requested system exceeds configured qubit or dimension limits."""


class ValidationError(QuantumError):
    """Raised when a state, operator, or measurement fails mathematical validation."""
