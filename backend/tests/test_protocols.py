"""Unit and golden tests for qslab.protocols and wallden_p1_educational."""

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

from qslab.protocols import (
    DistributionRecord,
    ProtocolProfile,
    SignatureArtifact,
    WalldenP1Config,
    WalldenP1EducationalProfile,
    get_protocol_profile,
    list_protocol_profiles,
)
from qslab.quantum import ValidationError


def test_registry_and_profile_metadata() -> None:
    profiles = list_protocol_profiles()
    assert len(profiles) == 1
    assert profiles[0].profile_id == "wallden_p1_educational"

    profile = get_protocol_profile("wallden_p1_educational")
    assert isinstance(profile, ProtocolProfile)
    assert isinstance(profile, WalldenP1EducationalProfile)

    sec_model = profile.describe_security_model()
    assert sec_model.profile_id == "wallden_p1_educational"
    assert "NOT" in sec_model.security_statement
    assert len(sec_model.assumptions) > 0
    assert len(sec_model.excluded_effects) > 0

    with pytest.raises(ValidationError):
        get_protocol_profile("nonexistent_profile")


def test_honest_flow_accepts_both_recipients_with_zero_mismatches() -> None:
    profile = get_protocol_profile("wallden_p1_educational")
    rng = np.random.default_rng(42)
    cfg = WalldenP1Config(sequence_length=24, s_a=0.1, s_v=0.25, channel_noise=0.0)

    dist = profile.prepare_distribution(rng=rng, session_id="sess-honest", config=cfg)

    for msg in (0, 1):
        sig = profile.create_signature(dist, msg, session_id="sess-honest")
        bob_res = profile.verify_signature(
            dist, sig, role="direct_bob", expected_session_id="sess-honest"
        )
        charlie_res = profile.verify_signature(
            dist, sig, role="forwarded_charlie", expected_session_id="sess-honest"
        )

        assert bob_res.accepted is True
        assert bob_res.mismatch_count == 0
        assert bob_res.checked_positions == 24
        assert bob_res.mismatch_rate == 0.0
        assert bob_res.threshold_used == 0.1
        assert bob_res.role == "direct_bob"
        assert len(bob_res.events) >= 2

        assert charlie_res.accepted is True
        assert charlie_res.mismatch_count == 0
        assert charlie_res.checked_positions == 24
        assert charlie_res.mismatch_rate == 0.0
        assert charlie_res.threshold_used == 0.25
        assert charlie_res.role == "forwarded_charlie"
        assert len(charlie_res.events) >= 2


def test_tampered_signature_wrong_bits_rejected() -> None:
    profile = get_protocol_profile("wallden_p1_educational")
    rng = np.random.default_rng(7)
    cfg = WalldenP1Config(sequence_length=64, s_a=0.1, s_v=0.25, channel_noise=0.0)
    dist = profile.prepare_distribution(rng=rng, session_id="sess-tamper", config=cfg)

    sig = profile.create_signature(dist, 0, session_id="sess-tamper")
    # Flip every bit in the claimed signature while preserving bases;
    # ~50% of positions share a basis with the recipient, so mismatch_rate ~ 0.5 > s_v.
    flipped_seq = tuple((basis, 1 - bit) for basis, bit in sig.sequence)
    tampered = SignatureArtifact(
        profile_id=sig.profile_id,
        message=sig.message,
        session_id=sig.session_id,
        sequence=flipped_seq,
        events=sig.events,
    )

    bob_res = profile.verify_signature(
        dist, tampered, role="direct_bob", expected_session_id="sess-tamper"
    )
    charlie_res = profile.verify_signature(
        dist, tampered, role="forwarded_charlie", expected_session_id="sess-tamper"
    )

    assert bob_res.accepted is False
    assert bob_res.mismatch_rate >= 0.25
    assert charlie_res.accepted is False
    assert charlie_res.mismatch_rate >= 0.25


def _make_controlled_distribution(
    *,
    sequence_length: int,
    s_a: float,
    s_v: float,
    bob_mismatches: int,
    charlie_mismatches: int,
) -> tuple[DistributionRecord, SignatureArtifact]:
    """Construct a deterministic distribution with exact same-basis mismatch counts."""
    cfg = WalldenP1Config(sequence_length=sequence_length, s_a=s_a, s_v=s_v)
    alice_seq = tuple(("Z", 0) for _ in range(sequence_length))
    bob_seq = tuple(("Z", 1) if i < bob_mismatches else ("Z", 0) for i in range(sequence_length))
    charlie_seq = tuple(
        ("Z", 1) if i < charlie_mismatches else ("Z", 0) for i in range(sequence_length)
    )
    dist = DistributionRecord(
        profile_id="wallden_p1_educational",
        session_id="sess-boundary",
        sequence_length=sequence_length,
        config=cfg,
        alice_secrets={0: alice_seq, 1: alice_seq},
        bob_records={0: bob_seq, 1: bob_seq},
        charlie_records={0: charlie_seq, 1: charlie_seq},
        events=(),
    )
    sig = SignatureArtifact(
        profile_id="wallden_p1_educational",
        message=0,
        session_id="sess-boundary",
        sequence=alice_seq,
        events=(),
    )
    return dist, sig


