/* Tiny dependency-free SVG chart kit for the portfolio dashboards.
   Line (crosshair + all-series tooltip) and bar (vertical/horizontal, grouped/stacked,
   per-mark tooltip). Thin marks, rounded data-ends anchored to the baseline,
   2px surface gaps, recessive grid, keyboard-reachable hover. */
const NS = "http://www.w3.org/2000/svg";
const Kit = {};
const renders = [];

function s(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.appendChild(e);
  return e;
}
function h(tag, attrs = {}, text) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
Kit.h = h;

/* ---------- tooltip (labels inserted with textContent: data is untrusted) ---------- */
const tip = h("div", { id: "tooltip", role: "status", "aria-live": "polite" });
document.addEventListener("DOMContentLoaded", () => document.body.appendChild(tip));
function showTip(title, rows, x, y) {
  tip.replaceChildren();
  tip.appendChild(h("div", { class: "tt-title" }, title));
  for (const r of rows) {
    const row = h("div", { class: "tt-row" });
    const key = h("span", { class: "tt-key" });
    if (r.color) { const i = h("i"); i.style.background = r.color; key.appendChild(i); }
    key.appendChild(document.createTextNode(r.name));
    row.appendChild(h("b", {}, r.value));   // value leads
    row.appendChild(key);
    tip.appendChild(row);
  }
  tip.style.display = "block";
  const pad = 14, w = tip.offsetWidth, ht = tip.offsetHeight;
  tip.style.left = Math.min(window.innerWidth - w - 8, x + pad) + "px";
  tip.style.top = Math.max(8, y - ht - pad) + "px";
}
function hideTip() { tip.style.display = "none"; }
Kit.hideTip = hideTip;

function niceMax(v) {
  if (v <= 0) return 1;
  const p = Math.pow(10, Math.floor(Math.log10(v))), n = v / p;
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
}
function legend(container, series, kind) {
  if (series.length < 2) return;
  const lg = h("div", { class: "legend" });
  for (const sr of series) {
    const sp = h("span"); const i = h("i", kind === "line" ? { class: "line" } : {});
    i.style.background = sr.color; sp.appendChild(i); sp.appendChild(document.createTextNode(sr.name)); lg.appendChild(sp);
  }
  container.appendChild(lg);
}
/* rounded data-end only (baseline end stays square) */
function barPath(x, y, w, hgt, horizontal, r = 4) {
  if (horizontal) { r = Math.min(r, hgt / 2, w);
    return `M${x},${y}h${w - r}q${r},0 ${r},${r}v${hgt - 2 * r}q0,${r} ${-r},${r}h${-(w - r)}z`; }
  r = Math.min(r, w / 2, hgt);
  return `M${x},${y + hgt}v${-(hgt - r)}q0,${-r} ${r},${-r}h${w - 2 * r}q${r},0 ${r},${r}v${hgt - r}z`;
}

