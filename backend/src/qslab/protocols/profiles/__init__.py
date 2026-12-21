"""Registry and implementations of QDS protocol profiles."""

from __future__ import annotations

from qslab.protocols.base import ProtocolProfile, ProtocolProfileInfo
from qslab.protocols.profiles.wallden_p1_educational import PROFILE_ID as WALLDEN_P1_PROFILE_ID
from qslab.protocols.profiles.wallden_p1_educational import (
    WalldenP1Config,
    WalldenP1EducationalProfile,
)
from qslab.quantum import ValidationError

_PROFILE_FACTORIES: dict[str, type[WalldenP1EducationalProfile]] = {
    WALLDEN_P1_PROFILE_ID: WalldenP1EducationalProfile,
}


def get_protocol_profile(profile_id: str) -> ProtocolProfile:
    """Instantiate a registered ``ProtocolProfile`` by ``profile_id``."""
    factory = _PROFILE_FACTORIES.get(profile_id)
    if factory is None:
        available = ", ".join(sorted(_PROFILE_FACTORIES))
        raise ValidationError(
            f"Unknown protocol profile {profile_id!r}; available profiles: {available}."
        )
    return factory()


def list_protocol_profiles() -> tuple[ProtocolProfileInfo, ...]:
    """Return metadata for all registered QDS protocol profiles."""
    return tuple(factory().info for factory in _PROFILE_FACTORIES.values())


__all__ = [
    "WALLDEN_P1_PROFILE_ID",
    "WalldenP1Config",
    "WalldenP1EducationalProfile",
    "get_protocol_profile",
    "list_protocol_profiles",
]