def test_threshold_strict_less_than_boundaries() -> None:
    profile = get_protocol_profile("wallden_p1_educational")
    # L = 20 => s_a = 0.1 corresponds to 2/20, s_v = 0.25 corresponds to 5/20.
    for mismatches, expected_bob, expected_charlie in [
        (1, True, True),  # 0.05 < 0.10 and < 0.25
        (2, False, True),  # 0.10 == s_a (strict < rejects Bob), < 0.25
        (3, False, True),  # 0.15 > s_a, < 0.25
        (4, False, True),  # 0.20 < 0.25
        (5, False, False),  # 0.25 == s_v (strict < rejects Charlie)
        (6, False, False),  # 0.30 > s_v
    ]:
        dist, sig = _make_controlled_distribution(
            sequence_length=20,
            s_a=0.1,
            s_v=0.25,
            bob_mismatches=mismatches,
            charlie_mismatches=mismatches,
        )
        bob_res = profile.verify_signature(dist, sig, role="direct_bob")
        charlie_res = profile.verify_signature(dist, sig, role="forwarded_charlie")

        assert bob_res.mismatch_count == mismatches
        assert bob_res.accepted is expected_bob
        assert charlie_res.mismatch_count == mismatches
        assert charlie_res.accepted is expected_charlie


def test_session_id_binding_toggle() -> None:
    profile = get_protocol_profile("wallden_p1_educational")

    cfg_bound = WalldenP1Config(sequence_length=16, bind_session_id=True)
    dist_bound = profile.prepare_distribution(
        rng=np.random.default_rng(11), session_id="sess-1", config=cfg_bound
    )
    sig_bound = profile.create_signature(dist_bound, 1, session_id="sess-1")

    res_rejected = profile.verify_signature(
        dist_bound, sig_bound, role="direct_bob", expected_session_id="sess-2"
    )
    assert res_rejected.accepted is False
    assert "Session ID mismatch" in res_rejected.reason

    cfg_unbound = WalldenP1Config(sequence_length=16, bind_session_id=False)
    dist_unbound = profile.prepare_distribution(
        rng=np.random.default_rng(11), session_id="sess-1", config=cfg_unbound
    )
    sig_unbound = profile.create_signature(dist_unbound, 1, session_id="sess-1")

    res_allowed = profile.verify_signature(
        dist_unbound, sig_unbound, role="direct_bob", expected_session_id="sess-2"
    )
    assert res_allowed.accepted is True


def test_invalid_configurations_and_inputs_fail_loudly() -> None:
    with pytest.raises(ValidationError):
        WalldenP1Config(sequence_length=15)  # odd
    with pytest.raises(ValidationError):
        WalldenP1Config(sequence_length=2)  # below 4
    with pytest.raises(ValidationError):
        WalldenP1Config(sequence_length=514)  # above 512
    with pytest.raises(ValidationError):
        WalldenP1Config(s_a=0.25, s_v=0.25)  # s_a >= s_v
    with pytest.raises(ValidationError):
        WalldenP1Config(s_a=0.3, s_v=0.2)  # s_a > s_v
    with pytest.raises(ValidationError):
        WalldenP1Config(s_a=0.0, s_v=0.25)  # s_a <= 0
    with pytest.raises(ValidationError):
        WalldenP1Config(s_a=0.1, s_v=0.5)  # s_v >= 0.5
    with pytest.raises(ValidationError):
        WalldenP1Config(channel_noise=-0.01)
    with pytest.raises(ValidationError):
        WalldenP1Config(channel_noise=0.51)

    profile = get_protocol_profile("wallden_p1_educational")
    dist = profile.prepare_distribution(rng=np.random.default_rng(3), session_id="s")
    with pytest.raises(ValidationError):
        profile.create_signature(dist, 2, session_id="s")
    with pytest.raises(ValidationError):
        profile.create_signature(dist, True, session_id="s")  # type: ignore[arg-type]

    sig = profile.create_signature(dist, 0, session_id="s")
    with pytest.raises(ValidationError):
        profile.verify_signature(dist, sig, role="eve")  # type: ignore[arg-type]


def test_deterministic_reproducibility_with_fixed_seed() -> None:
    profile = get_protocol_profile("wallden_p1_educational")
    cfg = WalldenP1Config(sequence_length=32, s_a=0.1, s_v=0.25, channel_noise=0.15)

    dist_a = profile.prepare_distribution(
        rng=np.random.default_rng(12345), session_id="repro", config=cfg
    )
    dist_b = profile.prepare_distribution(
        rng=np.random.default_rng(12345), session_id="repro", config=cfg
    )

    assert dist_a.alice_secrets == dist_b.alice_secrets
    assert dist_a.bob_records == dist_b.bob_records
    assert dist_a.charlie_records == dist_b.charlie_records

    sig_a = profile.create_signature(dist_a, 1, session_id="repro")
    sig_b = profile.create_signature(dist_b, 1, session_id="repro")
    assert sig_a.sequence == sig_b.sequence

    res_a = profile.verify_signature(dist_a, sig_a, role="forwarded_charlie")
    res_b = profile.verify_signature(dist_b, sig_b, role="forwarded_charlie")
    assert res_a == res_b


def _run_all_tests() -> None:
    test_fns: list[Any] = [
        test_registry_and_profile_metadata,
        test_honest_flow_accepts_both_recipients_with_zero_mismatches,
        test_tampered_signature_wrong_bits_rejected,
        test_threshold_strict_less_than_boundaries,
        test_session_id_binding_toggle,
        test_invalid_configurations_and_inputs_fail_loudly,
        test_deterministic_reproducibility_with_fixed_seed,
    ]
    for fn in test_fns:
        fn()
    print(f"PASS: {len(test_fns)} protocol tests passed.")


if __name__ == "__main__":
    _run_all_tests()
