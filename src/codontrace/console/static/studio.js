"use strict";
const $ = (id) => document.getElementById(id);
const fmt = (x) =>
  x == null ? "—" : x.toLocaleString("fa-IR", { maximumFractionDigits: 5 });
const metrics = {
  population: "تعداد اعضای جمعیت",
  runtime: "مجموع ATP اجرایی",
  learning: "مجموع ATP یادگیری",
  resources: "مجموع منابع جهان",
  genotypes: "تعداد ژنوم‌های متفاوت",
  entrants: "ورود اعضا",
  exits: "خروج اعضا",
};
const reducers = {
  last: "مقدار پایانی",
  mean: "میانگین بازه",
  change: "تغییر از ابتدا تا انتهای بازه",
  min: "کمترین مقدار",
  max: "بیشترین مقدار",
  at_least: "سهم زمان در آستانه یا بالاتر",
  at_most: "سهم زمان در آستانه یا پایین‌تر",
};
const common = {
  population: ["جمعیت اولیه", 2, 32, 1],
  ticks: ["تعداد نسل", 1, 100, 1],
  repeats: ["تکرار هر گروه", 1, 30, 1],
  first_seed: ["بذر اول", 1, 2147479552, 1],
};
const params = {
  atp: ["ATP اولیهٔ هر عضو", 0.1, 1000, "any", "بودجهٔ اجرای نخستین نسل"],
  basal: ["هزینهٔ پایه", 0, 100, "any", "ATP مصرفی هر تیک"],
  mutation: ["احتمال جهش هر بیت", 0, 1, "any", "۰٫۰۵ یعنی ۵ درصد"],
  respawn: ["نرخ بازگشت غذا", 0, 1, "any", "بین صفر و یک"],
  share: ["سهم فرزند", 0.01, 0.99, "any", "کسری از انرژی والد"],
  cost: ["هزینهٔ والد", 0, 100, "any", "ATP برای تولیدمثل"],
};
const base = () => ({
  name: "مبنا",
  atp: 14,
  basal: 1.2,
  mutation: 0.05,
  respawn: 0.4,
  share: 0.25,
  cost: 1,
  events: [],
});
const demo = () => ({
  version: "genesis-lab-1",
  question:
    "آیا هزینهٔ پایهٔ کمتر، انرژی اجرایی پایان آزمایش را افزایش می‌دهد؟",
  ticks: 4,
  population: 4,
  repeats: 2,
  first_seed: 47,
  metric: "runtime",
  reducer: "last",
  start: 0,
  threshold: null,
  arms: [base(), { ...base(), name: "هزینهٔ کمتر", basal: 0.5 }],
});
const node = (tag, parent, text) => {
  const d = document.createElement(tag);
  if (text != null) d.textContent = text;
  parent.append(d);
  return d;
};
const row = (p) => {
  const el = node("div", p);
  el.className = "row";
  return el;
};
function button(p, text, fn) {
  const b = node("button", p, text);
  b.type = "button";
  b.onclick = fn;
  return b;
}
function number(p, key, config, v) {
  const [title, min, max, step, hint] = config,
    l = node("label", p, title),
    i = node("input", l);
  Object.assign(i, {
    type: "number",
    required: true,
    min,
    max,
    step,
    value: v,
  });
  i.dataset.key = key;
  if (hint) node("small", l, hint);
  return i;
}
for (const [k, v] of Object.entries(common))
  number($("common"), k, v, 1).id = k;
for (const [id, items] of [
  ["metric", metrics],
  ["reducer", reducers],
])
  for (const [key, val] of Object.entries(items))
    $(id).add(new Option(val, key));
let report = null,
  job = null,
  busy = false;
