import { CloudProviderSettings, CloudModelOptions, useCloudProviders } from "./cloud-providers";
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from "react";
import * as Accordion from "@radix-ui/react-accordion";
import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { ChevronDown, MoreHorizontal, Pin, Archive, Trash2, ArrowUp, Square } from "lucide-react";
import { t } from "@/lib/genesis/copy";
import { ENGINE_COMMIT, ENGINE_IDENTITY, GATE_FILES, MODELS, PRESETS } from "@/lib/genesis/catalog";
import { pauseJob, removeJob, restartJob, startJob, stopJob } from "@/lib/genesis/clock";
import { artifactZip, getRunProgress, seedSlots, suiteZip, useBench, type RunInput } from "@/lib/genesis/store";
import { fetchRelease, pullRelease } from "@/lib/genesis/host";
import { authorizedFetch } from "@/lib/genesis/api-access";
import type { Job, JobStatus, PresetId, ReleaseReport } from "@/lib/genesis/types";
import { cn } from "@/lib/cn";
import { ScientificOutput, ScientificToolPicker } from "./scientific-output";
import "katex/dist/katex.min.css";
import { SCIENCE_API } from "@/lib/genesis/scientific-tools";
import { runActionAvailable } from "@/lib/genesis/run-actions";

type CampaignRow = {
  experiment_id: string;
  backend: string;
  status: string;
  run_enabled: boolean;
  gap: string;
  pilot_command?: string;
  launch_params?: Record<string, unknown>;
};

function CampaignReadiness() {
  const lang = useBench((state) => state.settings.lang);
  const [rows, setRows] = useState<CampaignRow[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [launching, setLaunching] = useState<string[]>([]);
  const launchLocks = useRef(new Set<string>());
  const [launchErrors, setLaunchErrors] = useState<Record<string, string>>({});
  const launch = async (row: CampaignRow) => {
    if (!row.run_enabled || !row.launch_params || launchLocks.current.has(row.experiment_id)) return;
    launchLocks.current.add(row.experiment_id);
    setLaunching(ids => [...ids, row.experiment_id]);
    setLaunchErrors(errors => ({...errors, [row.experiment_id]: ""}));
    try {
      const response = await authorizedFetch(SCIENCE_API.launch, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(row.launch_params)});
      const result = await response.json();
      if (!response.ok || !result.ok) throw new Error(result.error ?? `HTTP ${response.status}`);
      await useBench.getState().syncServerRuns();
      if (result.runId) useBench.getState().selectJob(result.runId);
    } catch (error) { setLaunchErrors(errors => ({...errors, [row.experiment_id]: String(error)})); } finally {
      launchLocks.current.delete(row.experiment_id);
      setLaunching(ids => ids.filter(id => id !== row.experiment_id));
    }
  };
  useEffect(() => {
    let alive = true;
    fetch("/api/campaign/readiness")
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error("unavailable"))))
      .then((body: { experiments?: CampaignRow[] }) => {
        if (alive) setRows(body.experiments ?? []);
      })
      .catch(() => {
        if (alive) setFailed(true);
      });
    return () => {
      alive = false;
    };
  }, []);
  return (
    <Accordion.Root type="single" collapsible className="rounded-2xl bg-white/5">
      <Accordion.Item value="readiness" className="overflow-hidden">
        <Accordion.Header className="flex">
          <Accordion.Trigger className="flex flex-1 items-center justify-between px-3 py-3 text-sm text-fg outline-none group">
            <span>{lang === "fa" ? "آمادگی T01–T12 (Campaign Readiness)" : "T01–T12 Readiness"}</span>
            <ChevronDown className="h-4 w-4 text-subtle transition-transform duration-200 group-data-[state=open]:rotate-180" />
          </Accordion.Trigger>
        </Accordion.Header>
        <Accordion.Content className="overflow-hidden data-[state=closed]:animate-accordion-up data-[state=open]:animate-accordion-down">
          <div className="px-3 pb-3">
            <p className="mb-2 text-xs text-subtle">
              {lang === "fa"
                ? "حکم هر آزمایش مال خودش است. پرچم قدیمیِ دفتر، کارت این آزمایش نیست. دکمهٔ اجرا تا آماده شدن همان آزمایش بسته می‌ماند."
                : "Each experiment keeps its own verdict. The old ledger flag is not this card. Run stays off until that experiment is ready."}
            </p>
            {failed ? (
              <p className="text-xs text-muted">{lang === "fa" ? "فهرست آمادگی در دسترس نیست." : "Readiness list is unavailable."}</p>
            ) : rows === null ? (
              <p className="text-xs text-muted">{lang === "fa" ? "در حال خواندن…" : "Reading…"}</p>
            ) : (
              <div className="max-h-64 overflow-auto">
                {rows.map((row) => (
                  <div key={row.experiment_id} className="flex min-w-0 flex-wrap items-center gap-2 border-t border-white/5 py-2 text-xs">
                    <span className="font-mono text-fg">{row.experiment_id}</span>
                    <span className="text-muted">{row.backend}</span>
                    <span className={cn(row.run_enabled ? "text-emerald-400" : "text-muted")}>{row.status}</span>
                    <button
                      type="button"
                      disabled={!row.run_enabled || !row.launch_params || launching.includes(row.experiment_id)}
                      onClick={() => void launch(row)}
                      className="ms-auto min-h-9 rounded-lg px-2 text-muted disabled:cursor-not-allowed disabled:opacity-40"
                      title={row.gap}
                    >
                      {launching.includes(row.experiment_id) ? "…" : lang === "fa" ? "اجرا" : "Run"}
                    </button>
                    {launchErrors[row.experiment_id] ? <p role="alert" className="w-full text-xs text-red-400">{launchErrors[row.experiment_id]}</p> : null}
                  </div>
                ))}
              </div>
            )}
          </div>
        </Accordion.Content>
      </Accordion.Item>
    </Accordion.Root>
  );
}

