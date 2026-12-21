"""Projective measurements, Born-rule probabilities, and post-measurement state collapse."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, overload

import numpy as np
from numpy.typing import ArrayLike

from qslab.quantum.config import COMPLEX_DTYPE, DEFAULT_LIMITS, SimulationLimits
from qslab.quantum.errors import DimensionLimitError, ValidationError
from qslab.quantum.operators import HADAMARD, PAULI_I, PAULI_Y, tensor_product
from qslab.quantum.states import ComplexArray, DensityMatrix, StateVector


@dataclass(frozen=True, slots=True)
class ProjectiveMeasurement:
    """Validated complete orthogonal set of Hermitian projectors ``{P_k}``.

    Invariants enforced on construction:
    - Each ``P_k`` is square of identical power-of-2 dimension ``2^n``.
    - Hermiticity: ``P_k == P_k^dagger``.
    - Idempotence: ``P_k^2 == P_k``.
    - Orthogonality: ``P_j P_k == 0`` for ``j != k``.
    - Completeness: ``sum_k P_k == I``.
    """

    projectors: tuple[ComplexArray, ...]
    labels: tuple[str, ...]
    dim: int
    tolerance: float

    def __init__(
        self,
        projectors: Sequence[ArrayLike],
        *,
        labels: Sequence[str] | None = None,
        limits: SimulationLimits = DEFAULT_LIMITS,
    ) -> None:
        if not projectors:
            raise ValidationError("ProjectiveMeasurement requires at least one projector.")

        tol = limits.tolerance
        parsed: list[ComplexArray] = []
        first_dim: int | None = None
        max_dim = 1 << limits.max_statevector_qubits

        for idx, proj in enumerate(projectors):
            arr = np.asarray(proj, dtype=COMPLEX_DTYPE)
            if arr.ndim != 2 or arr.shape[0] != arr.shape[1] or arr.shape[0] < 2:
                raise ValidationError(
                    f"Projector {idx} must be a square 2D matrix of size >= 2; got {arr.shape}."
                )
            if not np.all(np.isfinite(arr)):
                raise ValidationError(f"Projector {idx} contains non-finite entries.")
            dim = arr.shape[0]
            if (dim & (dim - 1)) != 0:
                raise ValidationError(f"Projector {idx} dimension must be a power of 2; got {dim}.")
            if dim > max_dim:
                raise DimensionLimitError(f"Projector dimension {dim} exceeds limit {max_dim}.")
            if first_dim is None:
                first_dim = dim
            elif dim != first_dim:
                raise ValidationError(
                    f"Projector {idx} dimension {dim} does not match expected {first_dim}."
                )

            if not np.allclose(arr, arr.conj().T, atol=tol, rtol=0.0):
                raise ValidationError(f"Projector {idx} is not Hermitian.")
            if not np.allclose(arr @ arr, arr, atol=tol, rtol=0.0):
                raise ValidationError(f"Projector {idx} is not idempotent (P^2 != P).")

            frozen = arr.copy()
            frozen.setflags(write=False)
            parsed.append(frozen)

        assert first_dim is not None
        zero = np.zeros((first_dim, first_dim), dtype=COMPLEX_DTYPE)
        for i in range(len(parsed)):
            for j in range(i + 1, len(parsed)):
                if not np.allclose(parsed[i] @ parsed[j], zero, atol=tol, rtol=0.0):
                    raise ValidationError(f"Projectors {i} and {j} are not mutually orthogonal.")

        total = np.sum(parsed, axis=0)
        eye = np.eye(first_dim, dtype=COMPLEX_DTYPE)
        if not np.allclose(total, eye, atol=tol, rtol=0.0):
            raise ValidationError("Projectors do not sum to the identity (incomplete set).")

        if labels is None:
            resolved_labels = tuple(str(i) for i in range(len(parsed)))
        else:
            if len(labels) != len(parsed):
                raise ValidationError(
                    f"Expected {len(parsed)} labels to match projectors; got {len(labels)}."
                )
            resolved_labels = tuple(labels)

        object.__setattr__(self, "projectors", tuple(parsed))
        object.__setattr__(self, "labels", resolved_labels)
        object.__setattr__(self, "dim", first_dim)
        object.__setattr__(self, "tolerance", tol)


@dataclass(frozen=True, slots=True)
class MeasurementOutcome:
    """Result of a single projective measurement shot, including collapsed state."""

    outcome_index: int
    label: str
    probability: float
    probabilities: tuple[float, ...]
    post_state: StateVector | DensityMatrix


@dataclass(frozen=True, slots=True)
class MeasurementSampleResult:
    """Aggregated statistics across ``shots`` independent Born-rule samples."""

    shots: int
    counts: tuple[int, ...]
    frequencies: tuple[float, ...]
    probabilities: tuple[float, ...]
    labels: tuple[str, ...]


def projector_from_state(state: StateVector) -> ComplexArray:
    """Build rank-1 projector ``|psi><psi|`` from a validated ``StateVector``."""
    return np.outer(state.amplitudes, state.amplitudes.conj()).astype(COMPLEX_DTYPE, copy=False)


def computational_basis_measurement(
    num_qubits: int, *, limits: SimulationLimits = DEFAULT_LIMITS
) -> ProjectiveMeasurement:
    """Construct the ``2^n``-outcome computational-basis projective measurement."""
    if num_qubits < 1:
        raise ValidationError(f"num_qubits must be at least 1; got {num_qubits}.")
    if num_qubits > limits.max_statevector_qubits:
        raise DimensionLimitError(
            f"Measurement requires {num_qubits} qubits, exceeding limit of "
            f"{limits.max_statevector_qubits}."
        )
    dim = 1 << num_qubits
    projectors: list[ComplexArray] = []
    labels: list[str] = []
    for idx in range(dim):
        proj = np.zeros((dim, dim), dtype=COMPLEX_DTYPE)
        proj[idx, idx] = 1.0 + 0.0j
        projectors.append(proj)
        labels.append(format(idx, f"0{num_qubits}b"))
    return ProjectiveMeasurement(projectors, labels=labels, limits=limits)


def pauli_basis_measurement(
    basis: Literal["X", "Y", "Z"],
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> ProjectiveMeasurement:
    """Construct single-qubit eigenbasis projective measurement for ``X``, ``Y``, or ``Z``."""
    key = basis.upper()
    if key == "Z":
        return computational_basis_measurement(1, limits=limits)
    if key == "X":
        plus = HADAMARD[:, 0]
        minus = HADAMARD[:, 1]
        return ProjectiveMeasurement(
            [np.outer(plus, plus.conj()), np.outer(minus, minus.conj())],
            labels=("+", "-"),
            limits=limits,
        )
    if key == "Y":
        p_plus = 0.5 * (PAULI_I + PAULI_Y)
        p_minus = 0.5 * (PAULI_I - PAULI_Y)
        return ProjectiveMeasurement([p_plus, p_minus], labels=("+i", "-i"), limits=limits)
    raise ValidationError(f"Unknown Pauli basis {basis!r}; expected 'X', 'Y', or 'Z'.")


def tensor_measurement(
    *measurements: ProjectiveMeasurement,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> ProjectiveMeasurement:
    """Combine independent single/multi-qubit projective measurements via tensor products."""
    if not measurements:
        raise ValidationError("tensor_measurement requires at least one measurement.")
    total_dim = 1
    max_dim = 1 << limits.max_statevector_qubits
    for meas in measurements:
        total_dim *= meas.dim
        if total_dim > max_dim:
            raise DimensionLimitError(
                f"Tensor measurement dimension {total_dim} exceeds limit {max_dim}."
            )

    current_projs = list(measurements[0].projectors)
    current_labels = list(measurements[0].labels)
    for meas in measurements[1:]:
        next_projs: list[ComplexArray] = []
        next_labels: list[str] = []
        for p_a, lbl_a in zip(current_projs, current_labels, strict=True):
            for p_b, lbl_b in zip(meas.projectors, meas.labels, strict=True):
                next_projs.append(tensor_product(p_a, p_b, limits=limits))
                next_labels.append(f"{lbl_a}{lbl_b}")
        current_projs = next_projs
        current_labels = next_labels
    return ProjectiveMeasurement(current_projs, labels=current_labels, limits=limits)


def measurement_probabilities(
    measurement: ProjectiveMeasurement,
    state: StateVector | DensityMatrix,
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> tuple[float, ...]:
    """Compute Born-rule probabilities ``p_k = <psi|P_k|psi>`` or ``Tr(P_k rho)``."""
    if measurement.dim != state.dim:
        raise ValidationError(
            f"Measurement dimension {measurement.dim} does not match state dimension {state.dim}."
        )
    tol = max(limits.tolerance, measurement.tolerance)
    probs: list[float] = []
    for proj in measurement.projectors:
        if isinstance(state, StateVector):
            raw = complex(np.vdot(state.amplitudes, proj @ state.amplitudes))
        else:
            raw = complex(np.trace(proj @ state.matrix))

        if abs(raw.imag) > tol:
            raise ValidationError(
                f"Born probability has non-negligible imaginary part {raw.imag:.3e}."
            )
        val = float(raw.real)
        if val < -tol:
            raise ValidationError(f"Born probability is negative: {val:.3e}.")
        probs.append(0.0 if val < 0.0 else val)

    total = sum(probs)
    if abs(total - 1.0) > tol:
        raise ValidationError(f"Born probabilities sum to {total:.12g}, expected 1.0.")
    return tuple(probs)


@overload
def post_measurement_state(
    measurement: ProjectiveMeasurement,
    state: StateVector,
    outcome_index: int,
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> StateVector: ...


@overload
def post_measurement_state(
    measurement: ProjectiveMeasurement,
    state: DensityMatrix,
    outcome_index: int,
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> DensityMatrix: ...


def post_measurement_state(
    measurement: ProjectiveMeasurement,
    state: StateVector | DensityMatrix,
    outcome_index: int,
    *,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> StateVector | DensityMatrix:
    """Return the normalized post-measurement state for a nonzero-probability outcome."""
    if not (0 <= outcome_index < len(measurement.projectors)):
        raise ValidationError(
            f"outcome_index {outcome_index} out of range [0, {len(measurement.projectors) - 1}]."
        )
    probs = measurement_probabilities(measurement, state, limits=limits)
    prob = probs[outcome_index]
    tol = max(limits.tolerance, measurement.tolerance)
    if prob <= tol:
        raise ValidationError(
            f"Cannot collapse onto zero-probability outcome {outcome_index} (p = {prob:.3e})."
        )
    proj = measurement.projectors[outcome_index]
    if isinstance(state, StateVector):
        collapsed = (proj @ state.amplitudes) / np.sqrt(prob)
        return StateVector(collapsed, limits=limits)
    collapsed_dm = (proj @ state.matrix @ proj) / prob
    return DensityMatrix(collapsed_dm, limits=limits)


def measure(
    measurement: ProjectiveMeasurement,
    state: StateVector | DensityMatrix,
    *,
    rng: np.random.Generator,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> MeasurementOutcome:
    """Perform a single projective measurement using an explicit seeded ``Generator``."""
    probs = measurement_probabilities(measurement, state, limits=limits)
    prob_array = np.array(probs, dtype=np.float64)
    prob_array /= prob_array.sum()
    outcome_index = int(rng.choice(len(probs), p=prob_array))
    post_state = post_measurement_state(measurement, state, outcome_index, limits=limits)
    return MeasurementOutcome(
        outcome_index=outcome_index,
        label=measurement.labels[outcome_index],
        probability=probs[outcome_index],
        probabilities=probs,
        post_state=post_state,
    )


def sample_measurements(
    measurement: ProjectiveMeasurement,
    state: StateVector | DensityMatrix,
    *,
    rng: np.random.Generator,
    shots: int,
    limits: SimulationLimits = DEFAULT_LIMITS,
) -> MeasurementSampleResult:
    """Sample ``shots`` independent measurement outcomes from Born probabilities."""
    if shots < 1:
        raise ValidationError(f"shots must be at least 1; got {shots}.")
    probs = measurement_probabilities(measurement, state, limits=limits)
    prob_array = np.array(probs, dtype=np.float64)
    prob_array /= prob_array.sum()
    counts_arr = rng.multinomial(shots, prob_array)
    counts = tuple(int(c) for c in counts_arr)
    frequencies = tuple(c / shots for c in counts)
    return MeasurementSampleResult(
        shots=shots,
        counts=counts,
        frequencies=frequencies,
        probabilities=probs,
        labels=measurement.labels,
    )
