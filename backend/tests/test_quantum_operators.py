"""Unit and mathematical golden tests for Pauli operators and tensor products."""

from __future__ import annotations

import numpy as np
import pytest

from qslab.quantum import (
    HADAMARD,
    PAULI_I,
    PAULI_X,
    PAULI_Y,
    PAULI_Z,
    DimensionLimitError,
    SimulationLimits,
    ValidationError,
    apply_unitary,
    computational_basis_state,
    expectation_value,
    is_hermitian,
    is_unitary,
    pauli_operator,
    single_qubit_state,
    tensor_product,
    tensor_state,
)


def test_pauli_matrices_are_hermitian_and_unitary() -> None:
    for name in ("I", "X", "Y", "Z"):
        mat = pauli_operator(name)
        assert is_hermitian(mat)
        assert is_unitary(mat)
        assert np.allclose(mat @ mat, PAULI_I)


def test_pauli_multiplication_identities() -> None:
    assert np.allclose(PAULI_X @ PAULI_Y, 1j * PAULI_Z)
    assert np.allclose(PAULI_Y @ PAULI_Z, 1j * PAULI_X)
    assert np.allclose(PAULI_Z @ PAULI_X, 1j * PAULI_Y)
    assert np.allclose(PAULI_Y @ PAULI_X, -1j * PAULI_Z)
    assert np.allclose(HADAMARD @ PAULI_Z @ HADAMARD, PAULI_X)


def test_tensor_product_and_tensor_state() -> None:
    xz = tensor_product(PAULI_X, PAULI_Z)
    assert xz.shape == (4, 4)
    assert is_unitary(xz)

    ket_0 = computational_basis_state("0")
    ket_1 = computational_basis_state("1")
    ket_01 = tensor_state(ket_0, ket_1)
    assert np.allclose(ket_01.amplitudes, [0.0, 1.0, 0.0, 0.0])

    flipped = apply_unitary(xz, ket_01)
    # X|0> = |1>, Z|1> = -|1>, so (X (x) Z)|01> = -|11>
    assert np.allclose(flipped.amplitudes, [0.0, 0.0, 0.0, -1.0])


def test_apply_unitary_and_expectation_value() -> None:
    ket_0 = computational_basis_state("0")
    plus = apply_unitary(HADAMARD, ket_0)
    assert np.isclose(expectation_value(PAULI_X, plus), 1.0)
    assert np.isclose(expectation_value(PAULI_Z, plus), 0.0)

    dm_plus = single_qubit_state(np.pi / 2.0, 0.0).to_density_matrix()
    dm_rotated = apply_unitary(PAULI_Z, dm_plus)
    # Z|+> = |->, so <X> becomes -1
    assert np.isclose(expectation_value(PAULI_X, dm_rotated), -1.0)


def test_operator_validation_and_limits() -> None:
    non_unitary = np.array([[1.0, 1.0], [0.0, 1.0]], dtype=np.complex128)
    assert not is_unitary(non_unitary)
    with pytest.raises(ValidationError):
        apply_unitary(non_unitary, computational_basis_state("0"))

    tight = SimulationLimits(max_statevector_qubits=2, max_density_matrix_qubits=1)
    with pytest.raises(DimensionLimitError):
        tensor_product(PAULI_X, PAULI_Y, PAULI_Z, limits=tight)
