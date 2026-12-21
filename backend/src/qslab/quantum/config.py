"""Central numerical conventions and dimension limits for quantum simulation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

DEFAULT_TOLERANCE: float = 1e-10
COMPLEX_DTYPE = np.dtype(np.complex128)

# Conservative defaults to prevent accidental exponential memory allocation.
DEFAULT_MAX_STATEVECTOR_QUBITS: int = 12  # 2^12 = 4096 amplitudes (~64 KiB)
DEFAULT_MAX_DENSITY_MATRIX_QUBITS: int = 6  # 4^6 = 4096 entries (~64 KiB)


@dataclass(frozen=True, slots=True)
class SimulationLimits:
    """Explicit numerical tolerances and qubit-count bounds for the simulator.

    Attributes:
        max_statevector_qubits: Maximum allowed qubits for pure state vectors (O(2^n) memory).
        max_density_matrix_qubits: Maximum allowed qubits for density matrices (O(4^n) memory).
        tolerance: Absolute numerical tolerance for normalization, Hermiticity, trace,
            unitarity, and positivity checks.
    """

    max_statevector_qubits: int = DEFAULT_MAX_STATEVECTOR_QUBITS
    max_density_matrix_qubits: int = DEFAULT_MAX_DENSITY_MATRIX_QUBITS
    tolerance: float = DEFAULT_TOLERANCE

    def __post_init__(self) -> None:
        if self.max_statevector_qubits < 1:
            raise ValueError("max_statevector_qubits must be at least 1.")
        if self.max_density_matrix_qubits < 1:
            raise ValueError("max_density_matrix_qubits must be at least 1.")
        if self.max_density_matrix_qubits > self.max_statevector_qubits:
            raise ValueError("max_density_matrix_qubits cannot exceed max_statevector_qubits.")
        if not np.isfinite(self.tolerance) or self.tolerance <= 0.0:
            raise ValueError("tolerance must be a finite positive float.")


DEFAULT_LIMITS = SimulationLimits()


def estimate_statevector_bytes(num_qubits: int) -> int:
    """Estimate memory in bytes for a complex128 state vector of ``num_qubits``."""
    if num_qubits < 1:
        raise ValueError("num_qubits must be at least 1.")
    return (1 << num_qubits) * COMPLEX_DTYPE.itemsize


def estimate_density_matrix_bytes(num_qubits: int) -> int:
    """Estimate memory in bytes for a complex128 density matrix of ``num_qubits``."""
    if num_qubits < 1:
        raise ValueError("num_qubits must be at least 1.")
    dim = 1 << num_qubits
    return dim * dim * COMPLEX_DTYPE.itemsize
