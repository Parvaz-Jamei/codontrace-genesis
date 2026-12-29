# Public API reference

This page lists the main user-facing classes, functions, and command-line
entry points. Signatures are taken from the source in `src/codontrace/`.
Worked examples are in [`docs/api.md`](api.md). The integration policy that
keeps scientific evidence APIs under `codontrace.genesis` is in
[`docs/public_api_integration.md`](public_api_integration.md).

## Beginner API (`codontrace`)

### `World2D`

```python
World2D(width: int, height: int, ...)
World2D.from_ascii(ascii_map: str, *, allow_custom_cells: bool = False) -> World2D
```

`from_ascii` builds a world from text rows. Built-in symbols are `.` (empty),
`#` (wall), `*` or `F` (resource), and `A` (agent start). Unknown symbols
raise an error unless `allow_custom_cells=True`, in which case they are kept
as custom cell markers.

### `WhiteBoxAgent`

```python
WhiteBoxAgent.from_world(
    world: World2D,
    genome: str | list[str] | tuple[str, ...] | SemanticGenome,
    *,
    initial_atp: float = 5.0,
    agent_id: str = "agent-1",
    position: Position | None = None,
    codon_table: CodonTable | None = None,
    action_registry: ActionRegistry | None = None,
    action_runtime_config: ActionRuntimeConfig | None = None,
) -> WhiteBoxAgent

WhiteBoxAgent.run_trial(world: World2D, *, steps: int, explain: bool = False) -> RunResult
```

`run_trial` runs one agent for a fixed number of steps and returns a
`RunResult`. With `explain=True` the result carries an explanation.

### `Experiment.quick`

```python
Experiment.quick(
    *,
    world_ascii: str | None = None,
    width: int = 10,
    height: int = 10,
    agent_count: int = 1,
    seed: int | None = None,
    profiles: tuple[AgentProfile, ...] = (),
    steps: int = 10,
    genome_strategy: GenomeStrategy = "uniform_random",
    placement_strategy: PlacementStrategy = "uniform_random",
) -> SimulationResult
```

Runs a world, agents, and a simulation in one call. It returns a
`SimulationResult` and performs no printing or file I/O.

## Multi-agent runs (`codontrace`)

```python
AgentFactory.create_many(
    *,
    world: World2D,
    config: InitializationConfig,
    codon_table: CodonTable | None = None,
    action_registry: ActionRegistry | None = None,
) -> tuple[WhiteBoxAgent, ...]

InitializationConfig(
    count: int,
    seed: int | None = None,
    genome_strategy: GenomeStrategy = "uniform_random",
    placement_strategy: PlacementStrategy = "uniform_random",
    genome_length: int = 6,
    initial_atp: float = 5.0,
    profiles: tuple[AgentProfile, ...] = (),
    ...
)

AgentProfile(
    name: str,
    count: int | None = None,
    weight: float = 1.0,
    genome_length: int = 6,
    initial_atp: float = 5.0,
    preferred_codons: tuple[str, ...] = (),
    ...
)

Simulation.run(
    *,
    world: World2D,
    agents: tuple[WhiteBoxAgent, ...],
    config: SimulationConfig,
    atp_ledger: WorldATPLedger | None = None,
) -> SimulationResult

SimulationConfig(
    steps: int,
    scheduler: SchedulerName | SchedulerProtocol = "sequential",
    collision_policy: CollisionPolicy = "block",
    trace_mode: TraceMode = "combined",
    seed: int | None = None,
    allow_agent_on_wall: bool = False,
)
```

`SimulationResult` is a library object with a `trace_digest` and
`to_dict()` / `from_dict()` conversion. It performs no file I/O.

## Research engine (`codontrace.genesis`)

