"""Unit, golden, and reproducibility tests for projective measurements."""

from __future__ import annotations

import numpy as np
import pytest

from qslab.quantum import (
    PAULI_I,
    PAULI_Z,
    ProjectiveMeasurement,
    ValidationError,
    computational_basis_measurement,
    computational_basis_state,
    maximally_mixed_state,
    measure,
    measurement_probabilities,
    pauli_basis_measurement,
    post_measurement_state,
    projector_from_state,
    sample_measurements,
    single_qubit_state,
    tensor_measurement,
)


def test_projector_set_invariants() -> None:
    z_meas = computational_basis_measurement(1)
    assert len(z_meas.projectors) == 2
    assert z_meas.labels == ("0", "1")

    # Reject incomplete, non-orthogonal, or non-idempotent projector sets.
    p0 = projector_from_state(computational_basis_state("0"))
    with pytest.raises(ValidationError):
        ProjectiveMeasurement([p0])
    with pytest.raises(ValidationError):
        ProjectiveMeasurement([0.5 * PAULI_I, 0.5 * PAULI_I])
    with pytest.raises(ValidationError):
        ProjectiveMeasurement([p0, p0])


def test_born_probabilities_and_post_measurement_state() -> None:
    ket_0 = computational_basis_state("0")
    x_meas = pauli_basis_measurement("X")
    probs = measurement_probabilities(x_meas, ket_0)
    assert np.allclose(probs, [0.5, 0.5])

    collapsed = post_measurement_state(x_meas, ket_0, outcome_index=0)
    plus = single_qubit_state(np.pi / 2.0, 0.0)
    assert np.allclose(collapsed.amplitudes, plus.amplitudes)

    # Zero-probability collapse must fail loudly.
    z_meas = pauli_basis_measurement("Z")
    with pytest.raises(ValidationError):
        post_measurement_state(z_meas, ket_0, outcome_index=1)


def test_density_matrix_measurement_and_tensor_measurement() -> None:
    dm_mixed = maximally_mixed_state(1)
    y_meas = pauli_basis_measurement("Y")
    probs = measurement_probabilities(y_meas, dm_mixed)
    assert np.allclose(probs, [0.5, 0.5])

    collapsed_dm = post_measurement_state(y_meas, dm_mixed, outcome_index=0)
    assert np.isclose(collapsed_dm.purity(), 1.0)

    zx_meas = tensor_measurement(
        pauli_basis_measurement("Z"),
        pauli_basis_measurement("X"),
    )
    assert zx_meas.dim == 4
    assert zx_meas.labels == ("0+", "0-", "1+", "1-")


def test_seeded_measurement_reproducibility() -> None:
    plus = single_qubit_state(np.pi / 2.0, 0.0)
    z_meas = computational_basis_measurement(1)

    out_a = measure(z_meas, plus, rng=np.random.default_rng(42))
    out_b = measure(z_meas, plus, rng=np.random.default_rng(42))
    assert out_a.outcome_index == out_b.outcome_index
    assert out_a.label == out_b.label
    assert np.allclose(out_a.post_state.amplitudes, out_b.post_state.amplitudes)

    sample_a = sample_measurements(z_meas, plus, rng=np.random.default_rng(123), shots=200)
    sample_b = sample_measurements(z_meas, plus, rng=np.random.default_rng(123), shots=200)
    assert sample_a == sample_b
    assert sum(sample_a.counts) == 200
    assert np.isclose(sum(sample_a.frequencies), 1.0)

    # Confirm non-trivial Z-basis expectation on |+> is 0
    assert np.isclose(np.trace(PAULI_Z @ plus.to_density_matrix().matrix), 0.0)
