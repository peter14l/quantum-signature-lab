"""FastAPI route definitions for ``/api/v1``."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Query, Response

from qslab.api import service
from qslab.schemas.models import (
    ExperimentRequest,
    ExperimentResult,
    ProtocolProfileDetail,
    ProtocolProfileSummary,
    StateInspectRequest,
    StateInspectResponse,
    StateMeasureRequest,
    StateMeasureResponse,
)

router = APIRouter()


@router.get("/protocols", response_model=list[ProtocolProfileSummary])
def list_protocols_endpoint() -> list[ProtocolProfileSummary]:
    """Return summary metadata for all registered protocol profiles."""
    return service.list_protocols()


@router.get("/protocols/{profile_id}", response_model=ProtocolProfileDetail)
def get_protocol_endpoint(profile_id: str) -> ProtocolProfileDetail:
    """Return detailed metadata, assumptions, and limitations for ``profile_id``."""
    return service.get_protocol_detail(profile_id)


@router.post("/state/inspect", response_model=StateInspectResponse)
def inspect_state_endpoint(payload: StateInspectRequest) -> StateInspectResponse:
    """Prepare a single-qubit state, apply gates, and return exact representations."""
    return service.inspect_state(payload)


@router.post("/state/measure", response_model=StateMeasureResponse)
def measure_state_endpoint(payload: StateMeasureRequest) -> StateMeasureResponse:
    """Compute exact Born probabilities and deterministic sampled shot counts."""
    return service.measure_state(payload)


@router.post("/experiments", response_model=ExperimentResult)
def run_experiment_endpoint(payload: ExperimentRequest) -> ExperimentResult:
    """Run a deterministic Monte Carlo QDS experiment."""
    return service.run_experiment(payload)


@router.get("/experiments/{experiment_id}", response_model=ExperimentResult)
def get_experiment_endpoint(experiment_id: str) -> ExperimentResult:
    """Retrieve a stored experiment result by ID."""
    return service.get_experiment(experiment_id)


@router.get("/experiments/{experiment_id}/export")
def export_experiment_endpoint(
    experiment_id: str,
    format: Literal["json", "csv"] = Query(default="json"),
) -> Response:
    """Export a stored experiment result as JSON or CSV."""
    if format == "csv":
        content = service.export_experiment_csv(experiment_id)
        return Response(
            content=content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="{experiment_id}.csv"',
            },
        )
    content = service.export_experiment_json(experiment_id)
    return Response(
        content=content,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{experiment_id}.json"',
        },
    )
