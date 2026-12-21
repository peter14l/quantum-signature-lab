"""Tests for qslab.schemas, qslab.api, and qslab.benchmarks."""

from __future__ import annotations

import csv
import importlib.util
import json
import math
import tempfile
import unittest
from pathlib import Path

from qslab.benchmarks import main as benchmark_main
from qslab.benchmarks import resolve_profile_id, run_benchmark_suite
from qslab.protocols import WALLDEN_P1_PROFILE_ID
from qslab.quantum import ValidationError

HAS_PYDANTIC = importlib.util.find_spec("pydantic") is not None
HAS_FASTAPI_CLIENT = (
    HAS_PYDANTIC
    and importlib.util.find_spec("fastapi") is not None
    and importlib.util.find_spec("httpx") is not None
)


class TestBenchmarks(unittest.TestCase):
    """Tests for the deterministic benchmark CLI and runner."""

    def test_resolve_profile_alias(self) -> None:
        canonical, note = resolve_profile_id("educational-demo")
        self.assertEqual(canonical, WALLDEN_P1_PROFILE_ID)
        self.assertIsNotNone(note)

        canonical_direct, note_direct = resolve_profile_id(WALLDEN_P1_PROFILE_ID)
        self.assertEqual(canonical_direct, WALLDEN_P1_PROFILE_ID)
        self.assertIsNone(note_direct)

    def test_benchmark_runner_writes_valid_json_and_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            exit_code = benchmark_main(
                [
                    "--trials",
                    "10",
                    "--profile",
                    "educational-demo",
                    "--seed",
                    "20261222",
                    "--output-dir",
                    str(out_dir),
                ]
            )
            self.assertEqual(exit_code, 0)

            json_path = out_dir / "benchmark_summary.json"
            csv_path = out_dir / "benchmark_summary.csv"
            self.assertTrue(json_path.exists())
            self.assertTrue(csv_path.exists())

            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["protocol_profile_id"], WALLDEN_P1_PROFILE_ID)
            self.assertEqual(payload["requested_profile"], "educational-demo")
            self.assertIsNotNone(payload["profile_alias_note"])
            self.assertEqual(payload["trials"], 10)
            self.assertEqual(payload["seed"], 20261222)
            scenarios = {row["scenario"]: row for row in payload["scenarios"]}
            self.assertEqual(
                set(scenarios.keys()), {"honest", "replay", "forgery", "impersonation"}
            )
            self.assertEqual(scenarios["honest"]["empirical_success_rate"], 1.0)
            self.assertEqual(scenarios["replay"]["empirical_success_rate"], 0.0)
            self.assertEqual(scenarios["impersonation"]["empirical_success_rate"], 0.0)

            with csv_path.open("r", encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 4)
            self.assertEqual({r["scenario"] for r in rows}, set(scenarios.keys()))

    def test_benchmark_rejects_invalid_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValidationError):
                run_benchmark_suite(
                    trials=0,
                    profile_id=WALLDEN_P1_PROFILE_ID,
                    seed=1,
                    output_dir=tmpdir,
                )
            with self.assertRaises(ValidationError):
                run_benchmark_suite(
                    trials=10,
                    profile_id=WALLDEN_P1_PROFILE_ID,
                    seed=-1,
                    output_dir=tmpdir,
                )