export function JobsView() {
  const lang = useBench((state) => state.settings.lang);
  const jobs = useBench((state) => state.jobs);
  const selected = useBench((state) => state.selectedJobId);
  const selectJob = useBench((state) => state.selectJob);
  const openThread = useBench((state) => state.openThread);
  const loadEngineCheck = useBench((state) => state.loadEngineCheck);
  const createRun = useBench((state) => state.createRun);
  const text = t(lang);
  const [openIds, setOpenIds] = useState<string[]>([]);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<"all" | "run" | "done" | "pause" | "stop">("all");
  const [sort, setSort] = useState<"new" | "old" | "status" | "name">("new");
  const counts = {
    all: jobs.length,
    run: jobs.filter((job) => job.status === "running" || job.status === "queued").length,
    done: jobs.filter((job) => job.status === "archived").length,
    pause: jobs.filter((job) => job.status === "paused").length,
    stop: jobs.filter((job) => job.status === "stopped" || job.status === "failed").length,
  };
  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = jobs.filter((job) => {
      const blob = `${job.title} ${job.id} ${job.seeds.join(" ")}`.toLowerCase();
      if (q && !blob.includes(q)) return false;
      if (filter === "run") return job.status === "running" || job.status === "queued";
      if (filter === "done") return job.status === "archived";
      if (filter === "pause") return job.status === "paused";
      if (filter === "stop") return job.status === "stopped" || job.status === "failed";
      return true;
    });
    const rank = (job: Job) => (job.status === "running" ? 0 : job.status === "paused" ? 1 : 2);
    return filtered.sort((a, b) => {
      if (sort === "old") return a.createdAt - b.createdAt;
      if (sort === "name") return a.title.localeCompare(b.title);
      if (sort === "status") return rank(a) - rank(b) || b.createdAt - a.createdAt;
      return b.createdAt - a.createdAt;
    });
  }, [jobs, query, filter, sort]);

  if (jobs.length === 0) {
    return (
      <section className="grid h-full place-items-center bg-bg/80 px-6">
        <div className="w-full max-w-xl text-center">
          <h2 className="text-3xl font-medium tracking-tight sm:text-4xl">{text.emptyTitle}</h2>
          <p className="mx-auto mt-3 max-w-md text-muted">{text.emptyBody}</p>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            <button
              className="min-h-11 rounded-full border border-line px-4 text-sm hover:bg-surface"
              onClick={() => {
                const id = createRun(smokeInput());
                if (id) startJob(id);
              }}
            >
              {text.startSmoke}
            </button>
            <button className="min-h-11 rounded-full border border-line px-4 text-sm hover:bg-surface" onClick={loadEngineCheck}>
              {text.showCheck}
            </button>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="h-full overflow-auto bg-bg px-4 py-6 sm:px-6 sm:py-8">
      <div className="mx-auto flex w-full max-w-3xl min-w-0 flex-col gap-2">
        <div className="flex min-w-0 flex-col gap-2 rounded-2xl bg-white/5 p-2 sm:p-3">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={text.searchRuns}
            className="min-h-11 w-full min-w-0 rounded-lg bg-white/5 px-3 text-sm outline-none placeholder:text-subtle focus:bg-white/10"
          />
          <div className="flex flex-wrap gap-1">
            {(
              [
                ["all", text.filterAll, counts.all],
                ["run", text.filterRun, counts.run],
                ["done", text.filterDone, counts.done],
                ["pause", text.filterPause, counts.pause],
                ["stop", text.filterStop, counts.stop],
              ] as const
            ).map(([id, label, count]) => (
              <button
                key={id}
                className={cn(
                  "min-h-11 rounded-full px-3 text-sm",
                  filter === id ? "bg-white/10 text-fg" : "text-muted hover:bg-white/10",
                )}
                aria-pressed={filter === id}
                onClick={() => setFilter(id)}
              >
                {label} {count}
              </button>
            ))}
          </div>
          <div className="flex min-w-0 flex-wrap items-center gap-1">
            <label className="inline-flex min-h-11 max-w-full min-w-0 items-center gap-2 text-sm text-muted">
              <span className="shrink-0">{text.sort}</span>
              <select
                value={sort}
                onChange={(event) => setSort(event.target.value as typeof sort)}
                className="min-h-11 min-w-0 max-w-full rounded-lg border border-white/10 appearance-none bg-[#181a20] px-3 py-2 pe-8 text-sm text-fg outline-none bg-[url('data:image/svg+xml;charset=US-ASCII,%3Csvg%20width%3D%2224%22%20height%3D%2224%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3Cpath%20d%3D%22M7%2010L12%2015L17%2010%22%20stroke%3D%22%23a1a1aa%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%2F%3E%3C%2Fsvg%3E')] bg-[position:right_0.5rem_center] rtl:bg-[position:left_0.5rem_center] bg-no-repeat bg-[length:1.25em_1.25em] transition-colors hover:border-white/20 focus:border-blue-500/50 focus:ring-2 focus:ring-blue-500/20 [color-scheme:dark]"
              >
                <option value="new" className="bg-[#181a20] text-fg">{text.sortNew}</option>
                <option value="old" className="bg-[#181a20] text-fg">{text.sortOld}</option>
                <option value="status" className="bg-[#181a20] text-fg">{text.sortStatus}</option>
                <option value="name" className="bg-[#181a20] text-fg">{text.sortName}</option>
              </select>
            </label>
            <button
              className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10"
              onClick={() => {
                const visible = shown.map((job) => job.id);
                const allOpen = visible.length > 0 && visible.every((id) => openIds.includes(id));
                setOpenIds(allOpen ? openIds.filter((id) => !visible.includes(id)) : [...new Set([...openIds, ...visible])]);
              }}
            >
              {shown.length > 0 && shown.every((job) => openIds.includes(job.id)) ? text.collapseAll : text.expandAll}
            </button>
          </div>
        </div>
        <CampaignReadiness />
        {shown.length === 0 ? (
          <p className="text-sm text-muted">{text.noMatch}</p>
        ) : (
          shown.map((job) => {
            const open = openIds.includes(job.id);
            const progress = getRunProgress(job);
            return (
            <article key={job.id} data-testid={`run-card-${job.id}`} data-run-id={job.id} className={cn("rise min-w-0 overflow-hidden rounded-2xl", selected === job.id ? "bg-white/10" : "hover:bg-white/5")}>
              <button
                className="flex w-full min-w-0 items-center gap-3 px-3 py-3 text-start sm:px-4"
                aria-expanded={open}
                onClick={() => {
                  selectJob(job.id);
                  setOpenIds(open ? openIds.filter((id) => id !== job.id) : [...openIds, job.id]);
                }}
              >
                <span className={cn("h-2 w-2 shrink-0 rounded-full", dotClass(job.status, job.snapshot?.state, job.pendingAction))} aria-hidden />
                <span className="min-w-0 flex-1">
                  <span className="flex items-baseline justify-between gap-3">
                    <span className="truncate font-medium">{job.title}</span>
                    <span className="shrink-0 text-xs text-subtle">
                      {progress !== null ? (progress < 10 && progress > 0 ? progress.toFixed(2) : progress.toFixed(1)) + "%" : (lang === "fa" ? "پیشرفت نامشخص" : "Indeterminate")}
                    </span>
                  </span>
                  <span role="progressbar" aria-label={`${job.title} progress`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress ?? undefined} aria-valuetext={progress === null ? "Indeterminate" : `${progress}%`} className="mt-2 block h-1.5 overflow-hidden rounded-full bg-white/10">
                    {progress !== null ? (
                      <span className="meter block h-full bg-fg" style={{ width: `${progress}%` }} />
                    ) : (
                      <span className="meter block h-full w-1/3 bg-fg/40 animate-pulse" />
                    )}
                  </span>
                  <span className="mt-1.5 block truncate text-xs text-muted">
                    {kindLabel(text, job)} · {job.preset} · {job.seeds.length} · {job.cursor}/{job.totalSteps}
                  </span>
                </span>
                <Status job={job} />
                <ChevronDown className={cn("h-4 w-4 shrink-0 text-subtle transition-transform duration-200", open && "rotate-180")} />
              </button>
              {open ? (
                <div className="rise flex min-w-0 flex-col gap-3 px-3 pb-3 sm:px-4">
                  <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-xl bg-white/10 sm:grid-cols-4">
                    <Stat k={text.requested} v={String(job.generations)} />
                    <Stat k={text.preview} v={job.isDemo ? String(job.previewGenerations) : "—"} />
                    <Stat k={text.workers} v={String(job.workers)} />
                    <Stat k={text.cores} v={job.cores.length ? job.cores.map((index) => `#${index}`).join(", ") : "—"} />
                  </dl>
                  <div className="flex flex-wrap items-center gap-2 rounded-xl bg-white/5 px-3 py-2 text-xs">
                    {job.isFrontierReference ? (
                      <span className="rounded-md border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-300">
                        Frontier Reference Model · Theoretical Benchmark
                      </span>
                    ) : job.engineBackend && job.engineBackend !== "genesis_engine" ? (
                      <span className="rounded-md border border-purple-500/30 bg-purple-500/10 px-2 py-0.5 text-[11px] font-medium text-purple-300">
                        Custom Script · {job.scriptName || job.engineBackend}
                      </span>
                    ) : (
                      <span className="rounded-md border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
                        {job.engineBackend === "genesis_engine" ? `Genesis Engine · ${String(job.launchParams?.experiment ?? job.modelScope ?? "Engine run")}` : "Execution backend not recorded"}
                      </span>
                    )}
                    {job.hypothesisAssessment ? (
                      <span
                        className={cn(
                          "rounded-md border px-2 py-0.5 text-[11px] font-medium",
                          job.hypothesisAssessment.verdict === "supported" && "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
                          job.hypothesisAssessment.verdict === "not_supported" && "border-zinc-500/30 bg-zinc-500/10 text-zinc-300",
                          job.hypothesisAssessment.verdict === "inconclusive" && "border-sky-500/30 bg-sky-500/10 text-sky-300",
                          job.hypothesisAssessment.verdict === "invalid" && "border-red-500/30 bg-red-500/10 text-red-300",
                          job.hypothesisAssessment.verdict === "not_evaluated" && "border-zinc-700 bg-zinc-800 text-zinc-400",
                        )}
                      >
                        Verdict: {job.hypothesisAssessment.verdict}
                        {job.hypothesisAssessment.confidence !== null && ` (${(job.hypothesisAssessment.confidence * 100).toFixed(0)}%)`}
                      </span>
                    ) : null}
                    {job.hypothesisAssessment?.controls_passed ? (
                      <span className="rounded-md border border-emerald-500/20 bg-emerald-500/5 px-1.5 py-0.5 text-[10px] text-emerald-400">
                        Controls: Passed
                      </span>
                    ) : null}
                  </div>
                  {job.execution ? (
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 rounded-xl bg-white/5 px-3 py-2 text-xs text-muted">
                      <span>Status: <strong className="text-fg">{job.status === "archived" ? "Complete" : job.status}</strong></span>
                      {job.execution.elapsed_seconds != null ? (
                        <span>Elapsed: <strong className="text-fg">{Number(job.execution.elapsed_seconds).toFixed(1)}s</strong></span>
                      ) : null}
                      {Array.isArray(job.execution.replays) ? (
                        <span>Replays: <strong className="text-fg">{job.execution.replays.filter((replay) => replay && typeof replay === "object" && ((replay as Record<string,unknown>).matched === true || (replay as Record<string,unknown>).verified === true)).length} matched / {job.execution.replays.length} records</strong></span>
                      ) : null}
                      <span className="ms-auto font-mono text-[11px] text-subtle">
                        {job.hypothesisAssessment
                          ? `${job.hypothesisAssessment.hypothesis_id}: ${job.hypothesisAssessment.verdict}`
                          : lang === "fa"
                            ? "این اجرا: ارزیابی‌نشده"
                            : "this run: not evaluated"}
                      </span>
                    </div>
                  ) : null}
                  {job.hypothesisAssessment?.rationale ? (
                    <p className="rounded-xl border border-white/5 bg-white/[0.03] px-3 py-2 text-xs leading-relaxed text-muted">
                      <strong className="text-fg">{lang === "fa" ? "استدلال ارزیاب فرضیه:" : "Evaluator Rationale:"}</strong>{" "}
                      {job.hypothesisAssessment.rationale}
                    </p>
                  ) : null}
                  <TelemetryMetricsTable job={job} />
                  {job.kind === "engine" && job.seeds.length > 0 ? <SeedMatrix job={job} /> : null}
                  {job.logs.length > 0 ? (
                    <pre className="max-h-40 min-w-0 max-w-full overflow-auto whitespace-pre-wrap break-all rounded-xl bg-bg px-3 py-2 font-mono text-xs leading-relaxed text-muted">
                      {job.logs.slice(-8).join("\n")}
                    </pre>
                  ) : null}
                  {job.actionError ? (
                    <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
                      <strong>{lang === "fa" ? "خطای عملیات:" : "Action Error:"}</strong> {job.actionError}
                    </div>
                  ) : null}
                  <p className="text-xs text-subtle">
                    {text.sliceNote} {text.diag} · {text.exploratory}
                  </p>
                  <div className="flex flex-wrap items-center gap-1">
                    {job.status !== "archived" && job.status !== "running" ? (
                      <button className="min-h-11 rounded-lg bg-fg px-3 text-sm text-bg disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-resume-${job.id}`} disabled={!runActionAvailable(job, "resume")} title={runActionAvailable(job, "resume") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => startJob(job.id)}>
                        {job.status === "stopped" || job.status === "failed" ? (lang === "fa" ? "اجرای تازه" : "Start new run") : job.status === "paused" ? text.resume : text.start}
                      </button>
                    ) : null}
                    {job.status === "running" ? (
                      <button className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-pause-${job.id}`} disabled={!runActionAvailable(job, "pause")} title={runActionAvailable(job, "pause") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => pauseJob(job.id)}>
                        {text.pause}
                      </button>
                    ) : null}
                    {job.status === "running" || job.status === "paused" ? (
                      <button className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-stop-${job.id}`} disabled={!runActionAvailable(job, "stop")} title={runActionAvailable(job, "stop") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => stopJob(job.id)}>
                        {text.stop}
                      </button>
                    ) : null}
                    <button className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-restart-${job.id}`} disabled={!runActionAvailable(job, "restart")} title={runActionAvailable(job, "restart") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => restartJob(job.id)}>
                      {text.restart}
                    </button>
                    <button className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10" onClick={() => openThread(`thread-${job.id}`)}>
                      {text.openChat}
                    </button>
                    <button className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10" onClick={() => downloadJob(job)}>
                      {text.download}
                    </button>
                    <button
                      className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10"
                      onClick={() => downloadText(`log_${job.id}.txt`, `${job.logs.join("\n")}\n`, "text/plain")}
                    >
                      {text.downloadLog}
                    </button>
                    <button className="ms-auto min-h-11 rounded-lg px-3 text-sm text-bad hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-delete-${job.id}`} disabled={!runActionAvailable(job, "delete")} title={runActionAvailable(job, "delete") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => removeJob(job.id)}>
                      {text.remove}
                    </button>
                  </div>
                </div>
              ) : null}
            </article>
            );
          })
        )}
      </div>
    </section>
  );
}

