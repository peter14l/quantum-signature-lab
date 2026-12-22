"""Pure state-vector and mixed density-matrix representations and validation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from qslab.quantum.config import COMPLEX_DTYPE, DEFAULT_LIMITS, SimulationLimits
from qslab.quantum.errors import DimensionLimitError, ValidationError

ComplexArray = NDArray[np.complex128]


def _is_power_of_two(value: int) -> bool:
    return value >= 2 and (value & (value - 1)) == 0


def _num_qubits_from_dim(dim: int, max_qubits: int, kind: str) -> int:
    if not _is_power_of_two(dim):
        raise ValidationError(f"{kind} dimension must be a power of 2 (>= 2); got {dim}.")
    num_qubits = dim.bit_length() - 1
    if num_qubits > max_qubits:
        raise DimensionLimitError(
            f"{kind} requires {num_qubits} qubits, exceeding configured limit of {max_qubits}."
        )
    return num_qubits


def _check_finite(array: ComplexArray, label: str) -> None:
    if not np.all(np.isfinite(array)):
        raise ValidationError(f"{label} contains non-finite (NaN or Inf) entries.")


@dataclass(frozen=True, slots=True)
class StateVector:
    """Normalized pure quantum state ``|psi>`` of dimension ``2^n``.

    Amplitudes are stored internally as a read-only 1D ``complex128`` array of shape
    ``(2^n,)``. Both 1D ``(2^n,)`` and column-vector ``(2^n, 1)`` inputs are accepted.
    Invalid or unnormalized inputs are rejected rather than silently renormalized.
    """

    amplitudes: ComplexArray
    num_qubits: int
    tolerance: float

    def __init__(
        self,
        amplitudes: ArrayLike,
        *,
        limits: SimulationLimits = DEFAULT_LIMITS,
    ) -> None:
        arr = np.asarray(amplitudes, dtype=COMPLEX_DTYPE)
        if arr.ndim == 2 and arr.shape[1] == 1:
            arr = arr.reshape(-1)
        elif arr.ndim != 1:
            raise ValidationError(
                f"StateVector must be 1D (2^n,) or column vector (2^n, 1); got shape {arr.shape}."
            )

        num_qubits = _num_qubits_from_dim(
            arr.shape[0], limits.max_statevector_qubits, "StateVector"
        )
        _check_finite(arr, "StateVector")

        norm = float(np.linalg.norm(arr))
        if abs(norm - 1.0) > limits.tolerance:
            raise ValidationError(
                f"StateVector is not normalized: ||psi||_2 = {norm:.12g} "
                f"(tolerance {limits.tolerance:.1e})."
            )

        frozen = arr.copy()
        frozen.setflags(write=False)
        object.__setattr__(self, "amplitudes", frozen)
        object.__setattr__(self, "num_qubits", num_qubits)
        object.__setattr__(self, "tolerance", limits.tolerance)

    @property
    def dim(self) -> int:
        """Hilbert-space dimension ``2^n``."""
        return 1 << self.num_qubits

    @property
    def column_vector(self) -> ComplexArray:
        """Return a read-only ``(2^n, 1)`` column-vector view of the state."""
        view = self.amplitudes.reshape(self.dim, 1)
        view.setflags(write=False)
        return view

    def to_density_matrix(self, *, limits: SimulationLimits = DEFAULT_LIMITS) -> DensityMatrix:
        """Convert this pure state ``|psi>`` to density matrix ``|psi><psi|``."""
        return density_matrix_from_state_vector(self, limits=limits)


@dataclass(frozen=True, slots=True)
class DensityMatrix:
    """Valid quantum density matrix ``rho`` of shape ``(2^n, 2^n)``.

    Enforces square power-of-2 dimension within ``limits.max_density_matrix_qubits``,
    Hermiticity, unit trace, and positive semidefiniteness within ``limits.tolerance``.
    """

    matrix: ComplexArray
    num_qubits: int
    tolerance: float

    def __init__(
        self,
        matrix: ArrayLike,
        *,
        limits: SimulationLimits = DEFAULT_LIMITS,
    ) -> None:
        arr = np.asarray(matrix, dtype=COMPLEX_DTYPE)
        if arr.ndim != 2 or arr.shape[0] != arr.shape[1]:
            raise ValidationError(
                f"DensityMatrix must be a square 2D array; got shape {arr.shape}."
            )

        num_qubits = _num_qubits_from_dim(
            arr.shape[0], limits.max_density_matrix_qubits, "DensityMatrix"
        )
        _check_finite(arr, "DensityMatrix")

        tol = limits.tolerance
        if not np.allclose(arr, arr.conj().T, atol=tol, rtol=0.0):
            max_err = float(np.max(np.abs(arr - arr.conj().T)))
            raise ValidationError(
                f"DensityMatrix is not Hermitian: max |rho - rho^dagger| = {max_err:.3e} "
                f"(tolerance {tol:.1e})."
            )

        trace = complex(np.trace(arr))
        if abs(trace - 1.0) > tol:
            raise ValidationError(
                f"DensityMatrix trace must be 1; got {trace!r} (tolerance {tol:.1e})."
            )

        hermitian_part = 0.5 * (arr + arr.conj().T)
        eigenvalues = np.linalg.eigvalsh(hermitian_part)
        min_eig = float(np.min(eigenvalues))
        if min_eig < -tol:
            raise ValidationError(
                f"DensityMatrix is not positive semidefinite: min eigenvalue = {min_eig:.3e} "
                f"(tolerance {tol:.1e})."
            )

        frozen = arr.copy()
        frozen.setflags(write=False)
        object.__setattr__(self, "matrix", frozen)
        object.__setattr__(self, "num_qubits", num_qubits)
        object.__setattr__(self, "tolerance", tol)

    @property
    def dim(self) -> int:
        """Hilbert-space dimension ``2^n``."""
        return 1 << self.num_qubits

    def purity(self) -> float:
        """Return ``Tr(rho^2)``, which lies in ``[1/dim, 1]`` for valid states."""
        value = complex(np.trace(self.matrix @ self.matrix))
        return float(np.real(value))


def normalize_state_vector(
    amplitudes: ArrayLike, *, limits: SimulationLimits = DEFAULT_LIMITS
) -> StateVector:
    """Explicitly normalize a non-zero amplitude vector into a validated ``StateVector``."""
    arr = np.asarray(amplitudes, dtype=COMPLEX_DTYPE)
    if arr.ndim == 2 and arr.shape[1] == 1:
        arr = arr.reshape(-1)
    elif arr.ndim != 1:
        raise ValidationError(
            f"StateVector must be 1D (2^n,) or column vector (2^n, 1); got shape {arr.shape}."
        )

    _num_qubits_from_dim(arr.shape[0], limits.max_statevector_qubits, "StateVector")
    _check_finite(arr, "StateVector")

    norm = float(np.linalg.norm(arr))
    if norm <= limits.tolerance:
        raise ValidationError(f"Cannot normalize zero or near-zero vector (||v||_2 = {norm:.3e}).")
    return StateVector(arr / norm, limits=limits)


def computational_basis_state(
    bitstring: str, *, limits: SimulationLimits = DEFAULT_LIMITS
) -> StateVector:
    """Construct computational basis state ``|bitstring>`` (e.g. ``'0'``, ``'01'``)."""
    if not bitstring or any(ch not in ("0", "1") for ch in bitstring):
        raise ValidationError(
            f"bitstring must be a non-empty string of '0' and '1'; got {bitstring!r}."
        )
    num_qubits = len(bitstring)
    if num_qubits > limits.max_statevector_qubits:
        raise DimensionLimitError(
            f"Basis state requires {num_qubits} qubits, exceeding limit of "
            f"{limits.max_statevector_qubits}."
        )
    index = int(bitstring, 2)
    vec = np.zeros(1 << num_qubits, dtype=COMPLEX_DTYPE)
    vec[index] = 1.0 + 0.0j
    return StateVector(vec, limits=limits)


def single_qubit_state(
    theta: float, phi: float, *, limits: SimulationLimits = DEFAULT_LIMITS
) -> StateVector:
    """Construct single-qubit pure state ``cos(theta/2)|0> + e^{i phi} sin(theta/2)|1>``."""
    if not (np.isfinite(theta) and np.isfinite(phi)):
        raise ValidationError("theta and phi must be finite real numbers.")
    alpha = np.cos(theta / 2.0)
    beta = np.exp(1j * phi) * np.sin(theta / 2.0)
    return StateVector(np.array([alpha, beta], dtype=COMPLEX_DTYPE), limits=limits)


def density_matrix_from_state_vector(
    state: StateVector, *, limits: SimulationLimits = DEFAULT_LIMITS
) -> DensityMatrix:
    """Construct ``|psi><psi|`` after checking the density-matrix qubit limit."""
    if state.num_qubits > limits.max_density_matrix_qubits:
        raise DimensionLimitError(
            f"DensityMatrix requires {state.num_qubits} qubits, exceeding configured limit of "
            f"{limits.max_density_matrix_qubits}."
        )
    outer = np.outer(state.amplitudes, state.amplitudes.conj())
    return DensityMatrix(outer, limits=limits)


def maximally_mixed_state(
    num_qubits: int, *, limits: SimulationLimits = DEFAULT_LIMITS
) -> DensityMatrix:
    """Construct the maximally mixed ``num_qubits`` state ``I / 2^n``."""
    if num_qubits < 1:
        raise ValidationError(f"num_qubits must be at least 1; got {num_qubits}.")
    if num_qubits > limits.max_density_matrix_qubits:
        raise DimensionLimitError(
            f"DensityMatrix requires {num_qubits} qubits, exceeding configured limit of "
            f"{limits.max_density_matrix_qubits}."
        )
    dim = 1 << num_qubits
    return DensityMatrix(np.eye(dim, dtype=COMPLEX_DTYPE) / dim, limits=limits)


def bell_state(
    label: str = "Phi+",
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> StateVector:
    """Construct one of the four maximally entangled 2-qubit Bell states.

    Supported labels: ``'Phi+'``, ``'Phi-'``, ``'Psi+'``, ``'Psi-'``.
    """
    inv_sqrt2 = 1.0 / np.sqrt(2.0)
    bell_vectors: dict[str, list[complex]] = {
        "Phi+": [inv_sqrt2, 0.0, 0.0, inv_sqrt2],
        "Phi-": [inv_sqrt2, 0.0, 0.0, -inv_sqrt2],
        "Psi+": [0.0, inv_sqrt2, inv_sqrt2, 0.0],
        "Psi-": [0.0, inv_sqrt2, -inv_sqrt2, 0.0],
    }
    if label not in bell_vectors:
        raise ValidationError(
            f"Unknown Bell state {label!r}; expected 'Phi+', 'Phi-', 'Psi+', or 'Psi-'."
        )
    return StateVector(np.array(bell_vectors[label], dtype=COMPLEX_DTYPE), limits=limits)


def ghz_state(
    num_qubits: int = 3,
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> StateVector:
    """Construct the ``num_qubits``-qubit GHZ state ``(|0...0> + |1...1>) / sqrt(2)``."""
    if isinstance(num_qubits, bool) or not isinstance(num_qubits, int) or num_qubits < 2:
        raise ValidationError(f"num_qubits must be an integer >= 2; got {num_qubits!r}.")
    if num_qubits > limits.max_statevector_qubits:
        raise DimensionLimitError(
            f"GHZ state requires {num_qubits} qubits, exceeding configured limit of "
            f"{limits.max_statevector_qubits}."
        )
    dim = 1 << num_qubits
    vec = np.zeros(dim, dtype=COMPLEX_DTYPE)
    inv_sqrt2 = 1.0 / np.sqrt(2.0)
    vec[0] = inv_sqrt2
    vec[-1] = inv_sqrt2
    return StateVector(vec, limits=limits)
