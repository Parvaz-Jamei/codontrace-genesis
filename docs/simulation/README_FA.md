# Simulation Atlas — layered scientific panel (now in English)

This React page has been added to the "Layer Atlas" menu; the direct path is also `/simulation.html?run=RUN_ID`. The same main controls of the panel remain. Play on this page is **image replay**, not a start or resume of the engine; use the experiment-run card to control the worker.

## Capabilities

- Select a real run and a seed; the cache and the API response are not mixed across seeds.
- Single-slice and stack views, a history depth of 1 to 8 recorded generations, layer spacing, zoom, and a timeline.
- play/pause, forward/back, speed from 0.5 to 8 frames per second, loop, and follow newest, with a refresh every five seconds.
- A living agent, a ring and a plus mark for a recorded birth, a cross for a recorded death, a parent–child line, and a two-parent birth link; events come only from the engine's real metadata.
- An inspector with ID, coordinates, ATP, and genome digest. Color is based on the digest, not on a host/parasite claim. Colors can repeat; the ID and the digest are the reference for identification.
- Statistics for population/births/deaths/two-parent births; an unrecorded value is "—". A two-parent birth is not the same as every mating attempt.
- SVG output of the current frame, and a ZIP of at most 16 recorded images near the selection, together with a manifest of the exported generations and the glyph cap. No intermediate generation is created.
- A selectable glyph cap of 200 to 2000 per layer; the population statistics are complete. Agents in one cell are not moved; real overlap is preserved and can cover some symbols.
- Help text, distinct shapes, focus, and keyboard control. These are not a claim of full WCAG certification.

## Recording during an experiment run

Before run_ticks, add the following in **the same worker of each seed**:

```python
from pathlib import Path
from codontrace.visualization import SimulationRecorder

# run_directory must be the card root itself, or the root of its output.
recorder = SimulationRecorder(Path(run_directory), every=1).attach(engine)
result = engine.run_ticks()
recorder.finalize()  # an incomplete final gap is recorded even when every>1.
```

The engine's existing observer is used; the core engine, the RNG, and fitness do not change. `_tick_results[-1]` is used only to read the last outcome, and that contract was checked in the connection test. every>1 reduces how much is stored; births and deaths between recorded frames are accumulated. When every>1, call `recorder.finalize()` at the end so that an incomplete final gap is also recorded with the real counters; it does not create an intermediate generation, and it does not write again onto an existing frame.

Data path:

```text
RUN_DIRECTORY/simulation/seed_7/frame_000000000000.json
RUN_DIRECTORY/simulation/seed_7/frame_000000000001.json
```

A frame is published atomically before it is declared ready; a competing writer is not allowed to overwrite. For different arms of one seed, create an independent card or directory. Files that already exist are not rewritten. The console framework cannot, from the outside, force every dedicated script to record position; the team must attach the recorder at the place where that script builds the engine. A report that is only statistical is not enough to build a spatial scene.

A real digital example with three seeds:

```bash
python examples/simulation_observatory.py --output simulation_runs/run_atlas --generations 24 --population 16
python -m codontrace.console --host 127.0.0.1 --port 8765
```

In the panel, open the run `run_atlas`. This example is output of the **real digital engine**, not a physical experiment and not a handmade display dataset. The population may go extinct; a real zero is shown. The recording arrangement does not make the result positive.

## Converting a stored run

```bash
python -m codontrace.visualization --input core_result.json --output simulation_runs/run_imported
```

The input must be a complete Genesis result, with run and with ticks/generation_result/population/world_after. A summary-only report is not accepted. The input is at most 64 MiB; for large runs, use the live recorder. This CLI converts data; it does not rerun the experiment. Repeat a failed conversion with a fresh output; previous files are not overwritten.

## API and safety

GET `/api/runs/RUN_ID/simulation?seed=7&cursor=0&limit=8`, with the operator API token, as in the previous service. cursor is the index of the recorded frame, not the generation number. Each request is at most 32 frames, each file is 8 MiB, and the files together are 16 MiB; each frame has at most 20,000 recorded agents. If the population is larger, this version of the recorder is not suitable for that run, and chunking must be added. If a page hits the size cap, the client fetches the selected frame on its own. The index of each seed is at most 100,000 frames, and each session is at most 256 seeds. Streams must not have different engine run_id values.

Accepting a non-finite file, a contradictory counter, a symlink outside the card, a wrong seed, or invalid coordinates is forbidden. In the archive, pausing or stopping the engine does not block reading of frames. The token stays in session memory. Access to this API is readonly; it does not run firmware or arbitrary code on the board.

## Limits of meaning

Positions are recorded at the generation boundary; motion inside a generation is not reconstructed. The vertical depth of the layers is an encoding of time, not a physical z coordinate. The death cross is placed on the last recorded position; if an agent was born and died between two frames and its position was not recorded, the death counter exists, but we do not invent a fake location marker. The links are parentage / two-parent birth; this patch does not draw every edge of the causal graph, or capsule exchange, without an independent record.

For a graphical test in a real browser: widths 390, 768, and 1440; paused/stop; a generation with no agent; two seeds with the same agent ID; an API error and a rapid seed change; the SVG image and the ZIP; a cap of 2000 glyphs per layer; keyboard entry and agent selection. Chromium did not run in the build environment; the real DOM and API, and independent SVG rendering, were checked, but browser pixel/layout confirmation is not claimed.

## V3 fixes and the LLM tool

Before every asynchronous import, sequence output takes a snapshot that is separate from the frames and from the scope. If the user changes the seed in the middle of an export, the file stays that of the initial seed; the manifest records, in addition to the generation, the tick, engine_run_id, and the population counter. A repeated export click is blocked until the export finishes. The dedicated Atlas token takes priority over the general console token, and the run list is read again after that token changes.

The readonly tool `simulation_inspect` has been added to the list of LLM tools; it has the simple parameters `run_id`, `seed`, `cursor`, `limit`. It reads only the scope of the selected run; the output is a table of the real counters and a population–generation chart, together with provenance. `cursor` is the frame index, and `limit` is at most 32. The archive is readable in pause/stop as well. This tool issues no board command and no worker command. Unknowns are not turned into zero.

For extinction, generation is still the replay clock; the activity tick of the agents may stay constant. Absence of a population array does not mean "population zero," and the input is rejected. The initial snapshot does not draw historical birth links as a new event. Invalid lineage and a duplicate identifier, a death marker on a living agent, a counter lower than the markers, and a non-canonical seed directory are not accepted.

The recorder must be attached and finalized on the thread that runs the engine; a recorder lock does not mean that the engine itself has become thread-safe. Concurrent reading of published files from the API is allowed. For a different restart or arm, use a fresh directory; previous history is not rewritten.