function eventRow(p, e) {
  const d = node("div", p);
  d.className = "event";
  for (const [k, v] of Object.entries({
    tick: ["پیش از نسل", 1, 100, 1],
    x: ["ستون", 0, 31, 1],
    y: ["ردیف", 0, 3, 1],
    amount: ["غذای جدید", 0, 1000, "any"],
  }))
    number(d, k, v, e[k]);
  button(d, "حذف", () => {
    d.remove();
    update();
  }).className = "danger";
}
function arm(a) {
  const d = node("section", $("arms"));
  d.className = "arm";
  const header = row(d),
    l = node("label", header, "نام گروه"),
    i = node("input", l);
  Object.assign(i, { value: a.name, required: true, maxLength: 48 });
  i.className = "name";
  button(header, "کپی", () => cloneArm(d)).className = "duplicate";
  button(header, "حذف", () => {
    d.remove();
    update();
  }).className = "danger remove";
  const grid = node("div", d);
  grid.className = "cols";
  for (const [key, v] of Object.entries(params)) number(grid, key, v, a[key]);
  const det = node("details", d);
  node("summary", det, "مداخلهٔ زمان‌بندی‌شده در غذا");
  node(
    "small",
    det,
    "مقدار خانه را پیش از شروع نسل تعیین کن. این مقدار جایگزین می‌شود. صفر غذا را حذف می‌کند. مبدأ مختصات صفر است.",
  );
  const list = node("div", det);
  list.className = "events";
  for (const e of a.events) eventRow(list, e);
  det.open = a.events.length > 0;
  button(det, "＋ تعیین زمان و مکان", () => {
    eventRow(list, { tick: 1, x: 0, y: 0, amount: 6 });
    update();
  }).className = "newEvent";
}
const numeric = (p) =>
  Object.fromEntries(
    [...p.querySelectorAll("[data-key]")].map((i) => [
      i.dataset.key,
      i.valueAsNumber,
    ]),
  );
