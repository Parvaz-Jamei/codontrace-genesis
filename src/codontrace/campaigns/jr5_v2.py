"""JR5 preregistration v2 (draft): seed reservation, founder, boot and run-time checks, host migration.

Everything here is default off for v1. ``docs/prereg/jr5/PREREG_V2.md`` is the
text; ``docs/prereg/jr5/jr5_prereg_v2_constants.json`` holds the same values
as data, and a test pins the constants below to both.

- Seeds: the whole block 14000-14999 is reserved for v2. Every JR5 engine boot
  path refuses it (``refuse_v2_reserved_seed``) until a reviewed v2 runner and
  the v2 lock exist; no v2 seed runs before then.
- Founder: ``V2_FOUNDER_PROGRAM`` is homozygous over the coding prefix, and
  ``check_founder_homozygous_prefixes`` is the v2 boot check (every founder
  homozygous over codon pairs (0, 1) and (2, 3), one prefix across founders,
  COPY_SELF among the executed tokens).
- Record: a v2 design boots only after ``verify_v2_record`` has re-hashed every
  file of ``PREREG_V2.record.json`` from disk and found the pinned digest.
- Run-time checks A1-A3 of PREREG_V2 section 3 (``auxiliary_check_counts``).
- Host migration of the migration-on arm (``apply_host_migration``): after the
  census and before contact, M immigrants per generation from the frozen
  founder pool, with their ATP booked from ``source:jr5_migration``.

This module imports no other JR5 runner module, so the runner can import it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from codontrace.errors import ConfigurationError

# ------------------------------------------------------------------ seeds

V2_RESERVED_SEED_RANGE: tuple[int, int] = (14000, 14999)
V2_SEED_BLOCKS: dict[str, tuple[int, int]] = {
    "confirmatory": (14001, 14060),
    "e1_calibration": (14101, 14180),
    "realised_w_pilot": (14201, 14240),
    "horizon_pilot": (14901, 14930),
}


def in_v2_reserved_range(seed: object) -> bool:
    """True for an integer seed inside 14000-14999 (bool is not a seed)."""

    if isinstance(seed, bool) or not isinstance(seed, int):
        return False
    first, last = V2_RESERVED_SEED_RANGE
    return first <= seed <= last


def refuse_v2_reserved_seed(seed: object, what: str = "seed") -> None:
    """Refuse any seed of the v2 block; no v2 seed runs before the v2 lock and a reviewed v2 runner."""

    if in_v2_reserved_range(seed):
        first, last = V2_RESERVED_SEED_RANGE
        raise ConfigurationError(
            f"{what} {seed} lies in the PREREG v2 reserved block {first}-{last}; no v2 seed runs before the "
            "v2 lock and a reviewed v2 runner exist."
        )


# ---------------------------------------------------------------- founder

V2_FOUNDER_PROGRAM = "111111000000000"
CODON_WIDTH = 3
# ticks_per_generation = 2 and the cursor starts at token 0, so a discrete
# census life executes tokens 0 and 1 (codon pair 0) only.
EXECUTED_TOKENS = 2
COPY_SELF = "COPY_SELF"


def _action_name(token: Any) -> str:
    return str(token.action).rsplit(".", 1)[-1]


def executed_actions(organism: Any, executed: int = EXECUTED_TOKENS) -> list[str]:
    """Action names of the tokens a discrete-census life executes."""

    return [_action_name(t) for t in organism.compiled_brain.tokens[:executed]]


def check_founder_homozygous_prefixes(
    founders: Sequence[Any], prefix_bits: int, codon_width: int = CODON_WIDTH, executed: int = EXECUTED_TOKENS
) -> None:
    """v2 boot check: homozygous coding prefix, one prefix across founders, COPY_SELF executed.

    The homologs are the even and odd codons (split_diploid_homologs). The
    coding prefix is every codon pair wholly inside the first ``prefix_bits``
    bits: pairs (0, 1) and (2, 3) of the 15-bit program. Raise
    ConfigurationError on the first founder that breaks a condition.
    """

    from codontrace.genesis.birth import split_diploid_homologs

    if prefix_bits < 2 * codon_width or prefix_bits % codon_width:
        raise ConfigurationError("the coding prefix must hold at least one whole codon pair.")
    if not founders:
        raise ConfigurationError("the v2 boot check needs founders.")
    width = ((prefix_bits // codon_width) // 2) * codon_width
    prefixes: set[str] = set()
    for org in founders:
        bits = org.genome.to_compact()
        if len(bits) < prefix_bits:
            raise ConfigurationError(f"founder {org.id} is shorter than the coding prefix.")
        even, odd = split_diploid_homologs(bits[:prefix_bits], codon_width)
        if even[:width] != odd[:width]:
            raise ConfigurationError(f"founder {org.id} is heterozygous in its coding prefix (EC-3).")
        prefixes.add(bits[:prefix_bits])
        if COPY_SELF not in executed_actions(org, executed):
            raise ConfigurationError(f"founder {org.id} executes no COPY_SELF in its {executed} tokens.")
    if len(prefixes) != 1:
        raise ConfigurationError("founders differ in their coding prefix.")


# ----------------------------------------------------------------- record

V2_RECORD_RELPATH = "docs/prereg/jr5/PREREG_V2.record.json"


def verify_v2_record(root: str | Path) -> str:
    """Re-hash every file the v2 record lists; return the digest, refuse unless it is the pinned one.

    The pin lives in ``jr5_v2_pin`` (not hashed by the record, so the record
    can hash this module). A missing file, a changed file or another digest
    refuses.
    """

    from codontrace.campaigns.jr5_v2_pin import V2_RECORD_DIGEST
    from codontrace.preregistration import PreregistrationRecord
    from codontrace.preregistration.manifest import hash_plan

    base = Path(root)
    try:
        record = PreregistrationRecord.from_json((base / V2_RECORD_RELPATH).read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        raise ConfigurationError(f"the PREREG v2 record is not readable under {base}.") from exc
    if record.manifest.digest != V2_RECORD_DIGEST:
        raise ConfigurationError("the PREREG v2 record does not carry the pinned digest.")
    fresh = hash_plan([p for p, _ in record.manifest.files], root=base, title=record.manifest.title)
    if fresh.files != record.manifest.files or fresh.digest != V2_RECORD_DIGEST:
        changed = sorted(p for (p, h), (_, h2) in zip(record.manifest.files, fresh.files, strict=True) if h != h2)
        raise ConfigurationError(f"a file of the PREREG v2 record changed since it was hashed: {changed}.")
    return fresh.digest


# ------------------------------------------------------- run-time checks

MALE = "male"
HERMAPHRODITE = "hermaphrodite"
ASEXUAL = "asexual"


def auxiliary_check_counts(
    *,
    start_types: Mapping[str, str],
    births_per_mother: Mapping[str, int],
    recruit_types: Mapping[str, str],
    recruit_actions: Mapping[str, Sequence[str]],
    brood_size: int,
) -> dict[str, int]:
    """Violation counts of the E1 auxiliary checks of PREREG_V2 section 3 for one discrete step.

    ``start_types``: mating type of every organism alive when the step began
    (``asexual``, ``hermaphrodite`` or ``male``). ``births_per_mother``: the
    step's offspring counted by bearer (lineage ``parent_id``).
    ``recruit_types`` and ``recruit_actions``: type and executed actions of
    every recruit the census kept. Each count must be 0:

    - A1 ``a1_fertile_recruit_without_copy_self``: a non-male recruit that does
      not execute COPY_SELF (a sterile segregant at the executed pair);
    - A2 ``a2_mother_off_brood``: a mother that bore other than exactly b, plus
      any bearer that is a male or was not alive at the start;
    - A3 ``a3_unpaired_eligible``: an eligible organism that bore nothing.
      Eligible: every asexual organism, and every hermaphrodite when at least
      one male was alive at the start (global search, no mate cap, so any
      hermaphrodite can pair with any male). Pairing success is exactly 1.
    """

    a1 = sum(1 for oid, kind in recruit_types.items() if kind != MALE and COPY_SELF not in recruit_actions.get(oid, ()))
    a2 = sum(1 for oid, n in births_per_mother.items() if n != brood_size or start_types.get(oid, MALE) == MALE)
    males = any(kind == MALE for kind in start_types.values())
    eligible = {oid for oid, kind in start_types.items() if kind == ASEXUAL or (males and kind == HERMAPHRODITE)}
    a3 = len(eligible - births_per_mother.keys())
    return {
        "a1_fertile_recruit_without_copy_self": a1,
        "a2_mother_off_brood": a2,
        "a3_unpaired_eligible": a3,
    }


AUXILIARY_CHECK_KEYS = ("a1_fertile_recruit_without_copy_self", "a2_mother_off_brood", "a3_unpaired_eligible")


# --------------------------------------------------------------- migration

MIGRATION_NAMESPACE = "jr5-migration"
MIGRATION_SOURCE = "source:jr5_migration"
MIGRATION_ROW_KIND = "migration"
MIGRATION_ID = "m{generation}-{index}"


PoolMember = tuple[str, bool, tuple[int, int]]


def frozen_founder_pool(founders: Sequence[Any]) -> tuple[PoolMember, ...]:
    """The migrant source: (genome bits, asexual flag, position) of every founder as booted, in founder order.

    Frozen at boot, so immigrants carry the registered founder genome and the
    registered founder class mix and never the evolved population's.
    """

    return tuple(
        (str(o.genome.to_compact()), bool(o.asexual_lineage), (int(o.position[0]), int(o.position[1])))
        for o in founders
    )


def apply_host_migration(
    arm: Any,
    pool: Sequence[PoolMember],
    migrants: int,
    seed: int,
    generation: int,
    *,
    birth_atp: float,
) -> list[dict[str, Any]]:
    """Add ``migrants`` host immigrants after the census; return one journal row per immigrant.

    Immigrant k of generation g is pool member ``RNGManager(seed,
    "jr5-migration").fork("g<g>/i<k>").randrange(len(pool))`` (uniform, with
    replacement), a new organism ``m<g>-<k>`` with that genome and asexual
    flag, runtime ATP ``birth_atp`` opened in the world ledger from
    ``source:jr5_migration``, the host role, and the position of its pool
    member. An extinct population (census 0) receives no
    immigrant, so extinction stays absorbing. ``migrants`` 0 is a no-op.
    """

    from codontrace.genesis.atp import organism_atp_accounts
    from codontrace.genesis.host_parasite_life_plugin import ROLE_PRIMARY, hp_life_config, silence_outcross_locus
    from codontrace.genesis.mating_types import draw_mating_type
    from codontrace.genesis.organism import GenesisOrganism
    from codontrace.rng import RNGManager

    if isinstance(migrants, bool) or not isinstance(migrants, int) or migrants < 0:
        raise ConfigurationError("migrants per generation must be a non-negative integer.")
    if migrants == 0:
        return []
    if not pool:
        raise ConfigurationError("host migration needs a frozen founder pool.")
    runner = arm.runner
    organisms = tuple(runner.population.organisms)
    if not organisms:
        return []
    life = hp_life_config(runner.configs.closed_loop_hp_life)
    sexual = runner.configs.effective_sexual_config
    roles = life.role_map()
    taken = {o.id for o in organisms} | {r.organism_id for r in runner.population.lineage}
    tick = int(runner.population.generation)
    stream = RNGManager(seed=seed).fork(MIGRATION_NAMESPACE)
    rows: list[dict[str, Any]] = []
    added: list[Any] = []
    for k in range(migrants):
        index = stream.fork(f"g{generation}/i{k}").randrange(len(pool))
        bits, asexual, position = pool[index]
        oid = MIGRATION_ID.format(generation=generation, index=k)
        if oid in taken or oid in roles:
            raise ConfigurationError(f"immigrant id {oid} is already in use.")
        org = GenesisOrganism.from_bits(oid, bits, initial_runtime_atp=float(birth_atp), position=position)
        silence_outcross_locus(org, life)
        org = replace(org, asexual_lineage=asexual)
        if not asexual and sexual.mating_types_enabled:
            # Sex fixed once at founding from the run's mating seed and the id,
            # the registered rule for founders (sex_fixed_for_life).
            org.mating_type = draw_mating_type(runner.population.mating_seed, oid, sexual)
        roles[oid] = ROLE_PRIMARY
        added.append(org)
        rows.append(
            {
                "kind": MIGRATION_ROW_KIND,
                "generation": generation,
                "immigrant": oid,
                "pool_index": index,
                "asexual": asexual,
                "runtime_atp": float(birth_atp),
                "source": MIGRATION_SOURCE,
            }
        )
    life = replace(life, role_by_id=tuple(sorted(roles.items())))
    runner.configs = replace(runner.configs, closed_loop_hp_life=life)
    if isinstance(getattr(arm, "roles", None), dict):
        arm.roles.update({o.id: ROLE_PRIMARY for o in added})
    # Each immigrant gets a lineage record born now, as a recruit has, so the
    # max-age death of the discrete model removes it at the next step like
    # every other member; without one its birth tick is unknown and the
    # max-age rule never applies to it.
    from codontrace.genesis.population import LineageRecord

    population = runner.population
    births = tuple(
        LineageRecord(
            organism_id=o.id,
            parent_id=None,
            generation=int(population.generation),
            genome_digest=o.genome.digest(),
            mutation_count=0,
            birth_tick=int(population.tick),
            death_tick=None,
            reproduction_event_id=None,
        )
        for o in added
    )
    runner.population = replace(population, organisms=(*organisms, *added), lineage=(*population.lineage, *births))
    ledger = runner.atp_ledger
    if ledger is not None:
        mirrors = ledger.sync_accounts(
            organism_atp_accounts(runner.population.organisms), tick=tick, open_from=MIGRATION_SOURCE
        )
        ledger.check(mirrors)
    return rows
