"""Pydantic v2 request and response schemas for the Quantum Signature Lab API."""

from __future__ import annotations

import math
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

StatePreset = Literal["|0>", "|1>", "|+>", "|->"]
PauliGate = Literal["I", "X", "Y", "Z", "H"]
MeasurementBasis = Literal["Z", "X", "Y"]
ScenarioType = Literal["honest", "replay", "forgery", "impersonation"]


def _reject_bool_for_int(value: Any, field_name: str) -> None:
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be an integer, not a boolean.")


class HealthResponse(BaseModel):
    """Health-check response payload."""

    status: str
    version: str | None = None


class ProtocolProfileSummary(BaseModel):
    """Summary metadata for a registered QDS protocol profile."""

    profile_id: str
    name: str
    status: str
    citation: str | None = None
    summary: str


class ProtocolProfileDetail(ProtocolProfileSummary):
    """Detailed metadata, parameters, assumptions, and limitations for a profile."""

    roles: list[str]
    default_parameters: dict[str, Any]
    assumptions: list[str]
    limitations: list[str]


class ComplexNumber(BaseModel):
    """JSON-serializable representation of a complex number."""

    real: float
    imag: float


class _BaseStateRequest(BaseModel):
    """Shared validation for single-qubit state preparation and gate application."""

    model_config = ConfigDict(extra="forbid")

    preset: StatePreset | None = None
    theta: float | None = None
    phi: float | None = None
    gates: list[PauliGate] = Field(default_factory=list, max_length=64)

    @model_validator(mode="after")
    def _validate_state_inputs(self) -> _BaseStateRequest:
        if self.preset is not None and (self.theta is not None or self.phi is not None):
            raise ValueError("Specify either 'preset' or ('theta', 'phi'), not both.")
        if self.preset is None:
            if self.theta is None or self.phi is None:
                raise ValueError("Both 'theta' and 'phi' are required when 'preset' is omitted.")
            if not (math.isfinite(self.theta) and math.isfinite(self.phi)):
                raise ValueError("'theta' and 'phi' must be finite real numbers.")
        return self


class StateInspectRequest(_BaseStateRequest):
    """Request payload for ``POST /api/v1/state/inspect``."""


class StateInspectResponse(BaseModel):
    """Response payload for ``POST /api/v1/state/inspect``."""

    num_qubits: int
    dimension: int
    state_vector: list[ComplexNumber]
    density_matrix: list[list[ComplexNumber]]
    norm: float
    trace: float
    purity: float
    memory_bytes: dict[str, int] | None = None


