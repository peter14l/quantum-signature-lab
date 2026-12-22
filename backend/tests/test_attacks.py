"""Unit tests for qslab.attacks (replay, forgery, impersonation)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import numpy as np

try:
    import pytest
except ImportError:  # pragma: no cover - fallback when pytest is not installed

    class _PytestShim:
        @staticmethod
        @contextmanager
        def raises(expected_exception: type[BaseException]) -> Iterator[None]:
            try:
                yield
            except expected_exception:
                return
            raise AssertionError(f"Expected {expected_exception.__name__} to be raised.")

    pytest = _PytestShim()  # type: ignore[assignment]

from qslab.attacks import (
    AttackOutcome,
    AttackStrategy,
    ForgeryAttack,
    ImpersonationAttack,
    ReplayAttack,
)
from qslab.protocols import WalldenP1Config, get_protocol_profile


def test_attack_strategies_implement_protocol() -> None:
    replay = ReplayAttack()
    forgery = ForgeryAttack()
    impersonation = ImpersonationAttack()

    assert isinstance(replay, AttackStrategy)
    assert isinstance(forgery, AttackStrategy)
    assert isinstance(impersonation, AttackStrategy)
    assert replay.scenario == "replay"
    assert forgery.scenario == "forgery"
    assert impersonation.scenario == "impersonation"


def test_replay_attack_respects_bind_session_id() -> None:
    profile = get_protocol_profile("wallden_p1_educational")

    for role in ("direct_bob", "forwarded_charlie"):
        attack = ReplayAttack(
            role=role,
            message=1,
            original_session_id="session-1",
            target_session_id="session-2",
        )

        cfg_bound = WalldenP1Config(sequence_length=16, bind_session_id=True)
        res_bound = attack.run(profile, rng=np.random.default_rng(7), config=cfg_bound)
        assert isinstance(res_bound, AttackOutcome)
        assert res_bound.scenario == "replay"
        assert res_bound.accepted is False
        assert res_bound.mismatch_count == 0
        assert "bind_session_id=True" in res_bound.notes
        assert any(ev.action == "signature_rejected" for ev in res_bound.events)

        cfg_unbound = WalldenP1Config(sequence_length=16, bind_session_id=False)
        res_unbound = attack.run(profile, rng=np.random.default_rng(7), config=cfg_unbound)
        assert res_unbound.scenario == "replay"
        assert res_unbound.accepted is True
        assert res_unbound.mismatch_count == 0
        assert "bind_session_id=False" in res_unbound.notes
        assert any(ev.action == "signature_accepted" for ev in res_unbound.events)


def test_forgery_attack_modes_and_determinism() -> None:
    profile = get_protocol_profile("wallden_p1_educational")
    cfg = WalldenP1Config(sequence_length=32, s_a=0.1, s_v=0.25)

    ext_attack = ForgeryAttack(attacker_mode="external_guess", target_message=1)
    ext_a = ext_attack.run(profile, rng=np.random.default_rng(123), config=cfg)
    ext_b = ext_attack.run(profile, rng=np.random.default_rng(123), config=cfg)

    assert ext_a == ext_b
    assert ext_a.scenario == "forgery"
    assert ext_a.checked_positions == 32
    assert ext_a.threshold_used == 0.25
    assert ext_a.capabilities.attacker_role == "external_attacker_without_quantum_record"
    assert any(ev.action == "forged_signature_constructed" for ev in ext_a.events)

    bob_attack = ForgeryAttack(attacker_mode="malicious_bob", target_message=0)
    bob_a = bob_attack.run(profile, rng=np.random.default_rng(456), config=cfg)
    bob_b = bob_attack.run(profile, rng=np.random.default_rng(456), config=cfg)

    assert bob_a == bob_b
    assert bob_a.scenario == "forgery"
    assert bob_a.checked_positions == 32
    assert bob_a.threshold_used == 0.25
    assert bob_a.capabilities.attacker_role == "malicious_bob_using_symmetrized_record"
    assert any(
        ev.action == "forged_signature_constructed" and ev.detail.get("known_positions") == 32
        for ev in bob_a.events
    )

    partial_bob = ForgeryAttack(
        attacker_mode="malicious_bob",
        target_message=0,
        known_fraction=0.5,
    )
    partial_res = partial_bob.run(profile, rng=np.random.default_rng(456), config=cfg)
    assert any(
        ev.action == "forged_signature_constructed" and ev.detail.get("known_positions") == 16
        for ev in partial_res.events
    )

    with pytest.raises(Exception):
        ForgeryAttack(attacker_mode="malicious_bob", known_fraction=1.5)


def test_impersonation_attack_classical_gate_and_quantum_verification() -> None:
    profile = get_protocol_profile("wallden_p1_educational")
    cfg = WalldenP1Config(sequence_length=24, s_a=0.1, s_v=0.25)

    # Rejected at classical identity gate before quantum verification.
    no_auth = ImpersonationAttack(
        claimed_identity="alice",
        has_classical_auth=False,
        knows_signing_record=True,
    )
    res_no_auth = no_auth.run(profile, rng=np.random.default_rng(10), config=cfg)
    assert res_no_auth.scenario == "impersonation"
    assert res_no_auth.accepted is False
    assert res_no_auth.mismatch_count == 0
    assert res_no_auth.checked_positions == 0
    assert res_no_auth.threshold_used == 0.1
    assert any(ev.action == "identity_authentication_failed" for ev in res_no_auth.events)

    # Passes classical auth and possesses real signing record -> accepted.
    auth_with_secret = ImpersonationAttack(
        claimed_identity="bob",
        has_classical_auth=True,
        knows_signing_record=True,
    )
    res_with_secret = auth_with_secret.run(profile, rng=np.random.default_rng(10), config=cfg)
    assert res_with_secret.accepted is True
    assert res_with_secret.mismatch_count == 0
    assert res_with_secret.checked_positions == 24
    assert res_with_secret.threshold_used == 0.25
    assert any(ev.action == "identity_authentication_passed" for ev in res_with_secret.events)
    assert any(ev.action == "signature_accepted" for ev in res_with_secret.events)

    # Passes classical auth without signing record -> quantum-verified with random forged record.
    auth_no_secret = ImpersonationAttack(
        claimed_identity="alice",
        has_classical_auth=True,
        knows_signing_record=False,
    )
    res_no_secret = auth_no_secret.run(profile, rng=np.random.default_rng(99), config=cfg)
    assert res_no_secret.checked_positions == 24
    assert res_no_secret.threshold_used == 0.1
    assert any(ev.action == "identity_authentication_passed" for ev in res_no_secret.events)
    assert any(ev.action == "mismatch_counted" for ev in res_no_secret.events)


def test_invalid_attack_inputs_raise_value_error() -> None:
    with pytest.raises(ValueError):
        ForgeryAttack(attacker_mode="omniscient")  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        ForgeryAttack(target_message=2)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        ImpersonationAttack(claimed_identity="charlie")  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        ImpersonationAttack(has_classical_auth="yes")  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        ReplayAttack(role="charlie")  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        ReplayAttack(original_session_id=" ")

    with pytest.raises(ValueError):
        ReplayAttack().run(rng="not-an-rng")  # type: ignore[arg-type]


def _run_all_tests() -> None:
    test_fns: list[Any] = [
        test_attack_strategies_implement_protocol,
        test_replay_attack_respects_bind_session_id,
        test_forgery_attack_modes_and_determinism,
        test_impersonation_attack_classical_gate_and_quantum_verification,
        test_invalid_attack_inputs_raise_value_error,
    ]
    for fn in test_fns:
        fn()
    print(f"PASS: {len(test_fns)} attack tests passed.")


if __name__ == "__main__":
    _run_all_tests()