export function ChatView() {
  const lang = useBench((state) => state.settings.lang);
  const threads = useBench((state) => state.threads);
  const activeId = useBench((state) => state.activeThreadId);
  const openThread = useBench((state) => state.openThread);
  const send = useBench((state) => state.send);
  const retryLastAssistant = useBench((state) => state.retryLastAssistant);
  const togglePin = useBench((state) => state.togglePin);
  const clearThread = useBench((state) => state.clearThread);
  const abortChat = useBench((state) => state.abortChat);
  const model = useBench((state) => state.settings.model ?? "local-analyst");
  const setSettings = useBench((state) => state.setSettings);
  const refreshChatStatus = useBench((state) => state.refreshChatStatus);
  const text = t(lang);

  useEffect(() => {
    refreshChatStatus();
  }, [refreshChatStatus]);
  const [query, setQuery] = useState("");
  const [draft, setDraft] = useState("");
  const scroller = useRef<HTMLDivElement>(null);
  const threadBody = useRef<HTMLDivElement>(null);
  const draftBox = useRef<HTMLTextAreaElement>(null);
  const nearBottom = useRef(true);
  const seenThread = useRef<string | null>(null);
  const active = threads.find((item) => item.id === activeId) ?? null;
  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return [...threads]
      .filter((item) => !q || item.title.toLowerCase().includes(q) || item.messages.some((message) => message.text.toLowerCase().includes(q)))
      .sort((a, b) => Number(b.pinned) - Number(a.pinned) || b.updatedAt - a.updatedAt);
  }, [threads, query]);
  const lastAssistantId = active?.messages.reduce<string | null>(
    (found, message) => (message.role === "assistant" ? message.id : found),
    null,
  );
  const lastId = active?.messages.at(-1)?.id;
  const canSend = draft.trim().length > 0;

  const submit = () => {
    if (!active || !draft.trim()) return;
    nearBottom.current = true;
    send(active.id, draft);
    setDraft("");
  };

  useLayoutEffect(() => {
    const node = scroller.current;
    const threadChanged = seenThread.current !== activeId;
    seenThread.current = activeId;
    if (!node) return;
    const fresh = Date.now() - (active?.messages.at(-1)?.at ?? 0) < 2000;
    if (threadChanged || nearBottom.current || fresh) {
      node.scrollTop = node.scrollHeight;
      nearBottom.current = true;
    }
  }, [activeId, active?.messages.length, lastId]);

  useEffect(() => {
    const node = scroller.current;
    const inner = threadBody.current;
    if (!node || !inner) return;
    const observer = new ResizeObserver(() => {
      if (nearBottom.current) node.scrollTop = node.scrollHeight;
    });
    observer.observe(node);
    observer.observe(inner);
    return () => observer.disconnect();
  }, [activeId]);

  useLayoutEffect(() => {
    const node = draftBox.current;
    if (!node) return;
    node.style.height = "0px";
    const cap = Number.parseFloat(getComputedStyle(node).maxHeight);
    const next = Number.isFinite(cap) ? Math.min(node.scrollHeight, cap) : node.scrollHeight;
    node.style.height = `${next}px`;
  }, [draft, activeId]);

  return (
    <section className="flex h-full min-h-0 flex-col bg-bg/95 sm:flex-row">
      <aside className="flex w-full shrink-0 flex-col gap-2 border-b border-white/10 p-3 sm:min-h-0 sm:w-[220px] sm:max-w-[220px] sm:self-stretch sm:overflow-hidden sm:border-b-0 sm:border-e">
        <label className="block text-xs text-subtle">
          {text.searchThreads}
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            className="mt-1 min-h-11 w-full rounded-xl bg-white/5 px-3 text-sm text-fg outline-none placeholder:text-subtle focus:bg-white/10"
          />
        </label>
        <div className="flex gap-1 overflow-x-auto sm:min-h-0 sm:flex-1 sm:flex-col sm:overflow-x-hidden sm:overflow-y-auto">
          {shown.length === 0 ? <p className="px-2 py-2 text-sm text-muted">{text.noThreads}</p> : null}
          {shown.map((thread) => (
            <div key={thread.id} className={cn("group flex min-h-11 max-w-48 shrink-0 items-center gap-2 rounded-xl px-3 text-sm sm:w-full sm:max-w-full", thread.id === activeId ? "bg-white/10 text-fg" : "text-muted hover:bg-white/10")}>
              <button
                type="button"
                className="flex min-w-0 flex-1 items-center gap-2 text-start"
                aria-current={thread.id === activeId ? "true" : undefined}
                onClick={() => openThread(thread.id)}
              >
                <span className="min-w-0 flex-1 truncate">{thread.title}</span>
                <span className="shrink-0 text-xs text-subtle">{thread.messages.length}</span>
              </button>
              <DropdownMenu.Root>
                <DropdownMenu.Trigger asChild>
                  <button className="opacity-0 group-hover:opacity-100 p-1.5 rounded-full hover:bg-white/10 transition-colors focus:outline-none focus:opacity-100" aria-label="More options">
                    <MoreHorizontal className="w-4 h-4" />
                  </button>
                </DropdownMenu.Trigger>
                <DropdownMenu.Portal>
                  <DropdownMenu.Content className="min-w-32 rounded-xl border border-white/10 bg-[#181a20] p-1 text-sm text-fg shadow-xl z-50">
                    <DropdownMenu.Item className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 outline-none hover:bg-white/10" onClick={() => togglePin(thread.id)}>
                      <Pin className="w-4 h-4" /> {thread.pinned ? text.unpin : text.pin}
                    </DropdownMenu.Item>
                    <DropdownMenu.Item className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 outline-none text-red-500 hover:bg-red-500/10 hover:text-red-400" onClick={() => clearThread(thread.id)}>
                      <Trash2 className="w-4 h-4" /> {text.clearThread}
                    </DropdownMenu.Item>
                  </DropdownMenu.Content>
                </DropdownMenu.Portal>
              </DropdownMenu.Root>
            </div>
          ))}
        </div>
      </aside>
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        <div
          ref={scroller}
          role="log"
          aria-relevant="additions"
          aria-label={text.chat}
          onScroll={(event) => {
            const node = event.currentTarget;
            nearBottom.current = node.scrollHeight - node.scrollTop - node.clientHeight <= 80;
          }}
          className="min-h-0 flex-1 overflow-x-hidden overflow-y-auto"
        >
          <div
            ref={threadBody}
            className={cn(
              "mx-auto flex w-full max-w-2xl flex-col px-4 py-6",
              !active || active.messages.length === 0 ? "min-h-full items-center justify-center gap-4 text-center" : "gap-6",
            )}
          >
            {!active ? <p className="max-w-md text-muted">{text.chatEmpty}</p> : null}
            {active && active.messages.length === 0 ? (
              <>
                <p className="max-w-md text-muted">{text.chatEmpty}</p>
                <div className="flex flex-wrap justify-center gap-2">
                  {[text.suggestions1, text.suggestions2, text.suggestions3].map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      className="min-h-11 rounded-full bg-white/10 px-4 text-sm hover:bg-white/15"
                      onClick={() => {
                        nearBottom.current = true;
                        send(active.id, prompt);
                      }}
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </>
            ) : null}
            {active?.messages.map((message) =>
              message.role === "user" ? (
                <div key={message.id} className="flex w-full justify-end">
                  <p className="max-w-[85%] whitespace-pre-wrap break-words rounded-2xl bg-white/10 px-4 py-3 text-start">
                    {message.text}
                  </p>
                </div>
              ) : (
                <div key={message.id} className="flex w-full flex-col gap-1 text-start leading-relaxed">
                  <p className="whitespace-pre-wrap break-words">
                    <Reveal text={message.text} active={message.id === lastAssistantId && Date.now() - message.at < 8000} />
                  </p>
                  <ScientificOutput artifacts={message.artifacts} />
                  {(message.source || message.model) ? (
                    <div className="flex items-center gap-2 text-[11px] text-muted">
                      <span className="rounded bg-white/5 px-1.5 py-0.5 uppercase tracking-wider font-mono text-[10px]">
                        {message.source === "llm" ? "LLM" : "Analyst"}
                      </span>
                      {message.model ? <span>{message.model}</span> : null}
                      {message.durationMs ? <span>{message.durationMs}ms</span> : null}
                      {message.fallback ? (
                        <span className="flex items-center gap-1.5 text-amber-400">
                          <span>fallback</span>
                          <button
                            type="button"
                            onClick={() => retryLastAssistant(active.id)}
                            className="rounded bg-white/10 px-1.5 py-0.5 text-[10px] text-fg hover:bg-white/20 transition-colors"
                          >
                            {lang === "fa" ? "تلاش مجدد" : "Retry"}
                          </button>
                        </span>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              ),
            )}
            {active?.isThinking ? (
              <div className="flex w-full flex-col gap-1 text-start leading-relaxed">
                <div className="flex items-center gap-2 rounded-2xl bg-white/5 px-4 py-3 text-xs text-muted">
                  <div className="flex items-center gap-0.5">
                    <span className="wave-bar h-2.5 w-1 rounded-full bg-gradient-to-t from-[#0f172a] to-teal-400" />
                    <span className="wave-bar h-2.5 w-1 rounded-full bg-gradient-to-t from-[#0f172a] to-teal-400" />
                    <span className="wave-bar h-2.5 w-1 rounded-full bg-gradient-to-t from-[#0f172a] to-teal-400" />
                  </div>
                  <span>{lang === "fa" ? "مدل در حال پردازش و استدلال است..." : "Model is thinking..."}</span>
                </div>
              </div>
            ) : null}
          </div>
        </div>
        {active ? (
          <form
            className="shrink-0 px-3 pb-3"
            onSubmit={(event) => {
              event.preventDefault();
              submit();
            }}
          >
            <div className="mx-auto w-full max-w-2xl rounded-2xl bg-white/5 p-2">
              <textarea
                ref={draftBox}
                value={draft}
                rows={1}
                placeholder={text.placeholder}
                aria-label={text.placeholder}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing || event.keyCode === 229) return;
                  event.preventDefault();
                  submit();
                }}
                className="max-h-40 min-h-11 w-full resize-none overflow-y-auto bg-transparent px-3 py-2 text-fg outline-none placeholder:text-subtle"
              />
              <div className="flex items-center gap-2 ps-1">
                <ChatModelSelect
                  model={model}
                  text={text}
                  className="min-w-0 flex-1"
                  onModel={(next) => setSettings({ model: next })}
                />
                {active?.isThinking ? (
                  <button
                    type="button"
                    onClick={() => abortChat(active.id)}
                    className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-amber-500/20 text-amber-400 hover:bg-amber-500/30 transition-colors"
                    aria-label={lang === "fa" ? "توقف تولید" : "Stop generation"}
                  >
                    <Square className="h-4 w-4 fill-current" />
                  </button>
                ) : (
                  <button
                    type="submit"
                    disabled={!canSend}
                    className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-fg text-bg disabled:opacity-40"
                    aria-label={text.send}
                  >
                    <ArrowUp className="h-5 w-5 stroke-[3]" />
                  </button>
                )}
              </div>
            </div>
            <div className="mx-auto mt-1 flex w-full max-w-2xl flex-wrap gap-1">
              <ScientificToolPicker threadId={active.id} runId={active.jobId} />
              <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10" onClick={() => togglePin(active.id)}>
                {active.pinned ? text.unpin : text.pin}
              </button>
              <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10" onClick={() => clearThread(active.id)}>
                {text.clearThread}
              </button>
              <button
                type="button"
                className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10"
                onClick={() => downloadText(`${active.title}.json`, JSON.stringify(active, null, 2), "application/json")}
              >
                {text.exportThread}
              </button>
            </div>
          </form>
        ) : (
          <div className="shrink-0 px-3 pb-3">
            <div className="mx-auto w-full max-w-2xl">
              <ChatModelSelect model={model} text={text} onModel={(next) => setSettings({ model: next })} />
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

function ChatModelSelect({
  model,
  text,
  onModel,
  className,
}: {
  model: string;
  text: ReturnType<typeof t>;
  onModel: (model: string) => void;
  className?: string;
}) {
  const chatStatus = useBench((state) => state.chatStatus);
  const { providers: cloudProviders } = useCloudProviders();
  const [localModels, setLocalModels] = useState<any[]>([]);
  
  useEffect(() => {
    fetch("/api/models")
      .then((r) => r.json())
      .then((data) => {
        if (Array.isArray(data)) {
          setLocalModels(data);
        }
      })
      .catch(() => {});
  }, []);

  const boardModelName = chatStatus?.model || "board-model";
  const boardModelMounted = Boolean(chatStatus?.mounted);

  return (
    <label className={cn("inline-flex min-h-11 min-w-0 items-center gap-2 text-sm text-muted", className)}>
      <span className="shrink-0">{text.model}</span>
      <select
        value={model}
        onChange={(event) => onModel(event.target.value)}
        className="min-h-11 w-full min-w-0 truncate rounded-lg border border-white/10 appearance-none bg-[#181a20] px-3 py-2 pe-8 text-sm text-fg outline-none bg-[url('data:image/svg+xml;charset=US-ASCII,%3Csvg%20width%3D%2224%22%20height%3D%2224%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3Cpath%20d%3D%22M7%2010L12%2015L17%2010%22%20stroke%3D%22%23a1a1aa%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%2F%3E%3C%2Fsvg%3E')] bg-[position:right_0.5rem_center] rtl:bg-[position:left_0.5rem_center] bg-no-repeat bg-[length:1.25em_1.25em] transition-colors hover:border-white/20 focus:border-blue-500/50 focus:ring-2 focus:ring-blue-500/20 [color-scheme:dark]"
      >
        <optgroup label="System Analysts">
          <option value="local-analyst" className="bg-[#181a20] text-fg">
            {text.modelLocal}
          </option>
        </optgroup>
        <optgroup label="Server Endpoints">
          <option value="board-model" className="bg-[#181a20] text-fg">
            {boardModelName} {boardModelMounted ? " (Ready)" : ` · ${text.modelMissing}`}
          </option>
        </optgroup>
        <CloudModelOptions providers={cloudProviders} />
        {model.includes("::") && !cloudProviders.some(p=>p.models.some(m=>m.id===model)) && <option value={model}>{model} · refresh catalog in Settings</option>}
        {localModels.length > 0 && (
          <optgroup label="Local GGUF Models">
            {localModels.map((m) => (
              <option key={m.name} value={m.name} className="bg-[#181a20] text-fg">
                {m.displayName || m.name} {m.quantTag ? `[${m.quantTag}]` : ""} ({m.sizeGb} GB) {m.isAvailable ? "(On Disk)" : ""}
              </option>
            ))}
          </optgroup>
        )}
      </select>
    </label>
  );
}

export function GatesView() {
  const lang = useBench((state) => state.settings.lang);
  const jobs = useBench((state) => state.jobs);
  const createRun = useBench((state) => state.createRun);
  const ensureThread = useBench((state) => state.ensureThread);
  const text = t(lang);
  const [query, setQuery] = useState("");
  const registered = GATE_FILES.reduce((sum, gate) => sum + gate.count, 0);
  const q = query.trim().toLowerCase();
  const shown = GATE_FILES.filter((gate) => !q || gate.file.toLowerCase().includes(q));
  const newest = (file: string) => {
    let best: Job | null = null;
    for (const job of jobs) {
      if (job.gateFile !== file) continue;
      if (!best || job.createdAt > best.createdAt) best = job;
    }
    return best;
  };
  const busyJob = (file: string) => {
    let best: Job | null = null;
    for (const job of jobs) {
      if (job.gateFile !== file) continue;
      if (job.status !== "running" && job.status !== "queued") continue;
      if (!best || job.createdAt > best.createdAt) best = job;
    }
    return best;
  };
  const tone = (status: Job["status"]) =>
    status === "failed" || status === "stopped" ? "text-bad" : status === "running" ? "text-ok" : status === "paused" ? "text-warn" : "text-muted";
  const allBusy = busyJob("all");
  const launch = (gateFile: string, title: string) => {
    const id = createRun({
      title,
      kind: "gates",
      preset: "custom",
      seedsText: "",
      generations: 2,
      workers: 1,
      cores: [0],
      gateFile,
    });
    if (id) startJob(id);
  };

  return (
    <section className="h-full overflow-auto bg-bg px-4 py-6 sm:px-6 sm:py-8">
      <div className="mx-auto flex w-full max-w-3xl min-w-0 flex-col gap-2">
        <div className="flex min-w-0 flex-col gap-2 rounded-2xl bg-white/5 p-2 sm:p-3">
          <div className="flex min-w-0 flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
            <div className="min-w-0">
              <p className="text-sm text-muted">{text.gatesLead}</p>
              <p className="mt-1 font-mono text-xs text-subtle">
                {registered} · {GATE_FILES.length}
              </p>
            </div>
            <div className="flex shrink-0 flex-wrap items-center gap-2">
              <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10" onClick={() => saveBlob(suiteZip(jobs), "genesis-gate-results.zip")}>
                {text.downloadSuite}
              </button>
              {allBusy?.status === "running" ? (
                <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-pause-${allBusy.id}`} disabled={!runActionAvailable(allBusy, "pause")} title={runActionAvailable(allBusy, "pause") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => pauseJob(allBusy.id)}>
                  {text.pause}
                </button>
              ) : null}
              {allBusy && (allBusy.status === "running" || allBusy.status === "paused") ? (
                <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-stop-${allBusy.id}`} disabled={!runActionAvailable(allBusy, "stop")} title={runActionAvailable(allBusy, "stop") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => stopJob(allBusy.id)}>
                  {text.stop}
                </button>
              ) : null}
              {allBusy?.status === "paused" ? (
                <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-resume-${allBusy.id}`} disabled={!runActionAvailable(allBusy, "resume")} title={runActionAvailable(allBusy, "resume") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => startJob(allBusy.id)}>
                  {text.resume}
                </button>
              ) : null}
              <button
                type="button"
                disabled={Boolean(allBusy)}
                className="min-h-11 rounded-lg bg-fg px-3 text-sm text-bg disabled:opacity-40"
                onClick={() => {
                  if (allBusy) return;
                  launch("all", text.runAll);
                }}
              >
                {text.runAll}
              </button>
            </div>
          </div>
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={text.gateKind}
            aria-label={text.gates}
            className="min-h-11 w-full min-w-0 rounded-lg bg-white/5 px-3 text-sm outline-none placeholder:text-subtle focus:bg-white/10"
          />
        </div>
        {shown.length === 0 ? (
          <p className="text-sm text-muted">{text.noMatch}</p>
        ) : (
          shown.map((gate) => {
            const job = newest(gate.file);
            const busy = busyJob(gate.file);
            return (
              <article
                key={gate.file}
                className={cn("rise min-w-0 overflow-hidden rounded-2xl", busy ? "bg-white/10" : "hover:bg-white/5")}
              >
                <div className="flex min-w-0 flex-col gap-3 px-3 py-3 sm:flex-row sm:items-center sm:px-4">
                  <div className="min-w-0 flex-1">
                    <h3 className="break-all font-mono text-sm">{gate.file}</h3>
                    {job ? (
                      <>
                        <p className="mt-1 flex flex-wrap items-center gap-2 text-xs">
                          {job.status === "running" ? <span className="live-dot shrink-0" aria-hidden /> : null}
                          <span className="text-muted">
                            {gate.count} · {job.cursor}/{job.totalSteps}
                          </span>
                          <span className={cn("font-medium", tone(job.status))}>{labelStatus(text, job.status, job.snapshot?.state, job.pendingAction)}</span>
                        </p>
                        <p className="mt-1 text-xs text-subtle">{text.sliceNote}</p>
                      </>
                    ) : (
                      <p className="mt-1 text-sm text-muted">
                        {gate.count} · {text.notRun}
                      </p>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-1">
                    {job && job.status !== "archived" && job.status !== "running" ? (
                      <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-resume-${job.id}`} disabled={!runActionAvailable(job, "resume")} title={runActionAvailable(job, "resume") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => startJob(job.id)}>
                        {job.status === "stopped" || job.status === "failed" ? (lang === "fa" ? "اجرای تازه" : "Start new run") : job.status === "paused" ? text.resume : text.start}
                      </button>
                    ) : null}
                    {job?.status === "running" ? (
                      <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-pause-${job.id}`} disabled={!runActionAvailable(job, "pause")} title={runActionAvailable(job, "pause") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => pauseJob(job.id)}>
                        {text.pause}
                      </button>
                    ) : null}
                    {job && (job.status === "running" || job.status === "paused") ? (
                      <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-stop-${job.id}`} disabled={!runActionAvailable(job, "stop")} title={runActionAvailable(job, "stop") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => stopJob(job.id)}>
                        {text.stop}
                      </button>
                    ) : null}
                    {job && (job.status === "archived" || job.status === "stopped") ? (
                      <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`run-restart-${job.id}`} disabled={!runActionAvailable(job, "restart")} title={runActionAvailable(job, "restart") ? undefined : "Unavailable for this state/capability; stop an active run before restart/delete."} onClick={() => restartJob(job.id)}>
                        {text.restart}
                      </button>
                    ) : null}
                    {job ? (
                      <button type="button" className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10" onClick={() => downloadJob(job)}>
                        {text.download}
                      </button>
                    ) : null}
                    <button
                      type="button"
                      className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10"
                      onClick={() => ensureThread(`gate-${gate.file}`, gate.file, null)}
                    >
                      {text.openGateChat}
                    </button>
                    <button
                      type="button"
                      disabled={Boolean(busy)}
                      className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10 disabled:opacity-40"
                      onClick={() => {
                        if (busy) return;
                        launch(gate.file, gate.file);
                      }}
                    >
                      {text.previewFile}
                    </button>
                  </div>
                </div>
              </article>
            );
          })
        )}
      </div>
    </section>
  );
}

