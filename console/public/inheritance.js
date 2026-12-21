"use strict";
const $ = (id) => document.getElementById(id),
  num = (id) => $(id).valueAsNumber;
const names = {
  fixed: "ثابت با هزینه",
  learn: "یادگیری فردی",
  carry: "پیام والد",
  scrambled: "پیام جابه‌جا",
  writeback: "بازنویسی",
  shuffled_edits: "ویرایش تصادفی",
};
function budget() {
  const n = num("population") * num("generations") * num("count"),
    limit = $("trace").checked ? 5000 : 50000;
  $("budget").textContent =
    "جایگاه در هر گروه " +
    n +
    " از " +
    limit +
    (n > limit ? " · تعداد را کم کنید یا ثبت تولد را بردارید." : "");
  $("go").disabled = n > limit || num("seed") + num("count") > 2147483648;
}
$("design").oninput = budget;
budget();
async function api(body) {
  const headers = { "Content-Type": "application/json" };
  if ($("token").value) headers.Authorization = "Bearer " + $("token").value;
  const response = await fetch("/api/studio", {
    method: "POST",
    headers,
    body: JSON.stringify(body),
  });
  const value = await response.json();
  if (!response.ok)
    throw Error(
      {
        403: "توکن اتصال را بررسی کن.",
        409: "آزمایش دیگری در حال اجراست.",
        404: "این اجرا دیگر روی سرور نیست.",
      }[response.status] || value.error,
    );
  return value;
}
function row(id, values) {
  const tr = $(id).insertRow();
  for (const v of values) tr.insertCell().textContent = v;
}
function render(raw) {
  const r = JSON.parse(raw),
    n = r.blocks.length;
  $("info").textContent =
    $("habitat").selectedOptions[0].text +
    " · " +
    n +
    " تکرار · " +
    r.plan.generations +
    " نسل";
  $("raw").value = raw;
  $("arms").replaceChildren();
  $("pairs").replaceChildren();
  for (const [key, name] of Object.entries(names)) {
    const runs = r.blocks.map((b) => b[key]),
      sum = (f) => runs.reduce((a, x) => a + f(x), 0),
      total = (k) => sum((x) => x.rows.reduce((a, y) => a + y[k], 0));
    row("arms", [
      name,
      (sum((x) => x.food_per_slot) / n).toFixed(3),
      (sum((x) => x.final) / n).toFixed(2),
      sum((x) => Number(x.final > 0)) + "/" + n,
      total("edits"),
      total("sent"),
    ]);
  }
  for (const v of r.comparisons)
    row("pairs", [
      names[v.a] + " منهای " + names[v.b],
      v.mean.toFixed(3),
      v.mcse == null ? "—" : v.mcse.toFixed(3),
    ]);
  $("slider").max = r.plan.generations;
  $("slider").value = r.plan.generations;
  $("slider").oninput = () => {
    const g = num("slider");
    $("generation").textContent = g + " از " + r.plan.generations;
    $("history").replaceChildren();
    for (const [key, name] of Object.entries(names)) {
      const means = ["children", "roots", "switched"].map((field) =>
        (
          r.blocks.reduce((a, b) => a + (b[key].rows[g - 1]?.[field] ?? 0), 0) /
          n
        ).toFixed(2),
      );
      row("history", [name, ...means]);
    }
  };
  $("slider").oninput();
  $("results").hidden = false;
}
$("save").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([$("raw").value], { type: "application/json" }),
  );
  a.download = "inheritance.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
};
let id;
const statusText = (t) => ($("status").textContent = t);
$("stop").onclick = async () => {
  try {
    await api({ action: "cancel", id });
  } catch (e) {
    statusText(e.message);
  }
};
$("design").onsubmit = async (e) => {
  e.preventDefault();
  const plan = {
    version: "inheritance-1",
    habitat: $("habitat").value,
    seeds: Array.from({ length: num("count") }, (_, i) => num("seed") + i),
    trace: $("trace").checked,
  };
  for (const k of [
    "generations",
    "population",
    "noise",
    "mutation",
    "harvest",
    "fee",
  ])
    plan[k] = num(k);
  $("go").disabled = $("inputs").disabled = $("results").hidden = true;
  statusText("شروع آزمایش…");
  try {
    id = (await api({ action: "start", plan })).id;
    $("stop").hidden = false;
    for (;;) {
      const r = await api({ action: "poll", id });
      if (r.state === "complete") {
        render(r.report);
        statusText("گزارش آماده است.");
        break;
      }
      if (r.state !== "running") {
        statusText(
          r.state === "cancelled"
            ? "متوقف شد."
            : "اجرا کامل نشد. " + (r.error || r.state),
        );
        break;
      }
      statusText("تکرارهای کامل " + r.done + " از " + plan.seeds.length);
      await new Promise((resolve) => setTimeout(resolve, 500));
    }
  } catch (err) {
    statusText(err.message);
  } finally {
    $("stop").hidden = true;
    $("inputs").disabled = false;
    budget();
  }
};

$("restore").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    if (file.size > 50000000) throw Error();
    const r = JSON.parse(await file.text()),
      p = r.plan;
    if (
      r.schema !== "coupled_v1" ||
      typeof r.trace !== "boolean" ||
      !["stable", "reversal", "alternating"].includes(r.habitat) ||
      !Array.isArray(p.seeds) ||
      !p.seeds.length ||
      !p.seeds.every((v, i) => Number.isInteger(v) && v === p.seeds[0] + i)
    )
      throw Error();
    const fields = {
      population: p.size,
      count: p.seeds.length,
      seed: p.seeds[0],
      generations: p.generations,
      noise: p.noise,
      mutation: p.mutation,
      harvest: p.harvest,
      fee: p.fee,
    };
    for (const [key, v] of Object.entries(fields)) {
      const input = $(key).cloneNode();
      if (!Number.isInteger(v)) throw Error();
      input.value = v;
      if (!input.checkValidity()) throw Error();
    }
    if ($("inputs").disabled) return;
    for (const [key, v] of Object.entries(fields)) $(key).value = v;
    $("trace").checked = r.trace;
    $("habitat").value = r.habitat;
    $("results").hidden = true;
    budget();
    statusText("تنظیمات بازیابی شد. برای بازپخش، اجرا را بزنید.");
  } catch {
    statusText(
      "این گزارش قابل بازیابی نیست. فایل همین صفحه با بذرهای پیاپی را انتخاب کنید.",
    );
  } finally {
    e.target.value = "";
  }
};