const readArm = (d) => ({
  name: d.querySelector(".name").value.trim(),
  ...numeric(d.querySelector(".cols")),
  events: [...d.querySelectorAll(".event")].map(numeric),
});
function cloneArm(d) {
  const a = readArm(d);
  a.name = "گروه " + fmt($("arms").childElementCount + 1);
  arm(a);
  update();
  $("arms").lastChild.querySelector(".name").select();
}
function read() {
  return {
    version: "genesis-lab-1",
    question: $("question").value.trim(),
    ...numeric($("common")),
    start: $("start").valueAsNumber,
    metric: $("metric").value,
    reducer: $("reducer").value,
    threshold: $("limit").hidden ? null : $("threshold").valueAsNumber,
    arms: [...$("arms").children].map(readArm),
  };
}
function show(p) {
  for (const key of [
    "question",
    "metric",
    "reducer",
    "start",
    ...Object.keys(common),
  ])
    $(key).value = p[key];
  $("threshold").value = p.threshold ?? 3;
  $("arms").replaceChildren();
  p.arms.forEach(arm);
  update();
}
function update() {
  $("result").hidden = true;
  $("state").textContent = "";
  const threshold = $("reducer").value.startsWith("at_");
  $("limit").hidden = !threshold;
  $("threshold").disabled = !threshold;
  $("threshold").required = threshold;
  const p = read(),
    w = p.population < 8 ? 6 : p.population,
    n = p.arms.length * p.repeats;
  $("count").textContent =
    fmt(p.arms.length) +
    " گروه × " +
    fmt(p.repeats) +
    " تکرار = " +
    fmt(n) +
    " اجرا";
  $("world").textContent =
    "جهان " +
    fmt(w) +
    " در ۴ خانه · ستون ۰ تا " +
    fmt(w - 1) +
    " و ردیف ۰ تا ۳";
  $("help").textContent = threshold
    ? "برای هر اجرا نسبت تعداد مشاهده‌های مطابق شرط به کل مشاهده‌های بازه محاسبه می‌شود."
    : "هر اجرا یک نتیجه دارد. تکرارها با بذرهای مشترک بین گروه‌ها مقایسه می‌شوند.";
  $("start").max = p.ticks - Number(p.reducer === "change");
  $("add").disabled = p.arms.length >= 8;
  const warnings = [];
  if (p.repeats === 1)
    warnings.push("برای برآورد خطای معیار، تکرار را بیشتر کن.");
  if (p.arms.length === 1)
    warnings.push("یک گروه برای مشاهده است. برای مقایسه گروه دوم را اضافه کن.");
  const keys = [...Object.keys(params), "events"];
  for (const [j, d] of [...$("arms").children].entries()) {
    const a = p.arms[j];
    d.querySelector(".remove").disabled = j === 0;
    d.querySelector(".duplicate").disabled = p.arms.length >= 8;
    d.querySelector(".newEvent").disabled = a.events.length >= 24;
    d.querySelectorAll("[data-key=tick]").forEach((i) => (i.max = p.ticks));
    d.querySelectorAll("[data-key=x]").forEach((i) => (i.max = w - 1));
    if (!j) continue;
    const changes = keys.filter(
      (k) => JSON.stringify(a[k]) !== JSON.stringify(p.arms[0][k]),
    );
    warnings.push(
      a.name +
        " — " +
        (changes.length
          ? changes.map((k) => params[k]?.[0] ?? "غذا").join("، ")
          : "همسان با مبنا"),
    );
    if (changes.length > 1)
      warnings.push(
        "چند عامل تغییر کرده‌اند. اثر جداگانهٔ هر عامل مشخص نمی‌شود.",
      );
  }
  $("notice").textContent = warnings.join("\n");
  $("notice").hidden = !warnings.length;
  $("error").textContent = "";
}
function validate(p) {
  if (!$("study").reportValidity())
    throw Error("مقادیر مشخص‌شده را در محدودهٔ مجاز وارد کن.");
  if (!p.question || p.arms.some((a) => !a.name))
    throw Error("سؤال و نام گروه‌ها را بنویس.");
  if (new Set(p.arms.map((a) => a.name.toLowerCase())).size !== p.arms.length)
    throw Error("نام گروه‌ها باید متفاوت باشد.");
  if (
    p.arms.some(
      (a) =>
        new Set(a.events.map((e) => [e.tick, e.x, e.y].join())).size !==
        a.events.length,
    )
  )
    throw Error("برای هر خانه در هر نسل یک مقدار تعیین کن.");
  const n = p.arms.length * p.repeats;
  if (n > 60 || n * p.population * p.ticks > 24000)
    throw Error("تعداد نسل‌ها، جمعیت یا تکرارها را کاهش بده.");
  return p;
}
function download(name, data, type = "application/json") {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}
function table(id, head, rows) {
  const t = $(id);
  t.replaceChildren();
  let r = node("tr", node("thead", t));
  for (const h of head) node("th", r, h);
  const body = node("tbody", t);
  for (const cells of rows) {
    r = node("tr", body);
    for (const c of cells) node("td", r, typeof c === "string" ? c : fmt(c));
  }
}
const series = (r) =>
  r.rows.flatMap((a) =>
    a.series.map((v) => [
      a.arm,
      a.seed,
      v.tick,
      ...Object.keys(metrics).map((k) => v[k]),
    ]),
  );
