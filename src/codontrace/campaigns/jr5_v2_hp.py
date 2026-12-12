"""JR5 v2 host-parasite runs: the parasite schedule, the cells and the per-run record.

The engine's contact on ``LifeLoopEcologyArm`` pairs parasites onto hosts
round-robin, which is not the registered schedule, so the v2 runs boot the
host population with no engine parasite (the avirulent arm) and apply the
registered schedule here, after the host step and the census (PREREG_V2
gaps 3, 4, 6, 7 and 8):

- k = 1 contact round per generation with P = N parasites; the contact
  lottery is ``RNGManager(seed, "jr5-contact").fork("g<g>/r0")``, the same
  draws in every arm: P draws with replacement over the living hosts sorted
  by id, parasite i of the ordered pool drawing host i;
- exact window matching and the one-seat rule (a host is infected at most
  once per generation; a later matching parasite on a seated host does not
  infect);
- an infected host is killed iff ``u < s`` with ``u`` from
  ``RNGManager(seed, "jr5-kill").fork("g<g>/h<host id>")``, s = 1 (high) or
  0.25 (low); a kill debits all remaining runtime ATP with reason
  ``jr5_kill``, booked in the world ledger while the host is present;
- passage: ``fixed`` resets the pool to the founder pool (P copies of the
  modal founder window), ``copassaged`` draws P windows from the infecting
  parasites (from the current pool if none infected), each mutated with
  probability 0.25 by one bit flip; ``frozen_replay`` contacts with the pool
  the copassaged run of the same seed, N and virulence used in that
  generation, read from its contact archive; ``heat_killed`` keeps the
  founder pool and the same draws and never infects; ``uniform_tax`` kills
  each lottery-selected host with probability s whatever its window, with
  no parasite and no passage.

The passage stream is ``RNGManager(seed, "jr5-passage").fork("g<g>")``,
shared by both virulence levels, so low and high differ only in s. Order
per generation: host step and census thinning (with migration after the
census when on), contact, removal of ATP <= 0, passage, census. Selection
is hard: the census may fall below N and a census of 0 ends the run as
extinct at that generation (gap 7).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from codontrace.errors import ConfigurationError
from codontrace.genesis.canonical import canonical_digest
from codontrace.rng import RNGManager

__all__ = [
    "CONTACT_NAMESPACE",
    "FOUNDER_WINDOW",
    "HP_RUN_SCHEMA",
    "KILL_PROBABILITY",
    "PARASITE_MUTATION",
    "PASSAGE_NAMESPACE",
    "HPCell",
    "PoolSchedule",
    "birth_rank_sign",
    "confirmatory_cells",
    "contact_round",
    "e2_cells",
    "passage",
    "run_hp",
    "to_v2_e2_run",
    "v2_design",
]

HP_RUN_SCHEMA = "jr5_v2_hp_run_v1"
CONTACT_NAMESPACE = "jr5-contact"
PASSAGE_NAMESPACE = "jr5-passage"
FOUNDER_WINDOW = "000000"
PARASITE_MUTATION = 0.25
KILL_PROBABILITY: Mapping[str, float] = {"low": 0.25, "high": 1.0}
UNIPARENTAL_SHARE = 0.2
HOST_NS = (200, 50)

PARASITES = ("none", "heat_killed", "fixed", "copassaged", "frozen_replay", "uniform_tax")
MATINGS = ("mixed_invasion", "obligate_outcross", "obligate_self")


@dataclass(frozen=True)
class HPCell:
    """One confirmatory cell: experiment and its levels, at one host N.

    ``parasite`` is one of ``PARASITES`` and ``virulence`` is ``low``,
    ``high`` or None (``none`` and ``heat_killed`` only). ``levels`` is the
    cell mapping the verdict keys on (the registered level names).
    """

    experiment: str
    mating: str
    parasite: str
    virulence: str | None
    host_n: int
    sex_ratio: float = 0.5
    host_mutation: float = 0.0
    recombination_off: bool = False
    migration: bool = False
    levels: tuple[tuple[str, str | float], ...] = ()

    def __post_init__(self) -> None:
        if self.mating not in MATINGS:
            raise ConfigurationError(f"unknown mating arm {self.mating!r}.")
        if self.parasite not in PARASITES:
            raise ConfigurationError(f"unknown parasite arm {self.parasite!r}.")
        needs_v = self.parasite not in ("none", "heat_killed")
        if needs_v != (self.virulence in KILL_PROBABILITY):
            raise ConfigurationError(f"parasite arm {self.parasite!r} and virulence {self.virulence!r} disagree.")
        if self.host_n not in HOST_NS:
            raise ConfigurationError(f"host N {self.host_n} is not registered.")

    @property
    def key(self) -> str:
        """Stable cell id: experiment, levels and N (a path segment, unique over the grid)."""

        parts = [self.experiment] + [f"{k}={v}" for k, v in self.levels] + [f"n={self.host_n}"]
        return "__".join(parts).replace("/", "-")

    @property
    def kill_probability(self) -> float | None:
        return None if self.virulence is None else KILL_PROBABILITY[self.virulence]

    @property
    def uniparental(self) -> bool:
        return self.mating == "mixed_invasion"

    @property
    def replay_source(self) -> HPCell | None:
        """The copassaged cell a frozen-replay cell reads its contact pools from."""

        if self.parasite != "frozen_replay":
            return None
        name = f"copassaged_{self.virulence}"
        return replace(
            self, parasite="copassaged", levels=tuple((k, name if k == "parasite" else v) for k, v in self.levels)
        )


def _arm(parasite_arm: str) -> tuple[str, str | None]:
    if parasite_arm in ("none", "heat_killed"):
        return parasite_arm, None
    base, _, virulence = parasite_arm.rpartition("_")
    return base, virulence


def e2_cells(host_n: int) -> list[HPCell]:
    """The 8 E2 parasite arms on the mixed-invasion host (gap 6), at one N."""

    out = []
    for name in (
        "none",
        "heat_killed",
        "fixed_low",
        "fixed_high",
        "copassaged_low",
        "copassaged_high",
        "frozen_replay_low",
        "frozen_replay_high",
    ):
        base, v = _arm(name)
        out.append(
            HPCell("e2", "mixed_invasion", base, v, host_n, levels=(("mating", "mixed_invasion"), ("parasite", name)))
        )
    return out


def confirmatory_cells() -> list[HPCell]:
    """Every confirmatory cell (60 cells, 3600 runs at 60 seeds), copassaged before frozen replay.

    E2 (8 arms), E5 (outcross/self x fixed/copassaged x low/high), mutation
    load (3 rates x 2 matings, no parasite), uniform tax, recombination off
    and migration on (low/high each, mixed-invasion host; recombination off
    and migration on carry the copassaged arm at that virulence, the
    treatment arm of E2, as recorded in PREREG_V2 section 6), and sex ratio
    0.25 (fixed_high and copassaged_high). Each at N = 200 and 50.
    """

    cells: list[HPCell] = []
    for n in HOST_NS:
        cells += e2_cells(n)
        for mating in ("obligate_outcross", "obligate_self"):
            for base in ("fixed", "copassaged"):
                for v in ("low", "high"):
                    cells.append(
                        HPCell(
                            "e5", mating, base, v, n, levels=(("mating", mating), ("parasite", base), ("virulence", v))
                        )
                    )
        for mu in (0.0, 0.01, 0.05):
            for mating in ("obligate_outcross", "obligate_self"):
                cells.append(
                    HPCell(
                        "mutation_load",
                        mating,
                        "none",
                        None,
                        n,
                        host_mutation=mu,
                        levels=(("mutation", mu), ("mating", mating)),
                    )
                )
        for v in ("low", "high"):
            cells.append(HPCell("uniform_tax", "mixed_invasion", "uniform_tax", v, n, levels=(("virulence", v),)))
            cells.append(
                HPCell(
                    "recombination_off",
                    "mixed_invasion",
                    "copassaged",
                    v,
                    n,
                    recombination_off=True,
                    levels=(("virulence", v),),
                )
            )
            cells.append(
                HPCell("migration_on", "mixed_invasion", "copassaged", v, n, migration=True, levels=(("virulence", v),))
            )
        for name in ("fixed_high", "copassaged_high"):
            base, vir = _arm(name)
            cells.append(
                HPCell("sex_ratio_0.25", "mixed_invasion", base, vir, n, sex_ratio=0.25, levels=(("parasite", name),))
            )
    keys = [c.key for c in cells]
    if len(set(keys)) != len(keys):
        raise ConfigurationError("confirmatory cell keys collide.")
    return sorted(cells, key=lambda c: (c.parasite == "frozen_replay", keys.index(c.key)))


def v2_design(host_n: int, *, migration: bool = False) -> Any:
    """The v2 population design at ``host_n``: the v2 pilot design, world side ceil(sqrt(7 N)), M = 1 if migration."""

    from codontrace.campaigns.jr5_realised_w_pilot import V2_PILOT_POPULATION_DESIGN

    base = V2_PILOT_POPULATION_DESIGN
    if base is None:
        raise ConfigurationError("the v2 population design is not available.")
    side = math.isqrt(max(3, 1 + base.brood_size) * host_n - 1) + 1
    design = base if side == base.world_size else replace(base, world_size=side, label=f"{base.label}-n{host_n}")
    if migration:
        design = replace(design, migrants_per_generation=1, label=f"{design.label}-migration")
    return design


# ------------------------------------------------------------- the schedule


def _flip(window: str, rng: Any) -> str:
    pos = rng.randrange(0, len(window))
    return window[:pos] + ("1" if window[pos] == "0" else "0") + window[pos + 1 :]


def contact_round(
    seed: int,
    generation: int,
    host_ids: Sequence[str],
    host_windows: Mapping[str, str],
    pool: Sequence[str],
    *,
    infect: bool,
    match: bool = True,
) -> tuple[list[str], list[str]]:
    """One contact round. Return (seated host ids in seating order, infecting parasite windows).

    ``host_ids`` are sorted here; parasite i of ``pool`` draws one host with
    replacement. With ``match`` a parasite infects only an exact window match
    (uniform tax passes ``match=False``: every drawn host is selected). A
    host takes at most one seat per generation. ``infect`` False (heat
    killed) consumes the same draws and seats nobody.
    """

    hosts = sorted(host_ids)
    if not hosts or not pool:
        return [], []
    rng = RNGManager(seed=seed, namespace=CONTACT_NAMESPACE).fork(f"g{generation}/r0")
    seated: list[str] = []
    taken: set[str] = set()
    infecting: list[str] = []
    for window in pool:
        host = hosts[rng.randrange(0, len(hosts))]
        if not infect or host in taken:
            continue
        if match and host_windows[host] != window:
            continue
        taken.add(host)
        seated.append(host)
        infecting.append(window)
    return seated, infecting


def kill_draw(seed: int, generation: int, host_id: str) -> float:
    if "/" in host_id:
        raise ConfigurationError("host ids may not contain '/' (they name an RNG fork).")
    from codontrace.genesis.closed_loop_hp_arm01 import JR5_KILL_NAMESPACE

    return float(RNGManager(seed=seed, namespace=JR5_KILL_NAMESPACE).fork(f"g{generation}/h{host_id}").random())


def passage(seed: int, generation: int, pool: Sequence[str], infecting: Sequence[str], size: int) -> list[str]:
    """Copassaged passage: P windows drawn from the infecting parasites (else the pool), each mutated w.p. 0.25."""

    rng = RNGManager(seed=seed, namespace=PASSAGE_NAMESPACE).fork(f"g{generation}")
    source = list(infecting) if infecting else list(pool)
    out = []
    for _ in range(size):
        window = source[rng.randrange(0, len(source))]
        if rng.random() < PARASITE_MUTATION:
            window = _flip(window, rng)
        out.append(window)
    return out


@dataclass(frozen=True)
class PoolSchedule:
    """The contact pools of one copassaged run, one string of P windows per generation 1..g_last.

    ``extinct_at`` is the source run's extinction generation or None. The
    digest addresses the pools and the extinction generation.
    """

    host_n: int
    pools: tuple[str, ...]
    extinct_at: int | None

    @property
    def digest(self) -> str:
        return canonical_digest(
            {"host_n": self.host_n, "pools": list(self.pools), "extinct_at": self.extinct_at},
            prefix="jr5_v2_contact_archive",
        )

    def pool(self, generation: int) -> list[str]:
        raw = self.pools[generation - 1]
        width = len(FOUNDER_WINDOW)
        return [raw[i : i + width] for i in range(0, len(raw), width)]

    def to_record(self) -> dict[str, Any]:
        return {"host_n": self.host_n, "pools": list(self.pools), "extinct_at": self.extinct_at, "digest": self.digest}

    @classmethod
    def from_record(cls, data: Mapping[str, Any]) -> PoolSchedule:
        out = cls(
            int(data["host_n"]),
            tuple(str(p) for p in data["pools"]),
            None if data.get("extinct_at") is None else int(data["extinct_at"]),
        )
        if out.digest != data.get("digest"):
            raise ConfigurationError("contact archive digest does not match its content; the replay refuses.")
        return out


def birth_rank_sign(per_mother: Mapping[str, int], asexual_ids: set[str], start_ids: set[str]) -> int | None:
    """Sign of (births per uniparental mother - births per other mother) over the mothers alive at the step start.

    None when either class had no living member at the step start.
    """

    asex = [i for i in start_ids if i in asexual_ids]
    other = [i for i in start_ids if i not in asexual_ids]
    if not asex or not other:
        return None
    a = sum(per_mother.get(i, 0) for i in asex) / len(asex)
    b = sum(per_mother.get(i, 0) for i in other) / len(other)
    return (a > b) - (a < b)


# ------------------------------------------------------------------ one run


def _kill(arm: Any, host: Any, generation: int) -> None:
    from codontrace.genesis.closed_loop_hp_arm01 import JR5_KILL_REASON

    remaining = host.atp_state.runtime_available
    if remaining > 0.0:
        host.atp_state.debit_runtime(
            remaining, tick=generation, organism_id=host.id, codon="000", action=JR5_KILL_REASON, reason=JR5_KILL_REASON
        )
    if host.atp_state.runtime_available != 0.0:
        raise ConfigurationError(f"invariant kill_debit broke: killed host {host.id} kept ATP.")


def run_hp(
    cell: HPCell,
    seed: int,
    horizon: int,
    *,
    mode: str,
    spec: Any = None,
    source: PoolSchedule | None = None,
    signs: bool = False,
    on_generation: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    """Run one population of ``cell`` for ``horizon`` generations and return its run record.

    ``mode`` is the boot guard of jr5_realised_w_pilot (``v2_run`` inside a
    v2 run scope; ``smoke`` on unreserved seeds for tests). A frozen-replay
    cell needs ``source``, the archive of its copassaged run; a source that
    died out before H gives a record with ``replay_source_extinct_at`` and
    no run. ``signs`` adds the per-generation birth-rank signs (horizon
    probes). Invariants fail fast: a killed host keeps no ATP and leaves the
    census, the world ledger closes within the registered residual, and the
    census never exceeds N.
    """

    from codontrace.campaigns import jr5_realised_w_pilot as rw
    from codontrace.campaigns.jr5_v2 import AUXILIARY_CHECK_KEYS, frozen_founder_pool
    from codontrace.genesis.atp import organism_atp_accounts
    from codontrace.genesis.closed_loop_hp_arm01 import _window

    if spec is None:
        spec = rw.v2_realised_w_pilot_spec(rw.load_realised_w_pilot_spec())
    if not 1 <= int(horizon) <= 200:
        raise ConfigurationError("the horizon must lie in [1, 200].")
    record: dict[str, Any] = {
        "schema": HP_RUN_SCHEMA,
        "experiment": cell.experiment,
        "cell": {k: v for k, v in cell.levels},
        "cell_key": cell.key,
        "host_n": cell.host_n,
        "seed": int(seed),
        "horizon": int(horizon),
        "replay_source_extinct_at": None,
        "contact_archive_digest": None,
    }
    if cell.parasite == "frozen_replay":
        if source is None or source.host_n != cell.host_n:
            raise ConfigurationError("a frozen replay needs the archive of its copassaged run.")
        record["contact_archive_digest"] = source.digest
        if source.extinct_at is not None and source.extinct_at <= horizon:
            # gap 8: excluded with the source generation, counted toward the cap; nothing is run.
            record.update(_empty_outcome(), replay_source_extinct_at=source.extinct_at)
            return _seal(record)
        if len(source.pools) < horizon:
            raise ConfigurationError("the contact archive is shorter than the horizon; the replay refuses.")
    spec = replace(spec, sex_ratio=float(cell.sex_ratio))
    design = v2_design(cell.host_n, migration=cell.migration)
    arm = rw.build_population(
        spec,
        design,
        int(seed),
        cell.host_n,
        mode=mode,
        host_mating="obligate_self" if cell.mating == "obligate_self" else "obligate_outcross",
        uniparental=cell.uniparental,
        host_mutation=cell.host_mutation,
        recombination_prob=0.0 if cell.recombination_off else None,
    )
    founders = arm.runner.population.organisms
    pool_frozen = frozen_founder_pool(founders) if design.migrants_per_generation else None
    founder_pool = [FOUNDER_WINDOW] * cell.host_n
    pool: list[str] = list(founder_pool) if cell.parasite != "none" else []
    archive: list[str] = []
    s = cell.kill_probability
    totals = {"contacts": 0, "infections": 0, "kills": 0, "immigrants": 0, "a1": 0, "a2": 0, "a3": 0}
    sign_series: list[int | None] = []
    rows: list[dict[str, Any]] = []
    residual_max = 0.0
    last = (0, len(founders), _uni_freq(founders))
    extinct_at: int | None = None
    prev_census = len(founders)
    per_capita_last: float | None = None
    for g in range(1, int(horizon) + 1):
        start = {o.id for o in arm.runner.population.organisms}
        asexual = {o.id for o in arm.runner.population.organisms if o.asexual_lineage}
        per_mother: dict[str, int] = {}
        step = rw._discrete_step(
            arm,
            g,
            cell.host_n,
            int(seed),
            endowment_atp=design.birth_atp if design.census_reendowment else None,
            design=design,
            pool=pool_frozen,
            per_mother_out=per_mother,
        )
        if step["parents_survived"] != 0:
            raise ConfigurationError(f"invariant host_replacement broke at generation {g}: a parent survived.")
        # A1-A3 (PREREG_V2 section 3) are E1 checks; in the H runs they are
        # counted and reported, never a stop (kills change who bears).
        for k, name in zip(("a1", "a2", "a3"), AUXILIARY_CHECK_KEYS, strict=True):
            totals[k] += int(step.get(name, 0))
        totals["immigrants"] += int(step.get("immigrants", 0))
        if signs:
            sign_series.append(birth_rank_sign(per_mother, asexual, start))
        per_capita_last = (step["births"] / prev_census) if prev_census else None
        hosts = list(arm.runner.population.organisms)
        killed: set[str] = set()
        if cell.parasite != "none" and hosts:
            contact_pool = source.pool(g) if cell.parasite == "frozen_replay" and source is not None else pool
            if cell.parasite == "copassaged":
                archive.append("".join(contact_pool))
            windows = {o.id: _window(o) for o in hosts}
            seated, infecting = contact_round(
                int(seed),
                g,
                list(windows),
                windows,
                contact_pool,
                infect=cell.parasite != "heat_killed",
                match=cell.parasite != "uniform_tax",
            )
            totals["contacts"] += len(contact_pool)
            totals["infections"] += len(seated)
            by_id = {o.id: o for o in hosts}
            for hid in seated:
                if s is not None and kill_draw(int(seed), g, hid) < s:
                    _kill(arm, by_id[hid], g)
                    killed.add(hid)
            totals["kills"] += len(killed)
            ledger = arm.runner.atp_ledger
            if killed and ledger is not None:
                ledger.sync_accounts(
                    organism_atp_accounts(arm.runner.population.organisms), tick=int(arm.runner.population.generation)
                )
            survivors = tuple(
                o for o in arm.runner.population.organisms if o.id not in killed and o.atp_state.runtime_available > 0.0
            )
            arm.runner.population = replace(arm.runner.population, organisms=survivors)
            if cell.parasite == "copassaged":
                pool = passage(int(seed), g, contact_pool, infecting, cell.host_n)
            elif cell.parasite == "fixed":
                pool = list(founder_pool)
        elif cell.parasite == "copassaged":
            archive.append("".join(pool))
        living = arm.runner.population.organisms
        residual = abs(float(rw._ledger_residual(arm)))
        residual_max = max(residual_max, residual)
        if residual > spec.max_ledger_residual:
            raise ConfigurationError(f"invariant ledger_closes broke at generation {g}: residual {residual}.")
        if len(living) > cell.host_n:
            raise ConfigurationError(f"invariant census_at_most_n broke at generation {g}.")
        if killed & {o.id for o in living}:
            raise ConfigurationError(f"invariant killed_leave_census broke at generation {g}.")
        rows.append({"g": g, "census": len(living), "kills": len(killed), "births": step["births"]})
        if on_generation is not None:
            on_generation(g)
        if not living:
            extinct_at = g
            break
        last = (g, len(living), _uni_freq(living))
        prev_census = len(living)
    record.update(_empty_outcome())
    record["extinct"] = extinct_at is not None
    record["extinction_generation"] = extinct_at
    if extinct_at is not None:
        record["last_census_generation"], record["last_census_size"], record["last_census_frequency"] = last
    else:
        living = arm.runner.population.organisms
        record["terminal_census"] = len(living)
        record["terminal_uniparental_frequency"] = _uni_freq(living)
        if cell.experiment == "mutation_load":
            record["log_terminal_fitness"] = (
                math.log(per_capita_last) if per_capita_last is not None and per_capita_last > 0 else None
            )
    record["totals"] = totals
    record["ledger_residual_max"] = residual_max
    record["journal_digest"] = canonical_digest({"rows": rows}, prefix="jr5_v2_hp_journal")
    if signs:
        record["signs"] = sign_series
    if cell.parasite == "copassaged":
        sched = PoolSchedule(cell.host_n, tuple(archive), extinct_at)
        record["contact_archive_digest"] = sched.digest
        record["contact_archive"] = sched.to_record()
    return _seal(record)


def _uni_freq(organisms: Sequence[Any]) -> float:
    return (sum(1 for o in organisms if o.asexual_lineage) / len(organisms)) if organisms else 0.0


def _empty_outcome() -> dict[str, Any]:
    return {
        "extinct": None,
        "extinction_generation": None,
        "last_census_generation": None,
        "last_census_size": None,
        "last_census_frequency": None,
        "terminal_census": None,
        "terminal_uniparental_frequency": None,
        "log_terminal_fitness": None,
    }


def _seal(record: dict[str, Any]) -> dict[str, Any]:
    body = {k: v for k, v in record.items() if k != "sha256"}
    record["sha256"] = canonical_digest(body, prefix="jr5_v2_hp_run").split(":", 1)[-1]
    return record


def verify_record(record: Mapping[str, Any]) -> None:
    """Refuse a run record whose sha256 does not address its content or whose schema is unknown."""

    if record.get("schema") != HP_RUN_SCHEMA:
        raise ConfigurationError("run record has the wrong schema.")
    body = {k: v for k, v in record.items() if k != "sha256"}
    if canonical_digest(body, prefix="jr5_v2_hp_run").split(":", 1)[-1] != record.get("sha256"):
        raise ConfigurationError("run record sha256 does not address its content.")


def to_v2_e2_run(record: Mapping[str, Any]) -> Any:
    """The final-rule E2 input (claimgate jr5_v2_e2.V2E2Run) of one run record."""

    from codontrace.claimgate.jr5_v2_e2 import V2E2Run

    verify_record(record)
    if record["replay_source_extinct_at"] is not None:
        return V2E2Run(int(record["seed"]), None, replay_source_extinct_at=int(record["replay_source_extinct_at"]))
    if record["extinct"]:
        return V2E2Run(
            int(record["seed"]),
            None,
            int(record["extinction_generation"]),
            int(record["last_census_generation"]),
            int(record["last_census_size"]),
            float(record["last_census_frequency"]),
        )
    return V2E2Run(int(record["seed"]), float(record["terminal_uniparental_frequency"]))