@unittest.skipUnless(HAS_PYDANTIC, "pydantic is required for schema and service tests")
class TestSchemasAndService(unittest.TestCase):
    """Tests for Pydantic schemas and framework-independent service functions."""

    def setUp(self) -> None:
        from qslab.api import service

        service.clear_experiment_store()

    def _base_params(self) -> dict[str, object]:
        return {
            "sequence_length": 16,
            "s_a": 0.1,
            "s_v": 0.25,
            "message": 0,
            "channel_noise": 0.0,
            "bind_session_id": True,
        }

    def test_schema_rejects_unknown_fields_missing_seed_and_invalid_thresholds(self) -> None:
        from pydantic import ValidationError as PydanticValidationError

        from qslab.schemas.models import (
            ExperimentRequest,
            StateInspectRequest,
            StateMeasureRequest,
            WalldenP1Parameters,
        )

        # Unknown field on StateInspectRequest
        with self.assertRaises(PydanticValidationError):
            StateInspectRequest(preset="|0>", gates=[], unexpected_field=123)  # type: ignore[call-arg]

        # Missing seed on StateMeasureRequest
        with self.assertRaises(PydanticValidationError):
            StateMeasureRequest(preset="|0>", gates=[], basis="Z", shots=10)  # type: ignore[call-arg]

        # Invalid s_a >= s_v
        with self.assertRaises(PydanticValidationError):
            WalldenP1Parameters(
                sequence_length=16,
                s_a=0.3,
                s_v=0.25,
                message=0,
                channel_noise=0.0,
                bind_session_id=True,
            )

        # Odd sequence_length
        with self.assertRaises(PydanticValidationError):
            WalldenP1Parameters(
                sequence_length=15,
                s_a=0.1,
                s_v=0.25,
                message=0,
                channel_noise=0.0,
                bind_session_id=True,
            )

        # Missing seed on ExperimentRequest
        with self.assertRaises(PydanticValidationError):
            ExperimentRequest(  # type: ignore[call-arg]
                protocol_profile_id=WALLDEN_P1_PROFILE_ID,
                scenario="honest",
                parameters=self._base_params(),  # type: ignore[arg-type]
                trials=10,
                attacker=None,
            )

        # Attacker required for attack scenarios
        with self.assertRaises(PydanticValidationError):
            ExperimentRequest(
                protocol_profile_id=WALLDEN_P1_PROFILE_ID,
                scenario="forgery",
                parameters=self._base_params(),  # type: ignore[arg-type]
                trials=10,
                seed=42,
                attacker=None,
            )

        # Attacker forbidden for honest scenario
        with self.assertRaises(PydanticValidationError):
            ExperimentRequest(
                protocol_profile_id=WALLDEN_P1_PROFILE_ID,
                scenario="honest",
                parameters=self._base_params(),  # type: ignore[arg-type]
                trials=10,
                seed=42,
                attacker={  # type: ignore[arg-type]
                    "type": "replay",
                    "target_session_bound": True,
                    "intercepted_message": 1,
                },
            )

    def test_state_inspect_and_measure_service(self) -> None:
        from qslab.api import service
        from qslab.schemas.models import StateInspectRequest, StateMeasureRequest

        inspected = service.inspect_state(StateInspectRequest(preset="|0>", gates=["H"]))
        self.assertEqual(inspected.num_qubits, 1)
        self.assertEqual(inspected.dimension, 2)
        self.assertAlmostEqual(inspected.norm, 1.0, places=9)
        self.assertAlmostEqual(inspected.purity, 1.0, places=9)
        self.assertAlmostEqual(inspected.state_vector[0].real, 1.0 / math.sqrt(2.0), places=7)

        req = StateMeasureRequest(preset="|0>", gates=["H"], basis="Z", shots=200, seed=12345)
        m1 = service.measure_state(req)
        m2 = service.measure_state(req)
        self.assertEqual(m1.counts, m2.counts)
        self.assertEqual(sum(m1.counts.values()), 200)
        self.assertAlmostEqual(m1.probabilities["0"], 0.5, places=7)
        self.assertAlmostEqual(m1.probabilities["1"], 0.5, places=7)

    def test_run_experiment_all_four_scenarios_and_exports(self) -> None:
        from qslab.api import service
        from qslab.schemas.models import ExperimentRequest

        scenarios_and_attackers: list[tuple[str, dict[str, object] | None]] = [
            ("honest", None),
            (
                "replay",
                {
                    "type": "replay",
                    "target_session_bound": True,
                    "intercepted_message": 1,
                },
            ),
            (
                "forgery",
                {
                    "type": "forgery",
                    "forged_message": 1,
                    "known_fraction": 0.5,
                    "strategy": "partial_knowledge",
                },
            ),
            (
                "impersonation",
                {
                    "type": "impersonation",
                    "target_role": "alice",
                    "spoof_authenticated_channel": False,
                    "strategy": "random_states",
                },
            ),
        ]

        for scenario, attacker in scenarios_and_attackers:
            req = ExperimentRequest(
                protocol_profile_id=WALLDEN_P1_PROFILE_ID,
                scenario=scenario,  # type: ignore[arg-type]
                parameters=self._base_params(),  # type: ignore[arg-type]
                trials=10,
                seed=99,
                attacker=attacker,  # type: ignore[arg-type]
            )
            res = service.run_experiment(req)
            self.assertEqual(res.scenario, scenario)
            self.assertEqual(res.trials, 10)
            self.assertIsNone(res.security_bound)
            fetched = service.get_experiment(res.experiment_id)
            self.assertEqual(fetched.experiment_id, res.experiment_id)

            json_export = service.export_experiment_json(res.experiment_id)
            parsed = json.loads(json_export)
            self.assertEqual(parsed["experiment_id"], res.experiment_id)

            csv_export = service.export_experiment_csv(res.experiment_id)
            rows = list(csv.reader(csv_export.splitlines()))
            self.assertEqual(rows[0], ["field", "value"])
            field_map = {r[0]: r[1] for r in rows[1:]}
            self.assertEqual(field_map["experiment_id"], res.experiment_id)
            self.assertEqual(field_map["scenario"], scenario)

    def test_reproducibility_and_not_found(self) -> None:
        from qslab.api import service
        from qslab.schemas.models import ExperimentRequest

        req = ExperimentRequest(
            protocol_profile_id=WALLDEN_P1_PROFILE_ID,
            scenario="honest",
            parameters=self._base_params(),  # type: ignore[arg-type]
            trials=12,
            seed=777,
            attacker=None,
        )
        r1 = service.run_experiment(req)
        r2 = service.run_experiment(req)
        self.assertEqual(r1.empirical_success_rate, r2.empirical_success_rate)
        self.assertEqual(r1.mismatch_distribution, r2.mismatch_distribution)

        with self.assertRaises(service.NotFoundError):
            service.get_experiment("nonexistent-id")


@unittest.skipUnless(HAS_FASTAPI_CLIENT, "fastapi and httpx are required for HTTP route tests")
class TestFastAPIRoutes(unittest.TestCase):
    """Integration tests via FastAPI TestClient."""

    def test_http_endpoints_and_error_shape(self) -> None:
        from fastapi.testclient import TestClient

        from qslab.api.app import create_app

        client = TestClient(create_app())

        health = client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        protocols = client.get("/api/v1/protocols")
        self.assertEqual(protocols.status_code, 200)
        self.assertEqual(protocols.json()[0]["profile_id"], WALLDEN_P1_PROFILE_ID)

        bad_req = client.post("/api/v1/state/inspect", json={"preset": "|0>", "extra": 1})
        self.assertEqual(bad_req.status_code, 422)
        self.assertIn("error", bad_req.json())

        missing = client.get("/api/v1/experiments/does-not-exist")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json()["error"]["code"], "NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