export function ScriptsView() {
  const lang = useBench((state) => state.settings.lang);
  const scripts = useBench((state) => state.scripts);
  const addScript = useBench((state) => state.addScript);
  const createRun = useBench((state) => state.createRun);
  const text = t(lang);
  const [name, setName] = useState("");
  const [note, setNote] = useState("");
  const [body, setBody] = useState("");
  const [error, setError] = useState("");
  return (
    <section className="h-full overflow-auto bg-bg px-4 py-6 sm:px-6 sm:py-8">
      <div className="mx-auto flex w-full max-w-3xl min-w-0 flex-col gap-4">
        <p className="text-muted">{text.scriptsLead}</p>
        <form
          className="flex flex-col gap-2 rounded-2xl bg-white/5 p-4"
          onSubmit={(event) => {
            event.preventDefault();
            const id = addScript(name, note, body);
            if (!id) {
              setError(text.errorScript);
              return;
            }
            setError("");
            setName("");
            setNote("");
            setBody("");
          }}
        >
          <label className="text-sm text-muted">
            {text.scriptName}
            <input value={name} onChange={(event) => setName(event.target.value)} className="mt-1 min-h-11 w-full rounded-lg bg-white/5 px-3" />
          </label>
          <label className="text-sm text-muted">
            {text.upload}
            <input
              type="file"
              accept=".py,text/x-python"
              className="mt-2 block w-full min-w-0 cursor-pointer rounded-xl border border-white/10 bg-[#101218] px-3 py-2 text-sm text-muted transition-colors hover:border-white/20 hover:bg-[#181a20] focus:outline-none focus:ring-2 focus:ring-blue-500/20 file:me-4 file:cursor-pointer file:rounded-lg file:border-0 file:bg-white/10 file:px-3 file:py-1 file:text-sm file:font-medium file:text-fg file:transition-colors hover:file:bg-white/20"
              onChange={(event) => {
                const file = event.target.files?.[0];
                event.target.value = "";
                if (!file) return;
                if (file.size > 200_000) {
                  setError(text.tooBig);
                  return;
                }
                const base = file.name.split(/[/\\]/).pop() ?? "";
                void file.text().then((source) => {
                  setName(base);
                  setBody(source.slice(0, 200_000));
                  setError("");
                });
              }}
            />
          </label>
          <label className="text-sm text-muted">
            {text.scriptNote}
            <input value={note} onChange={(event) => setNote(event.target.value)} className="mt-1 min-h-11 w-full rounded-lg bg-white/5 px-3" />
          </label>
          {body ? <p className="text-xs text-subtle">{body.length} · {text.stored}</p> : null}
          {error ? <p className="text-sm text-bad">{error}</p> : null}
          <button className="min-h-11 self-start rounded-lg bg-fg px-4 text-sm text-bg" type="submit">
            {text.addScript}
          </button>
        </form>
        {scripts.map((script) => (
          <article key={script.id} className="rounded-2xl bg-white/5 px-4 py-3">
            <h3 className="font-mono text-sm">{script.name}</h3>
            <p className="text-sm text-muted">{script.note}</p>
            <p className="mt-1 text-xs text-subtle">{(script.body ?? "").length} · {text.stored}</p>
            <div className="mt-2 flex flex-wrap gap-1">
              <button
                type="button"
                className="min-h-11 rounded-lg bg-fg px-3 text-sm text-bg"
                onClick={() => {
                  const id = createRun({
                    title: script.name,
                    kind: "script",
                    preset: "custom",
                    seedsText: "",
                    generations: 2,
                    workers: 1,
                    cores: [0],
                    scriptName: script.name,
                  });
                  if (id) startJob(id);
                }}
              >
                {text.previewScript}
              </button>
              <button
                type="button"
                className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10"
                onClick={() => downloadText(script.name, script.body ?? "", "text/x-python")}
              >
                {text.download}
              </button>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

export function HostView() {
  const lang = useBench((state) => state.settings.lang);
  const host = useBench((state) => state.host);
  const text = t(lang);
  if (!host) {
    return (
      <section className="h-full overflow-auto bg-bg px-4 py-6 sm:px-6 sm:py-8">
        <p className="mx-auto w-full max-w-3xl text-muted">{text.hostWait}</p>
      </section>
    );
  }
  const memoryKnown = host.memoryMb > 0;
  const used = memoryKnown ? Math.max(0, host.memoryMb - host.freeMb) : 0;
  const pct = memoryKnown ? Math.min(100, Math.round((used / host.memoryMb) * 100)) : 0;
  const loadKnown = host.platform !== "win32";
  const loadPct = loadKnown && host.cores > 0 ? Math.min(100, (host.load1 / host.cores) * 100) : 0;
  const aboveCores = loadKnown && host.load1 > host.cores;
  return (
    <section className="h-full overflow-auto bg-bg px-4 py-6 sm:px-6 sm:py-8">
      <div className="mx-auto grid w-full max-w-3xl min-w-0 grid-cols-1 gap-2 sm:grid-cols-2">
        <article className="min-w-0 rounded-2xl bg-white/5 p-4 sm:col-span-2 sm:p-5 border border-sky-500/20">
          <h3 className="text-sm text-sky-400 mb-2 font-semibold">Server Node: {host.hostname} ({typeof window !== "undefined" ? window.location.host : ""}) - 
            {lang === "fa" ? "منبع تلمتری سخت‌افزار" : "Hardware Telemetry Source"}
          </h3>
          <p className="text-sm text-muted">
            {lang === "fa"
              ? `این آمار متعلق به سیستم میزبان کنسول (${host.platform === "win32" ? "ویندوز" : "بورد لینوکس"}) است. اگر آدرس اندپوینت LLM شما روی سرور دیگری (مثل بورد اورنج‌پای) تنظیم شده باشد، این اطلاعات مربوط به آن بورد نیست.`
              : `These metrics represent the local console host (${host.platform === "win32" ? "Windows" : "Linux board"}). If your LLM endpoint is set to a remote server (e.g., Orange Pi), these stats do not reflect that remote hardware.`}
          </p>
        </article>
        <article className="min-w-0 rounded-2xl bg-white/5 p-4 sm:col-span-2 sm:p-5">
          <h3 className="text-sm text-muted">{text.platform}</h3>
          <p className="mt-1 break-words font-medium">
            {host.platform} · {host.arch} · {host.hostname}
          </p>
          <p className="mt-2 text-sm text-muted">{host.source === "host" ? text.hostSource : text.browserSource}</p>
        </article>
        <article className="min-w-0 rounded-2xl bg-white/5 p-4 sm:col-span-2 sm:p-5">
          <div className="flex min-w-0 items-center gap-4">
            {memoryKnown ? <MemoryRing pct={pct} /> : null}
            <div className="min-w-0 flex-1">
              <h3 className="text-sm text-muted">{text.memory}</h3>
              <p className="mt-1 font-mono text-sm">{memoryKnown ? `${used} / ${host.memoryMb} MB (${host.freeMb} MB free) · ${pct}%` : "—"}</p>
              {memoryKnown ? (
                <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10" aria-hidden>
                  <div className="meter h-full bg-fg" style={{ width: `${pct}%` }} />
                </div>
              ) : null}
            </div>
          </div>
        </article>
        <article className="min-w-0 rounded-2xl bg-white/5 p-4">
          <h3 className="text-sm text-muted">{text.load}</h3>
          {loadKnown ? (
            <>
              <p className="mt-1 font-mono text-sm">
                {host.load1} / {host.cores}
              </p>
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10" aria-hidden>
                <div className="meter h-full bg-fg" style={{ width: `${loadPct}%` }} />
              </div>
              {aboveCores ? (
                <p className="mt-2 text-sm text-muted">
                  {text.load} {host.load1} {">"} {host.cores}
                </p>
              ) : null}
            </>
          ) : (
            <>
              <p className="mt-1 font-mono text-sm">—</p>
              <p className="mt-2 text-sm text-subtle">{text.notReported}</p>
            </>
          )}
        </article>
        <article className="min-w-0 rounded-2xl bg-white/5 p-4">
          <h3 className="text-sm text-muted">{text.temp}</h3>
          <p className="mt-1 font-mono text-sm">{host.tempC === null ? "—" : `${host.tempC}°C`}</p>
          {host.tempC === null && host.platform !== "linux" ? <p className="mt-2 text-sm text-subtle">{text.notReported}</p> : null}
        </article>
        <article className="min-w-0 rounded-2xl bg-white/5 p-4 sm:col-span-2 sm:p-5">
          <h3 className="text-sm text-muted">{text.recommend}</h3>
          <p className="mt-1 font-mono text-sm">{host.recommendedWorkers}</p>
          <p className="mt-2 text-sm text-muted">{text.runnerCap}</p>
        </article>
        <article className="min-w-0 rounded-2xl bg-white/5 p-4 sm:col-span-2 sm:p-5">
          <h3 className="text-sm text-muted">{text.cores}</h3>
          <div className="mt-3 flex flex-wrap gap-2">
            {(host.allowedCpuIds ?? host.allowed_cpu_ids ?? Array.from({ length: host.cores }, (_, index) => index)).map((coreId) => (
              <span
                key={coreId}
                className={cn(
                  "grid h-11 w-11 max-w-full place-items-center rounded-lg font-mono text-sm",
                  coreId < host.recommendedWorkers ? "bg-white/10 text-fg" : "bg-bg text-muted",
                )}
              >
                {coreId}
              </span>
            ))}
          </div>
        </article>
        <ReleaseCard identity={`${host.packageVersion ?? ENGINE_IDENTITY} · ${ENGINE_COMMIT}`} />
      </div>
    </section>
  );
}

function ReleaseCard({ identity }: { identity: string }) {
  const text = t(useBench((state) => state.settings.lang));
  const [report, setReport] = useState<ReleaseReport | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let gone = false;
    const load = (refresh = false) => {
      fetchRelease(refresh)
        .then((next) => {
          if (!gone) setReport(next);
        })
        .catch(() => {
          if (!gone) setReport(null);
        });
    };
    load(false);
    const timer = window.setInterval(() => load(false), 60_000);
    return () => {
      gone = true;
      window.clearInterval(timer);
    };
  }, []);
  const current = report?.currentVersion ? `${report.currentVersion}${report.currentCommit ? ` · ${report.currentCommit}` : ""}` : identity;
  return (
    <article className="min-w-0 rounded-2xl bg-white/5 p-4 sm:col-span-2 sm:p-5">
      <h3 className="text-sm font-medium">{text.release}</h3>
      <p className="mt-2 text-sm text-muted">{text.releaseNote}</p>
      <p className="mt-2 break-all font-mono text-sm">{current}</p>
      <p className="mt-3 text-sm text-muted">{text.releaseLatest}</p>
      <p className="mt-1 break-all font-mono text-sm">
        {report?.checking && !report.latestVersion
          ? text.releaseChecking
          : report?.latestVersion
            ? `${report.latestVersion}${report.latestCommit ? ` · ${report.latestCommit}` : ""}`
            : report?.error
              ? text.releaseFailed
              : "—"}
      </p>
      {report?.updateAvailable ? (
        <p className="mt-2 text-sm text-fg">{report.releaseAhead ? text.releaseAvailable : text.releaseBehind}</p>
      ) : report?.latestVersion ? (
        <p className="mt-2 text-sm text-muted">{text.releaseUpToDate}</p>
      ) : null}
      {report?.error && !report.latestVersion ? <p className="mt-2 text-sm text-subtle">{text.releaseFailed}</p> : null}
      <p className="mt-2 text-sm text-subtle">{text.releaseReadOnly}</p>
      {note ? <p className="mt-2 text-sm text-muted">{note}</p> : null}
      <div className="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10"
          disabled={busy}
          onClick={() => {
            setBusy(true);
            fetchRelease(true)
              .then((next) => {
                setReport(next);
                setNote("");
              })
              .catch(() => setNote(text.releaseFailed))
              .finally(() => setBusy(false));
          }}
        >
          {text.releaseCheck}
        </button>
        {report?.checkout && report.updateAvailable ? (
          <button
            type="button"
            className="min-h-11 rounded-lg bg-white/10 px-3 text-sm"
            disabled={busy}
            onClick={() => {
              if (!window.confirm(text.releaseConfirm)) return;
              setBusy(true);
              pullRelease()
                .then((result) => setNote(result.message))
                .catch(() => setNote(text.releaseFailed))
                .finally(() => setBusy(false));
          }}
          >
            {text.releaseUpdate}
          </button>
        ) : null}
        {report?.htmlUrl ? (
          <a className="inline-flex min-h-11 items-center rounded-lg px-3 text-sm text-muted hover:bg-white/10" href={report.htmlUrl} target="_blank" rel="noreferrer">
            {text.releaseOpen}
          </a>
        ) : null}
      </div>
    </article>
  );
}

function MemoryRing({ pct }: { pct: number }) {
  const radius = 16;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - Math.min(100, Math.max(0, pct)) / 100);
  return (
    <svg viewBox="0 0 44 44" className="h-12 w-12 shrink-0" aria-hidden>
      <circle cx="22" cy="22" r={radius} fill="none" stroke="currentColor" strokeWidth="4" className="text-white/10" />
      <circle
        cx="22"
        cy="22"
        r={radius}
        fill="none"
        stroke="currentColor"
        strokeWidth="4"
        strokeLinecap="round"
        className="meter-ring text-fg"
        strokeDasharray={circumference}
        strokeDashoffset={offset}
        transform="rotate(-90 22 22)"
      />
    </svg>
  );
}

function LLMSettingSection() {
  const settings = useBench((state) => state.settings);
  const chatStatus = useBench((state) => state.chatStatus);
  const refreshChatStatus = useBench((state) => state.refreshChatStatus);
  const [val, setVal] = useState(chatStatus?.endpoint || "");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (chatStatus?.endpoint && !val) {
      setVal(chatStatus.endpoint);
    }
  }, [chatStatus?.endpoint, val]);
  
  return (
    <SettingSection value="llm" title={settings.lang === "fa" ? "تنظیمات سرور مدل (LLM)" : "LLM Server Settings"}>
      <p className="text-sm text-muted">
        {settings.lang === "fa" ? "آدرس سرور مدل (مثلاً http://192.168.1.100:8088)" : "Model server endpoint (e.g., http://192.168.1.100:8088)"}
      </p>
      <div className="mt-2 flex max-w-sm flex-col gap-2">
        <input 
          type="text" 
          value={val}
          onChange={(e) => setVal(e.target.value)}
          placeholder="http://192.168.1.100:8088"
          className="min-h-11 w-full rounded-lg bg-white/5 px-3 text-sm text-fg outline-none placeholder:text-subtle focus:bg-white/10"
        />
        <button 
          type="button" 
          disabled={loading}
          className="min-h-11 w-full rounded-lg bg-white/10 px-3 text-sm text-fg hover:bg-white/20 transition-colors disabled:opacity-50"
          onClick={async () => {
            setLoading(true);
            try {
              const res = await authorizedFetch("/api/chat/endpoint", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ endpoint: val })
              });
              if (res.ok) {
                await refreshChatStatus();
                alert(settings.lang === "fa" ? "تنظیمات با موفقیت ذخیره شد." : "Endpoint updated successfully.");
              } else {
                const err = await res.json();
                alert("Error: " + err.error);
              }
            } catch (e) {
              alert("Network error updating endpoint.");
            } finally {
              setLoading(false);
            }
          }}
        >
          {settings.lang === "fa" ? "بررسی و ثبت" : "Test & Save Endpoint"}
        </button>
      </div>
    </SettingSection>
  );
}