function render(r) {
  report = r;
  $("reportText").hidden = true;
  $("reportText").value = "";
  const p = r.plan;
  $("title").textContent = p.question;
  $("caption").textContent =
    metrics[p.metric] +
    " · " +
    reducers[p.reducer] +
    " · نسل " +
    fmt(p.start) +
    " تا " +
    fmt(p.ticks) +
    " · " +
    fmt(p.repeats) +
    " بذر" +
    (p.reducer.startsWith("at_")
      ? " · آستانه " + fmt(p.threshold) + " · سهم بین صفر و یک"
      : "");
  table(
    "summary",
    ["گروه", "میانگین", "خطای معیار", "اختلاف با مبنا", "خطای اختلاف"],
    r.summary.map((a) => [
      a.name,
      a.score.mean,
      a.score.mcse,
      a.difference?.mean,
      a.difference?.mcse,
    ]),
  );
  table("raw", ["گروه", "بذر", "نسل", ...Object.values(metrics)], series(r));
  $("ph").textContent = r.plan_hash;
  $("rh").textContent = r.report_hash;
  $("axis").textContent = "میانگین " + metrics[p.metric] + " بر حسب نسل";
  const chart = $("chart");
  chart.replaceChildren();
  $("legend").replaceChildren();
  const max = Math.max(...r.summary.flatMap((s) => s.curve), 1);
  function svg(tag, attrs, t) {
    const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (t != null) n.textContent = t;
    chart.append(n);
  }
  for (let i = 0; i <= 4; i++) {
    const y = 215 - i * 47;
    svg("line", { x1: 80, y1: y, x2: 810, y2: y, stroke: "#dce6e1" });
    svg(
      "text",
      { x: 69, y: y + 5, "text-anchor": "end", direction: "ltr" },
      fmt((max * i) / 4),
    );
  }
  for (let i = 0; i <= Math.min(p.ticks, 8); i++) {
    const t = Math.round((i * p.ticks) / Math.min(p.ticks, 8));
    svg(
      "text",
      { x: 80 + (730 * t) / p.ticks, y: 244, "text-anchor": "middle" },
      fmt(t),
    );
  }
  r.summary.forEach((s, i) => {
    const color = [
      "#006f59",
      "#ba4a22",
      "#4c59bc",
      "#903589",
      "#2e7296",
      "#715626",
      "#624e8c",
      "#293943",
    ][i];
    node("b", $("legend"), fmt(i + 1) + " · " + s.name).style.color = color;
    svg("polyline", {
      fill: "none",
      stroke: color,
      "stroke-width": 3,
      "stroke-dasharray": i ? 3 + i * 2 + " 4" : "none",
      points: s.curve
        .map((v, t) => 80 + (730 * t) / p.ticks + "," + (215 - (188 * v) / max))
        .join(" "),
    });
  });
  $("result").hidden = false;
  $("result").focus();
}
let original;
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
const fail = (e) => ($("error").textContent = e.message);
function lock(flag) {
  busy = flag;
  for (const id of ["editor", "save", "go", "open", "blank", "example"])
    $(id).disabled = flag;
  $("progress").hidden = $("stop").hidden = !flag;
}
async function follow(id) {
  job = id;
  sessionStorage.setItem("studioJob", id);
  while (true) {
    const res = await api({ action: "poll", id });
    if (res.state !== "running") {
      sessionStorage.removeItem("studioJob");
      if (res.state === "complete") {
        original = res.report;
        render(JSON.parse(original));
        $("state").textContent = "اجرا کامل شد. گزارش را ذخیره کن.";
      } else if (res.state === "cancelled")
        $("state").textContent = "اجرا متوقف شد. نتیجهٔ ناقص گزارش نشد.";
      else
        throw Error(
          res.state === "timeout"
            ? "مهلت اجرا تمام شد. طرح کوچک‌تری بساز."
            : "اجرا ناموفق بود. " + (res.error || "تنظیمات را بررسی کن."),
        );
      return;
    }
    $("progress").value = res.done;
    $("progress").max = res.total || $("progress").max;
    $("state").textContent =
      "در حال محاسبه · " + fmt(res.done) + " از " + fmt($("progress").max);
    await new Promise((resolve) => setTimeout(resolve, 750));
  }
}
async function run(id) {
  try {
    if (!id) {
      const p = validate(read());
      $("progress").max = p.arms.length * p.repeats;
      $("result").hidden = true;
      $("progress").value = 0;
      $("state").textContent = "در حال آماده‌سازی موتور…";
      lock(true);
      id = (await api({ action: "start", plan: p })).id;
    }
    lock(true);
    await follow(id);
  } catch (e) {
    $("state").textContent = "";
    fail(e);
  } finally {
    job = null;
    lock(false);
  }
}
$("study").onsubmit = (e) => {
  e.preventDefault();
  if (!busy) run(null);
};
$("stop").onclick = async () => {
  if (job)
    try {
      await api({ action: "cancel", id: job });
    } catch (e) {
      fail(e);
    }
};
$("editor").oninput = () => {
  update();
  $("result").hidden = true;
  $("state").textContent = "";
};
$("editor").addEventListener(
  "invalid",
  (e) => {
    const d = e.target.closest("details");
    if (d) d.open = true;
  },
  true,
);
$("add").onclick = () => cloneArm($("arms").firstChild);
$("example").onclick = () => show(demo());
$("blank").onclick = () => {
  show({ ...demo(), question: "", arms: [base()] });
  $("question").focus();
};
$("save").onclick = () => {
  try {
    download("design.json", JSON.stringify(validate(read()), null, 2));
  } catch (e) {
    fail(e);
  }
};
$("open").onclick = () => $("file").click();
$("file").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const old = read();
  try {
    if (file.size > 5000000) throw Error();
    const raw = JSON.parse(await file.text()),
      p = raw.plan ?? raw;
    if (
      p.version !== "genesis-lab-1" ||
      !Array.isArray(p.arms) ||
      p.arms.length < 1 ||
      p.arms.length > 8 ||
      p.arms.some((a) => !Array.isArray(a.events) || a.events.length > 24)
    )
      throw Error();
    show(p);
    const current = validate(read());
    function equal(a, b) {
      if (a === b) return true;
      if (
        !a ||
        !b ||
        typeof a !== "object" ||
        typeof b !== "object" ||
        Array.isArray(a) !== Array.isArray(b)
      )
        return false;
      return (
        Object.keys(a).length === Object.keys(b).length &&
        Object.keys(a).every((k) => Object.hasOwn(b, k) && equal(a[k], b[k]))
      );
    }
    if (!equal({ ...p, threshold: p.threshold ?? null }, current))
      throw Error();
    $("state").textContent = "طرح بارگذاری شد. برای محاسبهٔ تازه اجرا کن.";
  } catch {
    show(old);
    fail(Error("فایل طرح سازگار یا معتبر نیست."));
  } finally {
    e.target.value = "";
  }
};
$("json").onclick = () => download("report.json", original);
$("csv").onclick = () => {
  const rows = [
    ["arm", "seed", "generation", ...Object.keys(metrics)],
    ...series(report),
  ];
  const esc = (x) =>
    '"' +
    String(x)
      .replace(/^[\s]*[=+@-]/, (m) => "'" + m)
      .replaceAll('"', '""') +
    '"';
  download(
    "observations.csv",
    "\ufeff" + rows.map((r) => r.map(esc).join(",")).join("\r\n"),
    "text/csv;charset=utf-8",
  );
};
$("copyReport").onclick = () => {
  const t = $("reportText");
  t.hidden = false;
  t.value = original;
  t.focus();
  t.select();
};
for (const [k, v] of Object.entries(params))
  $("factor").add(new Option(v[0], k));