/* ---------- line chart ---------- */
Kit.line = function (container, o) {
  const draw = () => {
    container.replaceChildren();
    legend(container, o.series, "line");
    const box = h("div", { class: "chart" }); container.appendChild(box);
    const W = Math.max(320, box.clientWidth || container.clientWidth), H = o.height || 240;
    const m = { t: 12, r: 56, b: 28, l: 40 };
    const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": o.ariaLabel || "line chart" }, box);
    const lo = o.yMin ?? 0, hi = o.yMax ?? niceMax(Math.max(...o.series.flatMap(x => x.values)));
    const X = i => m.l + (i * (W - m.l - m.r)) / Math.max(1, o.labels.length - 1);
    const Y = v => H - m.b - ((v - lo) / (hi - lo)) * (H - m.t - m.b);
    const fmt = o.fmt || (v => v);
    for (let k = 0; k <= 4; k++) {
      const v = lo + ((hi - lo) * k) / 4, y = Y(v);
      s("line", { x1: m.l, x2: W - m.r, y1: y, y2: y, class: "gridline" }, svg);
      s("text", { x: m.l - 6, y: y + 4, "text-anchor": "end" }, svg).textContent = fmt(v);
    }
    const every = Math.ceil(o.labels.length / Math.max(2, Math.floor((W - m.l - m.r) / 70)));
    const lastN = o.labels.length - 1;
    o.labels.forEach((lb, i) => { if ((i % every === 0 && (lastN - i >= every * 0.6 || i === lastN)) || i === lastN)
      s("text", { x: X(i), y: H - 8, "text-anchor": "middle" }, svg).textContent = (o.xFmt || (x => x))(lb); });
    if (o.ref) {
      const y = Y(o.ref.value);
      s("line", { x1: m.l, x2: W - m.r, y1: y, y2: y, class: "ref" }, svg);
      s("text", { x: W - m.r + 4, y: y + 4 }, svg).textContent = o.ref.label;
    }
    for (const sr of o.series) {
      const d = sr.values.map((v, i) => `${i ? "L" : "M"}${X(i)},${Y(v)}`).join("");
      s("path", { d, fill: "none", stroke: sr.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
      if (o.series.length <= 4) { // selective direct label: last value only
        const li = sr.values.length - 1;
        s("circle", { cx: X(li), cy: Y(sr.values[li]), r: 4, fill: sr.color, stroke: "var(--surface-1)", "stroke-width": 2 }, svg);
        if (!o.ref || Math.abs(Y(sr.values[li]) - Y(o.ref.value)) > 10 || o.series.length > 1)
          s("text", { x: X(li) + 8, y: Y(sr.values[li]) + 4, class: "val" }, svg).textContent = fmt(sr.values[li]);
      }
    }
    // crosshair layer
    const xh = s("line", { y1: m.t, y2: H - m.b, class: "xhair", visibility: "hidden" }, svg);
    const dots = o.series.map(sr => s("circle", { r: 4, fill: sr.color, stroke: "var(--surface-1)", "stroke-width": 2, visibility: "hidden" }, svg));
    const hit = s("rect", { x: m.l - 10, y: 0, width: W - m.l - m.r + 20, height: H, class: "hit", tabindex: 0,
      "aria-label": "Use left and right arrow keys to read values" }, svg);
    let cur = o.labels.length - 1;
    const at = (i, cx, cy) => {
      cur = Math.max(0, Math.min(o.labels.length - 1, i));
      xh.setAttribute("x1", X(cur)); xh.setAttribute("x2", X(cur)); xh.setAttribute("visibility", "visible");
      dots.forEach((d, k) => { d.setAttribute("cx", X(cur)); d.setAttribute("cy", Y(o.series[k].values[cur])); d.setAttribute("visibility", "visible"); });
      const rows = o.series.map(sr => ({ name: sr.name, value: fmt(sr.values[cur]), color: sr.color }))
        .concat((o.extra || []).map(e => ({ name: e.name, value: e.fmt(e.values[cur]) })));
      showTip((o.tipTitle || (x => x))(o.labels[cur]), rows, cx, cy);
    };
    const toIdx = ev => { const r = svg.getBoundingClientRect(); const px = (ev.clientX - r.left) * (W / r.width);
      return Math.round(((px - m.l) / (W - m.l - m.r)) * (o.labels.length - 1)); };
    hit.addEventListener("pointermove", ev => at(toIdx(ev), ev.clientX, ev.clientY));
    const off = () => { hideTip(); xh.setAttribute("visibility", "hidden"); dots.forEach(d => d.setAttribute("visibility", "hidden")); };
    hit.addEventListener("pointerleave", off); hit.addEventListener("blur", off);
    const kb = () => { const r = svg.getBoundingClientRect(); return [r.left + (X(cur) * r.width) / W, r.top + 30]; };
    hit.addEventListener("focus", () => at(cur, ...kb()));
    hit.addEventListener("keydown", ev => { if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") {
      ev.preventDefault(); cur += ev.key === "ArrowLeft" ? -1 : 1; cur = Math.max(0, Math.min(o.labels.length - 1, cur)); at(cur, ...kb()); } });
  };
  renders.push(draw); draw();
};

/* ---------- bar chart ---------- */
Kit.bar = function (container, o) {
  const draw = () => {
    container.replaceChildren();
    legend(container, o.series, "bar");
    const box = h("div", { class: "chart" }); container.appendChild(box);
    const hz = !!o.horizontal, n = o.categories.length, ns = o.series.length;
    const W = Math.max(320, box.clientWidth || container.clientWidth);
    const band = hz ? (o.band || 30) : 0;
    const H = o.height || (hz ? n * band + 34 : 240);
    const m = hz ? { t: 6, r: o.padRight || 64, b: 24, l: o.labelWidth || 170 } : { t: 18, r: 12, b: 34, l: 44 };
    const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": o.ariaLabel || "bar chart" }, box);
    const totals = o.categories.map((_, i) => o.stacked ? o.series.reduce((a, sr) => a + sr.values[i], 0) : Math.max(...o.series.map(sr => sr.values[i])));
    const max = o.max ?? niceMax(Math.max(...totals));
    const fmt = o.fmt || (v => v);
    const plotLen = hz ? W - m.l - m.r : H - m.t - m.b;
    const V = v => (v / max) * plotLen;
    const bandSize = (hz ? H - m.t - m.b : W - m.l - m.r) / n;
    for (let k = 0; k <= 4; k++) {
      const v = (max * k) / 4;
      if (hz) { const x = m.l + V(v); s("line", { x1: x, x2: x, y1: m.t, y2: H - m.b, class: "gridline" }, svg);
        s("text", { x, y: H - 6, "text-anchor": "middle" }, svg).textContent = fmt(v); }
      else { const y = H - m.b - V(v); s("line", { x1: m.l, x2: W - m.r, y1: y, y2: y, class: "gridline" }, svg);
        s("text", { x: m.l - 6, y: y + 4, "text-anchor": "end" }, svg).textContent = fmt(v); }
    }
    const marks = [];
    o.categories.forEach((cat, i) => {
      const b0 = (hz ? m.t : m.l) + i * bandSize;
      const inner = bandSize * (hz ? 0.62 : 0.6);
      const off = (bandSize - inner) / 2;
      const thick = o.stacked ? inner : (inner - (ns - 1) * 2) / ns;
      let acc = 0;
      const group = [];
      o.series.forEach((sr, k) => {
        const v = sr.values[i]; if (v <= 0 && o.stacked) return;
        const len = Math.max(0, V(v) - (o.stacked && acc > 0 ? 2 : 0));       // 2px surface gap between segments
        const start = o.stacked ? V(acc) + (acc > 0 ? 2 : 0) : 0;
        const pos = b0 + off + (o.stacked ? 0 : k * (thick + 2));
        const isEnd = !o.stacked || k === ns - 1 || o.series.slice(k + 1).every(x => x.values[i] <= 0);
        let d;
        if (hz) d = isEnd ? barPath(m.l + start, pos, len, thick, true) : `M${m.l + start},${pos}h${len}v${thick}h${-len}z`;
        else d = isEnd ? barPath(pos, H - m.b - start - len, thick, len, false) : `M${pos},${H - m.b - start - len}h${thick}v${len}h${-thick}z`;
        const p = s("path", { d, fill: sr.color, class: "mark" }, svg);
        group.push(p); acc += v;
        const tooClose = !hz && k > 0 && Math.abs(v - o.series[k - 1].values[i]) < max * 0.08; // avoid label collision; tooltip/table carry it
        if (!o.stacked && o.directLabels !== false && ns <= 3 && !tooClose) {
          const t = hz ? s("text", { x: m.l + len + 6, y: pos + thick / 2 + 4, class: "val" }, svg)
                       : s("text", { x: pos + thick / 2, y: H - m.b - len - 6, "text-anchor": "middle", class: "val" }, svg);
          t.textContent = (o.labelFmt || fmt)(v, i);
        }
      });
      if (o.stacked && o.directLabels !== false) {
        const t = hz ? s("text", { x: m.l + V(acc) + 6, y: b0 + bandSize / 2 + 4, class: "val" }, svg)
                     : s("text", { x: b0 + bandSize / 2, y: H - m.b - V(acc) - 6, "text-anchor": "middle", class: "val" }, svg);
        t.textContent = (o.totalFmt || fmt)(acc, i);
      }
      // category label
      if (hz) { const t = s("text", { x: m.l - 8, y: b0 + bandSize / 2 + 4, "text-anchor": "end" }, svg);
        t.textContent = cat.length > 26 ? cat.slice(0, 25) + "…" : cat; }
      else s("text", { x: b0 + bandSize / 2, y: H - m.b + 16, "text-anchor": "middle" }, svg).textContent = (o.catFmt || (x => x))(cat);
      // hit target = whole band (bigger than the mark)
      const hit = hz ? s("rect", { x: 0, y: b0, width: W, height: bandSize, class: "hit", tabindex: 0 }, svg)
                     : s("rect", { x: b0, y: 0, width: bandSize, height: H, class: "hit", tabindex: 0 }, svg);
      hit.setAttribute("aria-label", `${cat}: ` + o.series.map(sr => `${sr.name} ${fmt(sr.values[i])}`).join(", "));
      const on = (x, y) => { marks.forEach(g => g.forEach(p => p.classList.add("dim"))); group.forEach(p => p.classList.remove("dim"));
        const rows = o.series.map(sr => ({ name: sr.name, value: fmt(sr.values[i]), color: sr.color }));
        if (o.tipExtra) rows.push(...o.tipExtra(i));
        showTip(cat, rows, x, y); };
      const offf = () => { marks.forEach(g => g.forEach(p => p.classList.remove("dim"))); hideTip(); };
      hit.addEventListener("pointermove", ev => on(ev.clientX, ev.clientY));
      hit.addEventListener("pointerleave", offf);
      hit.addEventListener("focus", () => { const r = hit.getBoundingClientRect(); on(r.left + r.width / 2, r.top + 10); });
      hit.addEventListener("blur", offf);
      marks.push(group);
    });
    s("line", hz ? { x1: m.l, x2: m.l, y1: m.t, y2: H - m.b, class: "axis" } : { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, class: "axis" }, svg);
  };
  renders.push(draw); draw();
};

/* ---------- table helper + chart/table toggle ---------- */
Kit.table = function (headers, rows, numericCols = []) {
  const t = h("table", { class: "data" });
  const tr = h("tr"); headers.forEach((x, i) => tr.appendChild(h("th", numericCols.includes(i) ? { class: "num" } : {}, x)));
  const th = h("thead"); th.appendChild(tr); t.appendChild(th);
  const tb = h("tbody");
  for (const r of rows) { const row = h("tr");
    r.forEach((c, i) => { const td = h("td", numericCols.includes(i) ? { class: "num" } : {});
      if (c instanceof Node) td.appendChild(c); else { td.textContent = c ?? "–"; if (String(c).length > 30) td.classList.add("wraptext"); }
      row.appendChild(td); });
    tb.appendChild(row); }
  t.appendChild(tb); return t;
};
Kit.toggle = function (card, chartEl, makeTable) {
  const btn = card.querySelector(".toggle"); if (!btn) return;
  card.querySelectorAll(".tview").forEach(x => x.remove());
  chartEl.hidden = false; btn.setAttribute("aria-pressed", "false"); btn.textContent = "Table";
  let tableEl = null;
  btn.onclick = () => {
    const showTable = btn.getAttribute("aria-pressed") !== "true";
    btn.setAttribute("aria-pressed", showTable); btn.textContent = showTable ? "Chart" : "Table";
    if (showTable) { tableEl = h("div", { class: "scroll tview" }); tableEl.appendChild(makeTable()); chartEl.after(tableEl); chartEl.hidden = true; }
    else { tableEl?.remove(); chartEl.hidden = false; }
  };
};
Kit.rag = function (status) {
  const sp = h("span", { class: `rag rag-${status}` });
  sp.appendChild(h("span", { class: "dot", "aria-hidden": "true" }));
  sp.appendChild(document.createTextNode(status));
  return sp;
};
Kit.clearRenders = () => { renders.length = 0; };

/* ---------- theme toggle + responsive redraw ---------- */
Kit.initTheme = function () {
  const b = document.getElementById("theme");
  if (!b) return;
  b.onclick = () => {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
  };
};
let rt; window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => renders.forEach(f => f()), 120); });
window.Kit = Kit;