class StateMeasureRequest(_BaseStateRequest):
    """Request payload for ``POST /api/v1/state/measure``."""

    basis: MeasurementBasis
    shots: int = Field(ge=1, le=100_000)
    seed: int = Field(ge=0)

    @model_validator(mode="before")
    @classmethod
    def _check_non_bool_ints(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "shots" in data:
                _reject_bool_for_int(data["shots"], "shots")
            if "seed" in data:
                _reject_bool_for_int(data["seed"], "seed")
        return data


class StateMeasureResponse(BaseModel):
    """Response payload for ``POST /api/v1/state/measure``."""

    basis: MeasurementBasis
    shots: int
    seed: int
    counts: dict[str, int]
    probabilities: dict[str, float]
    empirical_frequencies: dict[str, float]


class WalldenP1Parameters(BaseModel):
    """Validated parameters for the ``wallden_p1_educational`` protocol profile."""

    model_config = ConfigDict(extra="forbid")

    sequence_length: int = Field(ge=4, le=512)
    s_a: float
    s_v: float
    message: Literal[0, 1]
    channel_noise: float = Field(ge=0.0, le=0.5)
    bind_session_id: bool = True

    @model_validator(mode="before")
    @classmethod
    def _check_non_bool_ints(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "sequence_length" in data:
                _reject_bool_for_int(data["sequence_length"], "sequence_length")
            if "message" in data:
                _reject_bool_for_int(data["message"], "message")
        return data

    @model_validator(mode="after")
    def _validate_protocol_bounds(self) -> WalldenP1Parameters:
        if self.sequence_length % 2 != 0:
            raise ValueError(
                "sequence_length must be even for 50/50 recipient symmetrization; "
                f"got {self.sequence_length}."
            )
        if not (math.isfinite(self.s_a) and math.isfinite(self.s_v)):
            raise ValueError("s_a and s_v must be finite real numbers.")
        if not math.isfinite(self.channel_noise):
            raise ValueError("channel_noise must be a finite real number.")
        if not (0.0 < self.s_a < self.s_v < 0.5):
            raise ValueError(
                f"Thresholds must satisfy 0.0 < s_a < s_v < 0.5; "
                f"got s_a={self.s_a}, s_v={self.s_v}."
            )
        return self


class ReplayAttackerConfig(BaseModel):
    """Attacker configuration for replay-attack experiments."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["replay"]
    target_session_bound: bool
    intercepted_message: Literal[0, 1]

    @model_validator(mode="before")
    @classmethod
    def _check_non_bool_ints(cls, data: Any) -> Any:
        if isinstance(data, dict) and "intercepted_message" in data:
            _reject_bool_for_int(data["intercepted_message"], "intercepted_message")
        return data


class ForgeryAttackerConfig(BaseModel):
    """Attacker configuration for forgery-attack experiments."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["forgery"]
    forged_message: Literal[0, 1]
    known_fraction: float = Field(ge=0.0, le=1.0)
    strategy: Literal["random_guess", "partial_knowledge"]

    @model_validator(mode="before")
    @classmethod
    def _check_non_bool_ints(cls, data: Any) -> Any:
        if isinstance(data, dict) and "forged_message" in data:
            _reject_bool_for_int(data["forged_message"], "forged_message")
        return data

    @model_validator(mode="after")
    def _validate_finite_fraction(self) -> ForgeryAttackerConfig:
        if not math.isfinite(self.known_fraction):
            raise ValueError("known_fraction must be finite.")
        return self


class ImpersonationAttackerConfig(BaseModel):
    """Attacker configuration for impersonation-attack experiments."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["impersonation"]
    target_role: Literal["alice"]
    spoof_authenticated_channel: bool
    strategy: Literal["random_states", "basis_guessing"]


AttackerConfig = Annotated[
    ReplayAttackerConfig | ForgeryAttackerConfig | ImpersonationAttackerConfig,
    Field(discriminator="type"),
]


class ExperimentRequest(BaseModel):
    """Request payload for ``POST /api/v1/experiments``."""

    model_config = ConfigDict(extra="forbid")

    protocol_profile_id: str = Field(min_length=1)
    scenario: ScenarioType
    parameters: WalldenP1Parameters
    trials: int = Field(ge=1, le=10_000)
    seed: int = Field(ge=0)
    attacker: AttackerConfig | None = None

    @model_validator(mode="before")
    @classmethod
    def _check_non_bool_ints(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "trials" in data:
                _reject_bool_for_int(data["trials"], "trials")
            if "seed" in data:
                _reject_bool_for_int(data["seed"], "seed")
        return data

    @model_validator(mode="after")
    def _validate_scenario_attacker(self) -> ExperimentRequest:
        if self.scenario == "honest" and self.attacker is not None:
            raise ValueError("attacker must be null when scenario is 'honest'.")
        if self.scenario != "honest" and self.attacker is None:
            raise ValueError(
                f"attacker configuration is required when scenario is {self.scenario!r}."
            )
        if self.attacker is not None and self.attacker.type != self.scenario:
            raise ValueError(
                f"attacker.type ({self.attacker.type!r}) must match scenario ({self.scenario!r})."
            )
        return self


class ConfidenceIntervalModel(BaseModel):
    """Confidence interval summary for an experiment result."""

    method: str
    confidence_level: float
    lower: float
    upper: float


class ProtocolEventModel(BaseModel):
    """Serializable protocol event trace entry."""

    step: int
    actor: str
    action: str
    detail: str
    status: Literal["pass", "fail", "warn", "info"] | None = None


class MismatchBinModel(BaseModel):
    """Histogram bin for observed signature mismatch counts."""

    label: str
    count: int
    fraction: float | None = None


class ExperimentResult(BaseModel):
    """Complete result record returned by experiment execution and lookup endpoints."""

    experiment_id: str
    created_at: str
    simulator_version: str
    protocol_profile_id: str
    scenario: ScenarioType
    seed: int
    trials: int
    assumptions: list[str]
    limitations: list[str]
    parameters: dict[str, Any] | None = None
    attacker: dict[str, Any] | None = None
    empirical_success_rate: float
    accepted_count: int | None = None
    rejected_count: int | None = None
    rejection_rate: float | None = None
    confidence_interval: ConfidenceIntervalModel
    analytical_probability: float | None = None
    security_bound: float | None = None
    mismatch_distribution: list[MismatchBinModel] | dict[str, int] | None = None
    runtime_ms: float
    peak_memory_bytes: int | None = None
    complexity_notes: str
    events: list[ProtocolEventModel] | None = None