export function SettingsView() {
  const settings = useBench((state) => state.settings);
  const setSettings = useBench((state) => state.setSettings);
  const threads = useBench((state) => state.threads);
  const clearChats = useBench((state) => state.clearChats);
  const installed = useBench((state) => state.host?.packageVersion);
  const text = t(settings.lang);
  useEffect(() => {
    document.documentElement.dataset.density = settings.density;
  }, [settings.density]);
  return (
    <section className="h-full overflow-auto bg-bg px-4 py-6 sm:px-6 sm:py-8">
      <div className="mx-auto w-full max-w-3xl min-w-0">
        <Accordion.Root
          type="multiple"
          defaultValue={["llm", "lang", "log"]}
          dir={settings.lang === "fa" ? "rtl" : "ltr"}
          className="flex min-w-0 flex-col gap-2"
        >
          <LLMSettingSection />
          <SettingSection value="cloud" title={settings.lang === "fa" ? "مدل‌های ابری / OpenAI و DeepSeek" : "Cloud models / OpenAI & DeepSeek"}><CloudProviderSettings /></SettingSection>
          <SettingSection value="lang" title={text.settingsLang}>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                aria-pressed={settings.lang === "en"}
                className={cn("min-h-11 rounded-lg px-3 text-sm", settings.lang === "en" ? "bg-white/10 text-fg" : "text-muted hover:bg-white/10")}
                onClick={() => setSettings({ lang: "en" })}
              >
                {text.english}
              </button>
              <button
                type="button"
                aria-pressed={settings.lang === "fa"}
                className={cn("min-h-11 rounded-lg px-3 text-sm", settings.lang === "fa" ? "bg-white/10 text-fg" : "text-muted hover:bg-white/10")}
                onClick={() => setSettings({ lang: "fa" })}
              >
                {text.persian}
              </button>
            </div>
          </SettingSection>
          <SettingSection value="log" title={text.settingsLog}>
            <label className="flex min-h-11 items-center gap-3 text-sm">
              <input
                type="checkbox"
                className="size-4 shrink-0"
                checked={settings.followLog}
                onChange={(event) => setSettings({ followLog: event.target.checked })}
              />
              {text.followToggle}
            </label>
            <p className="mt-3 text-sm text-muted">{text.density}</p>
            <div className="mt-2 flex flex-wrap gap-2">
              <button
                type="button"
                aria-pressed={settings.density === "comfortable"}
                className={cn(
                  "min-h-11 rounded-lg px-3 text-sm",
                  settings.density === "comfortable" ? "bg-white/10 text-fg" : "text-muted hover:bg-white/10",
                )}
                onClick={() => setSettings({ density: "comfortable" })}
              >
                {text.comfortable}
              </button>
              <button
                type="button"
                aria-pressed={settings.density === "compact"}
                className={cn(
                  "min-h-11 rounded-lg px-3 text-sm",
                  settings.density === "compact" ? "bg-white/10 text-fg" : "text-muted hover:bg-white/10",
                )}
                onClick={() => setSettings({ density: "compact" })}
              >
                {text.compact}
              </button>
            </div>
          </SettingSection>
          <SettingSection value="engine" title={text.settingsEngine}>
            <p className="break-all font-mono text-sm">
              {installed ?? ENGINE_IDENTITY} · {ENGINE_COMMIT}
            </p>
            <p className="mt-2 text-sm text-muted">{text.ceilingBody}</p>
          </SettingSection>
          <SettingSection value="data" title={text.settingsData}>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                className="min-h-11 rounded-lg px-3 text-sm text-muted hover:bg-white/10"
                onClick={() => downloadText("genesis-chats.json", JSON.stringify(threads, null, 2), "application/json")}
              >
                {text.exportAll}
              </button>
              <button
                type="button"
                className="min-h-11 rounded-lg px-3 text-sm text-bad hover:bg-white/10"
                onClick={() => {
                  if (window.confirm(text.clearChats)) clearChats();
                }}
              >
                {text.clearChats}
              </button>
            </div>
          </SettingSection>
        </Accordion.Root>
      </div>
    </section>
  );
}

