"""Refuse JR5 sealed seeds 0-149 in JR5 and queue paths; warn in other tools."""

from __future__ import annotations

from collections.abc import Iterable

from codontrace.errors import ConfigurationError

__all__ = [
    "JR5_LOW_SEALED_LAST",
    "JR5_LOW_SEALED_START",
    "jr5_low_sealed_overlap",
    "refuse_jr5_low_sealed_seeds",
    "warn_jr5_low_sealed_overlap",
]

JR5_LOW_SEALED_START = 0
JR5_LOW_SEALED_LAST = 149


def _as_seed(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigurationError(f"seed {value!r} is not an int.")
    return value


def jr5_low_sealed_overlap(seeds: Iterable[object]) -> list[int]:
    """The seeds in ``seeds`` that lie in the sealed JR5 range 0-149, in order.

    A non-int seed (including ``float`` and numpy integer types that are not
    ``int``) is refused, so a later caller cannot skip the range by accident.
    """

    found: list[int] = []
    for raw in seeds:
        s = _as_seed(raw)
        if JR5_LOW_SEALED_START <= s <= JR5_LOW_SEALED_LAST:
            found.append(s)
    return found


def refuse_jr5_low_sealed_seeds(seeds: Iterable[object], *, context: str) -> None:
    """Raise unless no seed lies in 0-149. Used on JR5 and queue paths."""

    bad = jr5_low_sealed_overlap(seeds)
    if bad:
        shown = bad[:8]
        more = f" (and {len(bad) - 8} more)" if len(bad) > 8 else ""
        raise ConfigurationError(
            f"{context}: seeds {shown}{more} lie in the sealed JR5 range {JR5_LOW_SEALED_START}-{JR5_LOW_SEALED_LAST}."
        )


def warn_jr5_low_sealed_overlap(seeds: Iterable[object]) -> str | None:
    """A warning line if ``seeds`` intersects 0-149, otherwise None.

    Whether this restriction is mandatory for a non-JR5 benchmark is an
    owner decision. Callers that are not JR5 or queue paths should print
    the warning; they must not be silent.
    """

    bad = jr5_low_sealed_overlap(seeds)
    if not bad:
        return None
    return (
        f"warning: seed range intersects the sealed JR5 range "
        f"{JR5_LOW_SEALED_START}-{JR5_LOW_SEALED_LAST} (for example {bad[0]}). "
        "Use --seed-start 40001, which lies outside every sealed range and registered block."
    )