```python
GenesisRuntimeProfile.life_loop_world(
    *,
    seed: int = 1,
    tick_count: int = 16,
    population: int = 6,
    offspring_placement: OffspringPlacementPolicy = OffspringPlacementPolicy.ADJACENT_FREE,
    reproduction_mode: ReproductionMode | str = ReproductionMode.ASEXUAL,
    environment: EnvironmentConfig | None = None,
    two_fold_cost_sex: bool = False,
    diploid_meiosis: bool = False,
    same_length_only: bool = False,
    materials: MaterialsConfig | None = None,
) -> GenesisExperimentSpec

GenesisEngine.from_spec(spec: GenesisExperimentSpec, ...) -> GenesisEngine
GenesisEngine.run_ticks(ticks: int | None = None) -> GenesisRunResult
```

`life_loop_world` is an explicit research preset. Optional mechanisms
(sexual recombination, environment regimes, materials) stay off unless
requested. `GenesisRunResult.digest()` returns the run digest.

## ClaimGate (`codontrace.claimgate`)

```python
audit_bundle(bundle: Mapping[str, Any] | ClaimgateBundle) -> ClaimAuditReport
```

Grades a `claimgate_bundle_v1` deterministically. `ClaimAuditReport` carries
`achieved_level`, `public_name`, `missing_for_next`, `warnings`, `digest`,
and `schema_version`.

Adapters that build bundles from committed artifacts live under
`codontrace.claimgate.adapters`, for example
`codontrace.claimgate.adapters.codontrace.bundle_from_hard_experiment_01`.

## Provenance export (`codontrace.provenance`)

```python
build_rocrate_metadata(
    source: CampaignProvenanceRecord | ClaimgateBundle | Mapping[str, Any],
    *,
    name: str | None = None,
    description: str = "Deterministic simulation campaign provenance crate.",
    run_id: str = "campaign-run",
    timestamp: str | None = None,
    report: ClaimAuditReport | None = None,
    extra_artifact_paths: Sequence[Path] = (),
) -> dict[str, Any]

write_rocrate_metadata(output_dir: Path, source, ...) -> Path
validate_rocrate_metadata(payload: Mapping[str, Any]) -> None
rocrate_digest(payload: Mapping[str, Any]) -> str
```

`build_rocrate_metadata` returns a deterministic RO-Crate 1.1 JSON-LD
document with W3C PROV-DM nodes. The document is flattened: every entity,
including each `additionalProperty` `PropertyValue`, is a top-level object in
`@graph` with its own `@id`, and the root dataset refers to those
`PropertyValue` entities by `{"@id": ...}`. `write_rocrate_metadata` writes
`ro-crate-metadata.json` into `output_dir` atomically.

## Command-line entry points

| Command | Purpose |
|---|---|
| `python -m codontrace.claimgate audit <bundle> [--export-jsonld PATH]` | Audit a `claimgate_bundle_v1` file; optionally write RO-Crate 1.1 metadata. |
| `python -m codontrace.claimgate verify-he <campaign> --experiment {he01,he02} [--exact-sensitivity]` | Replay paired HE01 lock or HE02 statistics from a campaign. |
| `python -m codontrace.claimgate challenge-he01 <campaign>` | Run deterministic HE01 measurement probes. |
| `python -m codontrace.console [--host HOST] [--port PORT] [--open]` | Serve the local console (default `0.0.0.0:8765`). |
| `python -m codontrace.lab {preview,run,check} <input> [--out OUT]` | Portable experiment plans and full replay. |
| `python -m codontrace.preregistration hash <record> <files...> [--root ROOT] [--title TITLE]` | Write a record for the plan files. |
| `python -m codontrace.preregistration stamp <record> [--tsa TSA] [--ca-file CA_FILE] [--untrusted UNTRUSTED] [--allow-network]` | Add an RFC 3161 time-stamp to a record. |
| `python -m codontrace.preregistration check <record> --run-started-at TIME [--root ROOT] [--require-signature]` | Verify the plan is unchanged and stamped before a run start. |
| `python -m codontrace.swarm {probe,replay,mqtt,serve} ...` | Swarm probe, journal replay, MQTT bridge, and server. |
| `python -m codontrace.visualization --input INPUT --output OUTPUT` | Convert exported Genesis core-result JSON to recorded visualization frames. |

Run any command with `--help` for its full option list.