export function NewRunDialog({ onClose }: { onClose: () => void }) {
  const lang = useBench((state) => state.settings.lang);
  const host = useBench((state) => state.host);
  const launchJob = useBench((state) => state.launchJob);
  const text = t(lang);
  const allowedCores: number[] = (host?.allowedCpuIds ?? host?.allowed_cpu_ids ?? (
    Array.from({ length: Math.max(1, host?.cores ?? 4) }, (_, index) => index)
  ));
  const cores = allowedCores.length;
  const opened = pinPreset("smoke", allowedCores);
  const [kind, setKind] = useState<RunInput["kind"]>("engine");
  const [preset, setPreset] = useState<RunInput["preset"]>("smoke");
  const [seedsText, setSeedsText] = useState(opened.seedsText);
  const [generations, setGenerations] = useState(opened.generations);
  const [workers, setWorkers] = useState(opened.workers);
  const [picked, setPicked] = useState<number[]>(opened.cores);
  const [gateFile, setGateFile] = useState<string>(GATE_FILES[0].file);
  const [experiment, setExperiment] = useState("T01");
  const [arm, setArm] = useState("");
  const pilotArms: Record<string, string[]> = {
    T06: ["TRUE_KNOWLEDGE", "SHUFFLED_LEDGER"],
    T07: ["VALID_TRANSFER", "NO_TRANSFER"],
    T08: ["ADF_ON", "ADF_OFF"],
    T09: ["UNIFORM"],
    T10: ["SHOCK", "NO_SHOCK"],
    T12: ["MAJORITY", "SINGLE_SENSOR"],
  };
  const [scriptName, setScriptName] = useState("check.py");
  const [title, setTitle] = useState("");
  const [track, setTrack] = useState<NonNullable<RunInput["track"]>>("engine");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    ref.current?.showModal();
  }, []);

  return (
    <dialog
      ref={ref}
      aria-labelledby="new-run-dialog-title"
      className="m-auto w-[min(100%,36rem)] max-w-full overflow-hidden rounded-2xl bg-[#101218] text-fg backdrop:bg-black/70 outline-none focus:outline-none"
      onClose={onClose}
    >
      <form
        className="grid max-h-[min(100dvh,40rem)] grid-rows-[minmax(0,1fr)_auto] outline-none focus:outline-none"
        onSubmit={async (event) => {
          event.preventDefault();
          const effectiveKind = track === "contracts" ? "gates" : kind;
          const effectiveGate = gateFile;
          const message = validate(
            { title, kind: effectiveKind, preset, seedsText, generations, workers, cores: picked, gateFile: effectiveGate, scriptName, track },
            text,
          );
          if (message) {
            setError(message);
            return;
          }
          setBusy(true);
          try {
            const id = await launchJob({
              title,
              kind: effectiveKind,
              preset,
              seedsText,
              generations,
              workers,
              cores: picked,
              gateFile: effectiveGate,
              scriptName: effectiveKind === "script" ? scriptName : undefined,
              experiment: track === "reference" ? experiment : undefined,
              arm: track === "reference" ? arm || undefined : undefined,
              track,
            });
            if (!id) {
              setError(text.errorSeeds);
              setBusy(false);
              return;
            }
            ref.current?.close();
          } catch (err: unknown) {
            setError(err instanceof Error ? err.message : String(err));
            setBusy(false);
          }
        }}
      >
        <div className="flex min-h-0 flex-col gap-3 overflow-y-auto px-5 pt-5 outline-none focus:outline-none">
        <h2 id="new-run-dialog-title" className="text-lg font-medium">{text.newRun}</h2>
        <p className="text-sm text-muted">{text.formHint}</p>
        <label className="text-sm text-muted">
          {text.title}
          <input value={title} onChange={(event) => setTitle(event.target.value)} className="mt-1 min-h-11 w-full rounded-lg bg-white/5 px-3 text-fg" />
        </label>
        <label className="text-sm text-muted">
          {text.kind}
          <select value={kind} onChange={(event) => setKind(event.target.value as RunInput["kind"])} className="mt-1 min-h-11 w-full rounded-lg border border-white/10 appearance-none bg-[#181a20] px-3 py-2 pe-8 text-sm text-fg outline-none bg-[url('data:image/svg+xml;charset=US-ASCII,%3Csvg%20width%3D%2224%22%20height%3D%2224%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3Cpath%20d%3D%22M7%2010L12%2015L17%2010%22%20stroke%3D%22%23a1a1aa%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%2F%3E%3C%2Fsvg%3E')] bg-[position:right_0.5rem_center] rtl:bg-[position:left_0.5rem_center] bg-no-repeat bg-[length:1.25em_1.25em] transition-colors hover:border-white/20 focus:border-blue-500/50 focus:ring-2 focus:ring-blue-500/20 [color-scheme:dark]">
            <option value="engine" className="bg-[#181a20] text-fg">{text.engine}</option>
            <option value="gates" className="bg-[#181a20] text-fg">{text.gateKind}</option>
            <option value="script" className="bg-[#181a20] text-fg">{text.scriptKind}</option>
          </select>
        </label>
        <div>
          <p className="text-sm text-muted">{text.track}</p>
          <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-3">
            {(
              [
                ["engine", text.trackEngine],
                ["reference", text.trackReference],
                ["contracts", text.trackContracts],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                type="button"
                className={cn("min-h-11 rounded-lg px-3 text-start text-sm", track === id ? "bg-white/10 text-fg" : "bg-white/5 text-muted")}
                onClick={() => {
                  setTrack(id);
                  if (id === "contracts") setKind("gates");
                  else setKind("engine");
                }}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        {track === "reference" && (
          <label className="text-sm text-muted">
            REFERENCE PILOT
            <span className="mt-1 block text-xs text-subtle">
              {lang === "fa"
                ? "پایلوت مرجع: مدل مرجع مستقل اجرا می‌شود، نه اجرای کامل GenesisEngine."
                : "Reference pilot: runs a standalone reference model, not a full GenesisEngine run."}
            </span>
            <select
              className="mt-1 block min-h-11 w-full rounded-lg border border-white/10 bg-[#181a20] px-3 py-2 text-sm text-fg"
              value={experiment}
              onChange={(event) => {
                setExperiment(event.target.value);
                setArm("");
              }}
            >
              {["T01", "T02", "T03", "T04", "T05", ...Object.keys(pilotArms)].map((id) => (
                <option key={id} value={id} className="bg-[#181a20] text-fg">
                  {id}
                </option>
              ))}
            </select>
            {pilotArms[experiment] && (
              <select
                aria-label="Reference arm"
                className="mt-2 block min-h-11 w-full rounded-lg border border-white/10 bg-[#181a20] px-3 py-2 text-sm text-fg"
                value={arm || pilotArms[experiment][0]}
                onChange={(event) => setArm(event.target.value)}
              >
                {pilotArms[experiment].map((name) => (
                  <option key={name} value={name} className="bg-[#181a20] text-fg">
                    {name}
                  </option>
                ))}
              </select>
            )}
          </label>
        )}
        {track !== "contracts" && kind === "engine" ? (
          <>
            <div>
              <p className="text-sm text-muted">{text.preset}</p>
              <div className="mt-2 grid grid-cols-2 gap-2">
                {(["smoke", "standard", "overnight", "expedition", "custom"] as const).map((id) => (
                  <button
                    key={id}
                    type="button"
                    className={cn("min-h-11 rounded-lg px-3 text-start text-sm", preset === id ? "bg-white/10 text-fg" : "bg-white/5 text-muted")}
                    onClick={() => {
                      setPreset(id);
                      if (id === "custom") return;
                      const next = pinPreset(id, allowedCores);
                      setSeedsText(next.seedsText);
                      setGenerations(next.generations);
                      setWorkers(next.workers);
                      setPicked(next.cores);
                    }}
                  >
                    {id}
                  </button>
                ))}
              </div>
            </div>
            <label className="text-sm text-muted">
              {text.seeds}
              <input
                value={seedsText}
                onChange={(event) => {
                  setPreset("custom");
                  setSeedsText(event.target.value);
                }}
                className="mt-1 min-h-11 w-full rounded-lg bg-white/5 px-3"
              />
            </label>
            <label className="text-sm text-muted">
              {text.generations}
              <input
                type="number"
                min={2}
                value={generations}
                onChange={(event) => {
                  setPreset("custom");
                  setGenerations(Number(event.target.value));
                }}
                className="mt-1 min-h-11 w-full rounded-lg bg-white/5 px-3"
              />
            </label>
          </>
        ) : null}
        {kind === "gates" ? (
          <label className="text-sm text-muted">
            {text.gateKind}
            <select value={gateFile} onChange={(event) => setGateFile(event.target.value)} className="mt-1 min-h-11 w-full rounded-lg border border-white/10 appearance-none bg-[#181a20] px-3 py-2 pe-8 text-sm text-fg outline-none bg-[url('data:image/svg+xml;charset=US-ASCII,%3Csvg%20width%3D%2224%22%20height%3D%2224%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3Cpath%20d%3D%22M7%2010L12%2015L17%2010%22%20stroke%3D%22%23a1a1aa%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%2F%3E%3C%2Fsvg%3E')] bg-[position:right_0.5rem_center] rtl:bg-[position:left_0.5rem_center] bg-no-repeat bg-[length:1.25em_1.25em] transition-colors hover:border-white/20 focus:border-blue-500/50 focus:ring-2 focus:ring-blue-500/20 [color-scheme:dark]">
              {GATE_FILES.map((gate) => (
                <option key={gate.file} value={gate.file} className="bg-[#181a20] text-fg">
                  {gate.file}
                </option>
              ))}
            </select>
          </label>
        ) : null}
        {kind === "script" ? (
          <div className="flex flex-col gap-3">
            <label className="text-sm text-muted">
              {text.scriptName}
              <input value={scriptName} onChange={(event) => setScriptName(event.target.value)} className="mt-1 min-h-11 w-full rounded-lg bg-white/5 px-3" />
            </label>
            <label className="text-sm text-muted">
              {text.upload}
              <input
                type="file"
                accept=".py,text/x-python"
                className="mt-2 block w-full min-w-0 cursor-pointer rounded-xl border border-white/10 bg-[#101218] px-3 py-2 text-sm text-muted transition-colors hover:border-white/20 hover:bg-[#181a20] focus:outline-none focus:ring-2 focus:ring-blue-500/20 file:me-4 file:cursor-pointer file:rounded-lg file:border-0 file:bg-white/10 file:px-3 file:py-1 file:text-sm file:font-medium file:text-fg file:transition-colors hover:file:bg-white/20"
                onChange={async (event) => {
                  const file = event.target.files?.[0];
                  if (!file) return;
                  setScriptName(file.name);
                  // Just set the name since launchJob expects scriptName.
                  // Store logic handles if it needs to upload body somewhere else.
                }}
              />
            </label>
          </div>
        ) : null}
        <label className="text-sm text-muted">
          {text.workers}
          <input
            type="number"
            min={1}
            max={cores}
            value={workers}
            onChange={(event) => setWorkers(Number(event.target.value))}
            className="mt-1 min-h-11 w-full rounded-lg bg-white/5 px-3"
          />
        </label>
        <div>
          <p className="text-sm text-muted">{text.cores}</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {allowedCores.map((coreId) => {
              const on = picked.includes(coreId);
              return (
                <button
                  key={coreId}
                  type="button"
                  aria-pressed={on}
                  className={cn("h-11 w-11 rounded-lg text-sm", on ? "bg-white/10 text-fg" : "bg-white/5 text-muted")}
                  onClick={() => {
                    if (on && picked.length === 1) return;
                    const next = on ? picked.filter((core) => core !== coreId) : [...picked, coreId].sort((a, b) => a - b);
                    setPicked(next);
                    setWorkers((count) => Math.max(1, Math.min(count, next.length, cores)));
                  }}
                >
                  {coreId}
                </button>
              );
            })}
          </div>
        </div>
        </div>
        <div className="flex shrink-0 flex-col gap-2 border-t border-white/10 px-5 py-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
          {error ? (
            <p className="text-sm text-bad" role="alert">
              {error}
            </p>
          ) : null}
          <div className="flex justify-end gap-2">
            <button type="button" className="min-h-11 rounded-lg px-3 text-sm" onClick={() => ref.current?.close()}>
              {text.cancel}
            </button>
            <button
              type="submit"
              disabled={busy}
              className="min-h-11 rounded-lg bg-fg px-4 text-sm font-medium text-bg disabled:opacity-50"
            >
              {busy ? "..." : text.create}
            </button>
          </div>
        </div>
      </form>
    </dialog>
  );
}

export function LogRail({ filterId = "log-filter" }: { filterId?: string }) {
  const lang = useBench((state) => state.settings.lang);
  const follow = useBench((state) => state.settings.followLog);
  const job = useBench((state) => state.jobs.find((item) => item.id === state.selectedJobId) ?? null);
  const text = t(lang);
  const [filter, setFilter] = useState("");
  const [pinned, setPinned] = useState(true);
  const pinnedRef = useRef(true);
  const seenJob = useRef<string | null | undefined>(undefined);
  const scroller = useRef<HTMLDivElement>(null);
  const logs = job?.logs;
  const needle = filter.trim().toLowerCase();
  const shown: { line: string; index: number }[] = [];
  const source = logs ?? [];
  for (let index = 0; index < source.length; index += 1) {
    const line = source[index] ?? "";
    if (line.toLowerCase().includes(needle)) shown.push({ line, index });
  }

  useLayoutEffect(() => {
    const node = scroller.current;
    if (!node) return;
    const id = job?.id ?? null;
    if (seenJob.current !== id) {
      seenJob.current = id;
      if (follow) pinnedRef.current = true;
    }
    if (follow && pinnedRef.current) {
      node.scrollTop = node.scrollHeight;
      setPinned(true);
      return;
    }
    const near = node.scrollHeight - node.scrollTop - node.clientHeight <= 48;
    pinnedRef.current = near;
    setPinned(near);
  }, [follow, job?.id, logs, needle]);

  return (
    <aside className="flex h-full min-h-0 flex-col bg-transparent">
      <div className="flex items-center justify-between gap-2 px-3 py-2">
        <div className="min-w-0">
          <h2 className="truncate text-sm font-medium">{text.log}</h2>
          <p className="truncate text-xs text-subtle">{job ? job.title : "—"}</p>
        </div>
        <button
          type="button"
          className="min-h-11 shrink-0 rounded-lg px-3 text-sm text-muted hover:bg-white/10"
          onClick={() => {
            const node = scroller.current;
            if (!node) return;
            node.scrollTop = node.scrollHeight;
            pinnedRef.current = true;
            setPinned(true);
          }}
        >
          {pinned && follow ? text.follow : text.jump}
        </button>
      </div>
      <div className="px-3 pb-2">
        <div className="flex items-baseline justify-between gap-2">
          <label htmlFor={filterId} className="text-xs text-subtle">
            {text.filter}
          </label>
          <span className="text-xs text-subtle">
            {shown.length}/{source.length}
          </span>
        </div>
        <input
          id={filterId}
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
          className="mt-1 min-h-11 w-full rounded-lg bg-white/5 px-3 text-sm text-fg outline-none"
        />
      </div>
      <div
        ref={scroller}
        role="log"
        aria-live="polite"
        aria-relevant="additions"
        aria-label={text.log}
        onScroll={(event) => {
          const node = event.currentTarget;
          const near = node.scrollHeight - node.scrollTop - node.clientHeight <= 48;
          if (near === pinnedRef.current) return;
          pinnedRef.current = near;
          setPinned(near);
        }}
        className="min-h-0 flex-1 overflow-auto px-3 pb-4 font-mono text-xs leading-relaxed [overflow-anchor:none]"
      >
        {job && shown.length === 0 && needle ? (
          <p className="py-1 text-muted">{lang === "fa" ? "خطی نیست" : "No lines"}</p>
        ) : null}
        {shown.map((item) => (
          <p key={item.index} className="py-1 text-muted">
            {item.line}
          </p>
        ))}
      </div>
    </aside>
  );
}

function Reveal({ text, active }: { text: string; active: boolean }) {
  const words = useMemo(() => text.split(/(\s+)/), [text]);
  const [wordCount, setWordCount] = useState(active ? 0 : words.length);

  useEffect(() => {
    if (!active) {
      setWordCount(words.length);
      return;
    }
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setWordCount(words.length);
      return;
    }
    setWordCount(0);
    const interval = setInterval(() => {
      setWordCount((prev) => {
        if (prev >= words.length) {
          clearInterval(interval);
          return words.length;
        }
        return prev + 1;
      });
    }, 28);
    return () => clearInterval(interval);
  }, [words, active]);

  return <>{words.slice(0, wordCount).join("")}</>;
}

function Status({ job }: { job: Job }) {
  const lang = useBench((state) => state.settings.lang);
  const text = t(lang);
  const isTransitioning =
    job.snapshot?.state === "PAUSING" ||
    job.pendingAction === "pause" ||
    job.snapshot?.state === "RESUMING" ||
    job.pendingAction === "resume" ||
    job.snapshot?.state === "STOPPING" ||
    job.pendingAction === "stop";
  const tone =
    job.status === "failed" || job.status === "stopped"
      ? "text-bad"
      : isTransitioning
        ? "text-warn"
        : job.status === "running"
          ? "text-ok"
          : job.status === "paused"
            ? "text-warn"
            : "text-muted";
  return <span role="status" aria-live="polite" className={cn("shrink-0 text-xs font-medium", tone)}>{labelStatus(text, job.status, job.snapshot?.state, job.pendingAction)}</span>;
}

function Stat({ k, v }: { k: string; v: string }) {
  return (
    <div className="min-w-0 bg-bg px-3 py-2">
      <dt className="text-xs text-subtle">{k}</dt>
      <dd className="mt-0.5 min-w-0 break-words font-mono text-sm">{v}</dd>
    </div>
  );
}

function SeedMatrix({ job }: { job: Job }) {
  const text = t(useBench((state) => state.settings.lang));
  const slots = seedSlots(job);
  return (
    <div>
      <p className="mb-2 text-xs text-subtle">{text.seedMatrix} · {job.isDemo ? "Synthetic preview" : "Recorded per-seed observations"}</p>
      <div className="grid max-h-56 grid-cols-2 gap-2 overflow-auto sm:grid-cols-3">
        {slots.map((slot) => (
          <div key={slot.seed} className="rounded-xl bg-bg px-3 py-2">
            <div className="flex items-baseline justify-between gap-2">
              <span className="font-mono text-sm">{slot.seed}</span>
              <span className="text-xs text-muted">
                {slot.state === "unknown" ? "No per-seed telemetry" : slot.state === "observed" ? "Observed" : slot.state === "done" ? text.seedDone : slot.state === "active" ? text.seedActive : text.seedIdle}
              </span>
            </div>
            <p className="mt-1 truncate font-mono text-xs text-subtle">
              {slot.arm} · {slot.done}/{slot.total}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}

function TelemetryMetricsTable({ job }: { job: Job }) {
  const lang = useBench((state) => state.settings.lang);
  const execution = job.execution;
  const summary =
    execution?.summary && typeof execution.summary === "object"
      ? (execution.summary as Record<string, unknown>)
      : null;
  const metrics =
    execution?.metrics && typeof execution.metrics === "object"
      ? (execution.metrics as Record<string, unknown>)
      : null;

  if (!execution && !job.snapshot && !job.telemetry?.length) return null;

  const nested = summary?.summary_metrics && typeof summary.summary_metrics === "object" ? summary.summary_metrics as Record<string, unknown> : {};
  const latest = job.telemetry?.at(-1);
  const secondary = latest?.secondary_metrics && typeof latest.secondary_metrics === "object" ? latest.secondary_metrics as Record<string, unknown> : {};
  const primary = typeof latest?.primary_metric_name === "string" ? {[latest.primary_metric_name]:latest.primary_metric_value} : {};
  const raw = { ...execution, ...metrics, ...summary, ...nested, ...secondary, ...primary };
  const rows: { label: string; value: string }[] = Object.entries(raw)
    .filter(([key, value]) => !["complete", "red_queen_proved", "major_transition_proved", "open_ended_intelligence_proved"].includes(key) && (typeof value === "number" || typeof value === "boolean" || typeof value === "string"))
    .map(([key, value]) => ({ label: key.replaceAll("_", " "), value: typeof value === "number" ? (Number.isFinite(value) ? (Number.isInteger(value) ? String(value) : value.toPrecision(6)) : "—") : String(value) }));

  if (job.snapshot?.progress) {
    rows.push({
      label: "Snapshot Progress",
      value: `${job.snapshot.progress.done} / ${job.snapshot.progress.total} (${job.snapshot.progress.stage})`,
    });
  }

  const hasAnyMetric = rows.some((r) => r.value !== "—");
  if (!hasAnyMetric && !job.snapshot) return null;

  return (
    <div className="rounded-xl border border-white/5 bg-white/[0.02] p-3 text-xs">
      <div className="mb-2 flex items-center justify-between">
        <span className="font-semibold text-fg">
          {lang === "fa" ? "سنجش‌های خام تله‌متری (Raw Telemetry)" : "Raw Telemetry & Metric Summary"}
        </span>
        <span className="font-mono text-[10px] text-subtle">Recorded fields · no inferred values</span>
      </div>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {rows.map((row) => (
          <div key={row.label} className="rounded-lg bg-bg/80 px-2.5 py-1.5">
            <div className="text-[11px] text-subtle">{row.label}</div>
            <div className="font-mono text-xs font-medium text-fg">{row.value}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

function SettingSection({ value, title, children }: { value: string; title: string; children: ReactNode }) {
  return (
    <Accordion.Item value={value} className="min-w-0 overflow-hidden rounded-2xl bg-white/5">
      <Accordion.Header>
        <Accordion.Trigger className="group flex min-h-11 w-full items-center justify-between gap-3 px-4 py-2 text-start text-sm font-medium hover:bg-white/10">
          <span className="min-w-0">{title}</span>
          <ChevronDown className="h-4 w-4 shrink-0 text-subtle transition-transform duration-200 group-data-[state=open]:rotate-180" aria-hidden />
        </Accordion.Trigger>
      </Accordion.Header>
      <Accordion.Content className="px-4 pb-4">{children}</Accordion.Content>
    </Accordion.Item>
  );
}

function kindLabel(text: ReturnType<typeof t>, job: Job) {
  if (job.kind === "gates") return job.gateFile ?? text.trackContracts;
  if (job.kind === "script") return job.scriptName || text.scripts;
  return job.isFrontierReference || job.engineBackend === "reference" ? text.trackReference : job.engineBackend === "genesis_engine" || job.isDemo ? text.trackEngine : "Backend not recorded";
}

function dotClass(status: JobStatus, snapshotState?: string, pendingAction?: string | null) {
  if (snapshotState === "PAUSING" || pendingAction === "pause" || snapshotState === "RESUMING" || pendingAction === "resume") return "bg-warn live-dot";
  if (snapshotState === "STOPPING" || pendingAction === "stop") return "bg-bad live-dot";
  if (status === "running") return "bg-ok live-dot";
  if (status === "paused") return "bg-warn";
  if (status === "failed" || status === "stopped") return "bg-bad";
  return "bg-subtle";
}

function labelStatus(text: ReturnType<typeof t>, status: JobStatus, snapshotState?: string, pendingAction?: string | null) {
  if (pendingAction === "restart") return "Starting a fresh replay…";
  if (pendingAction === "delete") return "Deleting…";
  if (snapshotState === "PAUSING" || pendingAction === "pause") return text.statusPausing;
  if (snapshotState === "RESUMING" || pendingAction === "resume") return text.statusResuming;
  if (snapshotState === "STOPPING" || pendingAction === "stop") return text.statusStopping;
  if (status === "queued") return text.statusQueued;
  if (status === "running") return text.statusRunning;
  if (status === "paused") return text.statusPaused;
  if (status === "stopped") return text.statusStopped;
  if (status === "archived") return text.statusArchived;
  return text.statusFailed;
}

function smokeInput(): RunInput {
  const smoke = pinPreset("smoke", 4);
  return {
    title: "Smoke",
    kind: "engine",
    preset: "smoke",
    seedsText: smoke.seedsText,
    generations: smoke.generations,
    workers: smoke.workers,
    cores: smoke.cores,
  };
}

function pinPreset(id: Exclude<PresetId, "custom">, hostCores: number | number[]) {
  const spec = PRESETS[id];
  const available: number[] = Array.isArray(hostCores)
    ? (hostCores.length > 0 ? hostCores : [0])
    : Array.from({ length: Math.max(1, hostCores) }, (_, index) => index);
  const pinned = spec.cores.filter((core) => available.includes(core));
  const nextCores = pinned.length > 0 ? pinned : [available[0] ?? 0];
  return {
    seedsText: spec.seeds.join(", "),
    generations: spec.generations,
    workers: Math.max(1, Math.min(spec.workers, nextCores.length, available.length)),
    cores: nextCores,
  };
}

function validate(input: RunInput, text: ReturnType<typeof t>) {
  if (input.cores.length < 1) return text.errorCores;
  if (!Number.isInteger(input.workers) || input.workers < 1 || input.workers > input.cores.length) {
    return text.errorWorkers;
  }
  if (input.kind === "script" && !/^[\w.-]+\.py$/.test(input.scriptName ?? "")) return text.errorScript;
  if (input.kind === "engine" && input.track !== "contracts") {
    if (!Number.isInteger(input.generations) || input.generations < 2) return text.errorGen;
    const parts = input.seedsText.split(/[\s,]+/).filter(Boolean).map(Number);
    if (parts.length === 0 || parts.some((seed) => !Number.isInteger(seed) || seed < 0) || new Set(parts).size !== parts.length) {
      return text.errorSeeds;
    }
  }
  return "";
}

function downloadJob(job: Job) {
  if (job.isDemo) {
    saveBlob(artifactZip(job), `${job.id}.zip`);
    return;
  }
  const link = document.createElement("a");
  link.href = `/api/runs/${encodeURIComponent(job.id)}/zip`;
  link.download = `${job.id}.zip`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

function saveBlob(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

export function HelpDialog({ onClose }: { onClose: () => void }) {
  const lang = useBench((state) => state.settings.lang);
  const text = t(lang);
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  const sections = [text.helpRuns, text.helpGates, text.helpScripts, text.helpZip, text.helpHost, text.claim];
  return (
    <dialog
      ref={ref}
      className="m-auto w-[min(100%,36rem)] max-h-[min(100dvh,40rem)] max-w-full overflow-auto rounded-2xl bg-[#101218] px-5 py-5 text-fg backdrop:bg-black/70"
      onClose={onClose}
    >
      <h2 className="text-lg font-medium">{text.helpTitle}</h2>
      <div className="mt-4 flex flex-col gap-3">
        {sections.map((section) => (
          <p key={section} className="text-sm text-muted">
            {section}
          </p>
        ))}
      </div>
      <div className="mt-4 flex justify-end">
        <button type="button" className="min-h-11 rounded-lg bg-fg px-4 text-sm text-bg" onClick={() => ref.current?.close()}>
          {text.close}
        </button>
      </div>
    </dialog>
  );
}

function downloadText(name: string, body: string, type: string) {
  const blob = new Blob([body], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}


export function HomeView() {
  const lang = useBench((state) => state.settings.lang);
  const setView = useBench((state) => state.setView);
  const send = useBench((state) => state.send);
  const ensureThread = useBench((state) => state.ensureThread);
  const openThread = useBench((state) => state.openThread);
  const jobs = useBench((state) => state.jobs);
  const host = useBench((state) => state.host);
  const text = t(lang);
  const model = useBench((state) => state.settings.model ?? "local-analyst");
  const setSettings = useBench((state) => state.setSettings);

  const [draft, setDraft] = useState("");
  
  const submit = () => {
    if (!draft.trim()) return;
    const threadId = "chat-" + Date.now().toString();
    ensureThread(threadId, draft.slice(0, 30), null);
    openThread(threadId);
    send(threadId, draft);
    setDraft("");
    setView("chat");
  };

  const prompts = lang === "fa" ? [
    "وضعیت و سلامت بورد",
    "تحلیل پیشرفت ۸ چالش فرانتیر",
    "معادله پرایس و انتخاب چندسطحی",
    "آستانه خطای شبه‌گونه‌های ایگن"
  ] : [
    "Board & hardware telemetry",
    "Audit live 8 frontier challenges",
    "Price equation & MLS breakdown",
    "Eigen quasispecies catastrophe threshold"
  ];

  const activeCount = jobs.filter((j) => j.status === "running").length;
  const archivedCount = jobs.filter((j) => j.status === "archived").length;

  return (
    <div className="flex h-full flex-col items-center justify-center p-4">
      <div className="w-full max-w-3xl text-center">
        <h1 className="mb-4 text-4xl font-bold tracking-tight text-fg">
          {lang === "fa" ? "دستیار هوشمند تحلیل فرگشت جنسیس" : "CodonTrace Genesis AI Assistant"}
        </h1>
        <p className="mb-8 text-lg text-subtle">
          {lang === "fa" 
            ? "از دستیار هوشمند برای تحلیل زنده شبیه‌سازی‌ها، بررسی لاگ‌ها، و درک عمیق‌تر مفاهیم زیست‌شناسی تکاملی کمک بگیرید." 
            : "Use the AI assistant to analyze live simulations, inspect logs, and gain deeper insights into evolutionary biology concepts."}
        </p>

        <div className="mb-12 flex justify-center">
          <div className="flex items-center gap-2 rounded-full border border-line bg-surface/50 px-4 py-2 text-sm text-muted">
            <div className={cn("h-2 w-2 rounded-full", host ? "bg-emerald-500" : "bg-amber-500")} />
            {lang === "fa" 
              ? `${activeCount} چالش فعال | ${archivedCount} تکمیل‌شده | ${host ? (host.platform === "linux" ? `بورد آنلاین (${host.load1} بار پردازش)` : `میزبان ویندوز`) : "در حال اتصال..."}`
              : `${activeCount} active challenges | ${archivedCount} completed | ${host ? (host.platform === "linux" ? `Board online (${host.load1} load)` : `Windows host`) : "Connecting..."}`}
          </div>
        </div>

        <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-2">
          {prompts.map((p, i) => (
            <button 
              key={i} 
              onClick={() => {
                const threadId = "chat-" + Date.now().toString() + i;
                ensureThread(threadId, p.slice(0, 30), null);
                openThread(threadId);
                send(threadId, p);
                setView("chat");
              }}
              className="flex items-center justify-center rounded-xl border border-line bg-surface p-4 text-sm font-medium text-muted transition-colors hover:bg-white/5 hover:text-fg"
            >
              {p}
            </button>
          ))}
        </div>

        <form 
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
          className="mx-auto w-full rounded-2xl bg-white/5 p-2"
        >
          <textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder={text.placeholder}
            rows={1}
            onKeyDown={(event) => {
              if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing || event.keyCode === 229) return;
              event.preventDefault();
              submit();
            }}
            className="max-h-40 min-h-11 w-full resize-none overflow-y-auto bg-transparent px-3 py-2 text-fg outline-none placeholder:text-subtle"
          />
          <div className="flex items-center gap-2 ps-1">
            <ChatModelSelect model={model} text={text} onModel={(m) => setSettings({ model: m })} />
            <button
              type="submit"
              disabled={!draft.trim()}
              className="ms-auto grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-fg text-bg disabled:opacity-50"
              aria-label={text.send}
            >
              <ArrowUp className="h-5 w-5 stroke-[3]" />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}