$("factor").value = "basal";
$("sweep").onclick = () => {
  const key = $("factor").value,
    a = $("lo").valueAsNumber,
    b = $("hi").valueAsNumber,
    n = $("levels").valueAsNumber;
  const [label, min, max] = params[key],
    msg = $("sweepMessage"),
    p = read();
  if (!Number.isInteger(n) || n < 2 || p.arms.length + n > 8) {
    msg.textContent = "حداقل دو گروه جدید و در مجموع حداکثر هشت گروه مجاز است.";
    return;
  }
  if (!(a >= min && a < b && b <= max)) {
    msg.textContent =
      "بازهٔ صعودی از " + fmt(min) + " تا " + fmt(max) + " وارد کن.";
    return;
  }
  const variants = Array.from({ length: n }, (_, i) =>
    Number((a + ((b - a) * i) / (n - 1)).toPrecision(12)),
  );
  if (new Set(variants).size !== n) {
    msg.textContent = "فاصلهٔ مقادیر خیلی کوچک است.";
    return;
  }
  const names = new Set(p.arms.map((x) => x.name));
  for (const value of variants) {
    let name = label + " " + value,
      j = 2;
    while (names.has(name)) name = label + " " + value + " (" + j++ + ")";
    names.add(name);
    arm({ ...p.arms[0], name, [key]: value });
  }
  update();
  msg.textContent = fmt(n) + " گروه جدید ساخته شد.";
};
show(demo());
if (sessionStorage.getItem("studioJob"))
  run(sessionStorage.getItem("studioJob"));
