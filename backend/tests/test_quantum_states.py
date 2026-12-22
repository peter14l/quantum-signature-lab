"""Unit and golden tests for quantum state representations and validation."""

from __future__ import annotations

import numpy as np
import pytest

from qslab.quantum import (
    CNOT,
    HADAMARD,
    PAULI_I,
    DensityMatrix,
    DimensionLimitError,
    SimulationLimits,
    StateVector,
    ValidationError,
    apply_unitary,
    bell_state,
    computational_basis_state,
    density_matrix_from_state_vector,
    estimate_density_matrix_bytes,
    estimate_statevector_bytes,
    ghz_state,
    maximally_mixed_state,
    normalize_state_vector,
    single_qubit_state,
    tensor_product,
    tensor_state,
)


def test_state_vector_accepts_1d_and_column_vector() -> None:
    s1 = StateVector([1.0, 0.0])
    s2 = StateVector([[1.0], [0.0]])
    assert s1.num_qubits == 1
    assert s1.dim == 2
    assert s1.column_vector.shape == (2, 1)
    assert np.allclose(s1.amplitudes, s2.amplitudes)


def test_state_vector_rejects_unnormalized_and_non_power_of_two() -> None:
    with pytest.raises(ValidationError):
        StateVector([1.0, 1.0])
    with pytest.raises(ValidationError):
        StateVector([1.0, 0.0, 0.0])
    with pytest.raises(ValidationError):
        StateVector([np.nan, 0.0])


def test_explicit_normalization_and_zero_rejection() -> None:
    sv = normalize_state_vector([1.0, 1.0])
    expected = np.array([1.0 / np.sqrt(2.0), 1.0 / np.sqrt(2.0)], dtype=np.complex128)
    assert np.allclose(sv.amplitudes, expected)

    with pytest.raises(ValidationError):
        normalize_state_vector([0.0, 0.0])


def test_computational_basis_and_single_qubit_golden_states() -> None:
    ket_01 = computational_basis_state("01")
    assert ket_01.num_qubits == 2
    assert np.allclose(ket_01.amplitudes, [0.0, 1.0, 0.0, 0.0])

    # |+> = single_qubit_state(pi/2, 0)
    plus = single_qubit_state(np.pi / 2.0, 0.0)
    assert np.allclose(plus.amplitudes, [1.0 / np.sqrt(2.0), 1.0 / np.sqrt(2.0)])

    # |+i> = single_qubit_state(pi/2, pi/2)
    plus_i = single_qubit_state(np.pi / 2.0, np.pi / 2.0)
    assert np.allclose(plus_i.amplitudes, [1.0 / np.sqrt(2.0), 1.0j / np.sqrt(2.0)])

    with pytest.raises(ValidationError):
        computational_basis_state("02")


def test_density_matrix_invariants_and_purity() -> None:
    plus = single_qubit_state(np.pi / 2.0, 0.0)
    dm_pure = density_matrix_from_state_vector(plus)
    assert np.isclose(dm_pure.purity(), 1.0)
    assert np.allclose(dm_pure.matrix, [[0.5, 0.5], [0.5, 0.5]])

    dm_mixed = maximally_mixed_state(1)
    assert np.isclose(dm_mixed.purity(), 0.5)

    # Reject non-Hermitian, non-unit-trace, and negative-eigenvalue matrices.
    with pytest.raises(ValidationError):
        DensityMatrix([[0.5, 1.0], [0.0, 0.5]])
    with pytest.raises(ValidationError):
        DensityMatrix([[0.6, 0.0], [0.0, 0.6]])
    with pytest.raises(ValidationError):
        DensityMatrix([[1.2, 0.0], [0.0, -0.2]])


def test_dimension_limits_enforced_before_allocation() -> None:
    tight_limits = SimulationLimits(max_statevector_qubits=3, max_density_matrix_qubits=2)
    with pytest.raises(DimensionLimitError):
        computational_basis_state("0000", limits=tight_limits)
    with pytest.raises(DimensionLimitError):
        maximally_mixed_state(3, limits=tight_limits)

    assert estimate_statevector_bytes(1) == 32
    assert estimate_density_matrix_bytes(1) == 64


def test_bell_ghz_and_cnot_entanglement() -> None:
    phi_plus = bell_state("Phi+")
    assert phi_plus.num_qubits == 2
    assert np.allclose(phi_plus.amplitudes, [1.0 / np.sqrt(2.0), 0.0, 0.0, 1.0 / np.sqrt(2.0)])

    # Preparing Bell state via (H (x) I) followed by CNOT on |00>
    ket_00 = tensor_state(computational_basis_state("0"), computational_basis_state("0"))
    h_i = tensor_product(HADAMARD, PAULI_I)
    created = apply_unitary(CNOT, apply_unitary(h_i, ket_00))
    assert np.allclose(created.amplitudes, phi_plus.amplitudes)

    # Reduced density matrix of qubit 0 is maximally mixed (purity = 0.5), confirming entanglement.
    dm_full = density_matrix_from_state_vector(phi_plus).matrix.reshape(2, 2, 2, 2)
    rho_a = np.einsum("ijik->jk", dm_full)
    assert np.isclose(DensityMatrix(rho_a).purity(), 0.5)

    ghz3 = ghz_state(3)
    assert ghz3.num_qubits == 3
    assert np.allclose(ghz3.amplitudes, [1.0 / np.sqrt(2.0), 0, 0, 0, 0, 0, 0, 1.0 / np.sqrt(2.0)])

    with pytest.raises(ValidationError):
        bell_state("Invalid")
    with pytest.raises(ValidationError):
        ghz_state(1)
    with pytest.raises(DimensionLimitError):
        ghz_state(4, limits=SimulationLimits(max_statevector_qubits=3, max_density_matrix_qubits=2))
