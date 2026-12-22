"""Pauli operators, standard single-qubit gates, tensor products, and operator application."""

from __future__ import annotations

from typing import Literal, overload

import numpy as np
from numpy.typing import ArrayLike

from qslab.quantum.config import COMPLEX_DTYPE, DEFAULT_LIMITS, SimulationLimits
from qslab.quantum.errors import DimensionLimitError, ValidationError
from qslab.quantum.states import ComplexArray, DensityMatrix, StateVector


def _readonly_matrix(values: list[list[complex]]) -> ComplexArray:
    arr = np.array(values, dtype=COMPLEX_DTYPE)
    arr.setflags(write=False)
    return arr


PAULI_I: ComplexArray = _readonly_matrix([[1.0, 0.0], [0.0, 1.0]])
PAULI_X: ComplexArray = _readonly_matrix([[0.0, 1.0], [1.0, 0.0]])
PAULI_Y: ComplexArray = _readonly_matrix([[0.0, -1.0j], [1.0j, 0.0]])
PAULI_Z: ComplexArray = _readonly_matrix([[1.0, 0.0], [0.0, -1.0]])
HADAMARD: ComplexArray = _readonly_matrix(
    [[1.0 / np.sqrt(2.0), 1.0 / np.sqrt(2.0)], [1.0 / np.sqrt(2.0), -1.0 / np.sqrt(2.0)]]
)
CNOT: ComplexArray = _readonly_matrix(
    [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
        [0.0, 0.0, 1.0, 0.0],
    ]
)

_PAULI_MAP: dict[str, ComplexArray] = {
    "I": PAULI_I,
    "X": PAULI_X,
    "Y": PAULI_Y,
    "Z": PAULI_Z,
}

PauliName = Literal["I", "X", "Y", "Z"]


def pauli_operator(name: PauliName) -> ComplexArray:
    """Return a copy of the named single-qubit Pauli matrix (``I``, ``X``, ``Y``, or ``Z``)."""
    key = name.upper()
    if key not in _PAULI_MAP:
        raise ValidationError(f"Unknown Pauli operator {name!r}; expected 'I', 'X', 'Y', or 'Z'.")
    return _PAULI_MAP[key].copy()


def _validate_square_operator(operator: ArrayLike, label: str = "Operator") -> ComplexArray:
    arr = np.asarray(operator, dtype=COMPLEX_DTYPE)
    if arr.ndim != 2 or arr.shape[0] != arr.shape[1] or arr.shape[0] < 2:
        raise ValidationError(
            f"{label} must be a square 2D matrix of size >= 2; got shape {arr.shape}."
        )
    if not np.all(np.isfinite(arr)):
        raise ValidationError(f"{label} contains non-finite (NaN or Inf) entries.")
    return arr


def is_unitary(operator: ArrayLike, *, tolerance: float = DEFAULT_LIMITS.tolerance) -> bool:
    """Check whether ``operator`` is unitary (``U^dagger U == I`` within ``tolerance``)."""
    arr = _validate_square_operator(operator)
    eye = np.eye(arr.shape[0], dtype=COMPLEX_DTYPE)
    return bool(
        np.allclose(arr.conj().T @ arr, eye, atol=tolerance, rtol=0.0)
        and np.allclose(arr @ arr.conj().T, eye, atol=tolerance, rtol=0.0)
    )


def is_hermitian(operator: ArrayLike, *, tolerance: float = DEFAULT_LIMITS.tolerance) -> bool:
    """Check whether ``operator`` is Hermitian (``A == A^dagger`` within ``tolerance``)."""
    arr = _validate_square_operator(operator)
    return bool(np.allclose(arr, arr.conj().T, atol=tolerance, rtol=0.0))


def tensor_product(
    *operators: ArrayLike,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> ComplexArray:
    """Compute the Kronecker tensor product of one or more square operators.

    Validates the resulting dimension against ``limits.max_statevector_qubits`` before
    allocating the full product matrix.
    """
    if not operators:
        raise ValidationError("tensor_product requires at least one operator.")

    validated = [_validate_square_operator(op, "Operand") for op in operators]
    total_dim = 1
    max_dim = 1 << limits.max_statevector_qubits
    for op in validated:
        total_dim *= op.shape[0]
        if total_dim > max_dim:
            raise DimensionLimitError(
                f"Tensor product dimension {total_dim} exceeds maximum allowed dimension "
                f"{max_dim} ({limits.max_statevector_qubits} qubits)."
            )

    result: ComplexArray = validated[0].copy()
    for op in validated[1:]:
        result = np.kron(result, op).astype(COMPLEX_DTYPE, copy=False)
    return result


def tensor_state(
    *states: StateVector,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> StateVector:
    """Compute the tensor product ``|psi_1> (x) |psi_2> (x) ...`` of pure states."""
    if not states:
        raise ValidationError("tensor_state requires at least one StateVector.")
    total_qubits = sum(state.num_qubits for state in states)
    if total_qubits > limits.max_statevector_qubits:
        raise DimensionLimitError(
            f"Combined state requires {total_qubits} qubits, exceeding limit of "
            f"{limits.max_statevector_qubits}."
        )
    vec = states[0].amplitudes.copy()
    for state in states[1:]:
        vec = np.kron(vec, state.amplitudes).astype(COMPLEX_DTYPE, copy=False)
    return StateVector(vec, limits=limits)


@overload
def apply_unitary(
    unitary: ArrayLike,
    state: StateVector,
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> StateVector: ...


@overload
def apply_unitary(
    unitary: ArrayLike,
    state: DensityMatrix,
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> DensityMatrix: ...


def apply_unitary(
    unitary: ArrayLike,
    state: StateVector | DensityMatrix,
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> StateVector | DensityMatrix:
    """Apply a validated unitary operator ``U`` to a ``StateVector`` or ``DensityMatrix``."""
    op = _validate_square_operator(unitary, "Unitary")
    if op.shape[0] != state.dim:
        raise ValidationError(
            f"Unitary dimension {op.shape[0]} does not match state dimension {state.dim}."
        )
    if not is_unitary(op, tolerance=limits.tolerance):
        raise ValidationError("Operator is not unitary within configured tolerance.")

    if isinstance(state, StateVector):
        return StateVector(op @ state.amplitudes, limits=limits)
    return DensityMatrix(op @ state.matrix @ op.conj().T, limits=limits)


def expectation_value(
    operator: ArrayLike,
    state: StateVector | DensityMatrix,
) -> complex:
    """Compute ``<psi|A|psi>`` for a ``StateVector`` or ``Tr(A rho)`` for a ``DensityMatrix``."""
    op = _validate_square_operator(operator, "Observable")
    if op.shape[0] != state.dim:
        raise ValidationError(
            f"Operator dimension {op.shape[0]} does not match state dimension {state.dim}."
        )
    if isinstance(state, StateVector):
        return complex(np.vdot(state.amplitudes, op @ state.amplitudes))
    return complex(np.trace(op @ state.matrix))
