// Shared helpers for the research pages (no framework).
const $ = (s, r = document) => r.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pct = (v, d = 1) => (v == null ? "-" : (v * 100).toFixed(d) + "%");
const num = (v, d = 3) => (v == null ? "-" : Number(v).toFixed(d));
const withCi = (v, ci) => (v == null ? "-" : pct(v) + (ci ? ` (${pct(ci[0], 0)}–${pct(ci[1], 0)})` : ""));

async function getJSON(url) {
  const r = await fetch(url);
  let body = null;
  try { body = await r.json(); } catch (e) { /* not json */ }
  if (!r.ok) { const e = new Error((body && body.detail) || r.statusText); e.status = r.status; throw e; }
  return body;
}

function nav(active) {
  const links = [["/", "Dashboard"], ["/static/runs.html", "Runs"], ["/static/compare.html", "Compare"], ["/static/report.html", "Report"]];
  $("#nav").innerHTML = "<b>7 Nights Hunter</b>" + links.map(([h, t]) => `<a href="${h}"${t === active ? ' class="on"' : ""}>${t}</a>`).join("");
}

function showError(el, msg) { el.innerHTML = `<div class="notice err">${esc(msg)}</div>`; }

// ---- small SVG chart helpers -------------------------------------------------
const COLORS = ["var(--a)", "var(--b)"];

// bars: [{label, value, ci:[lo,hi]|null, color}] on a 0..max axis
function barChart(bars, { max = 1, fmt = (v) => pct(v, 0), w = 360, rowH = 34 } = {}) {
  const left = 90, right = 60, h = bars.length * rowH + 22, pw = w - left - right;
  const X = (v) => left + Math.max(0, Math.min(1, v / max)) * pw;
  let s = `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img">`;
  for (let i = 0; i <= 4; i++) {
    const x = left + (pw * i) / 4;
    s += `<line x1="${x}" x2="${x}" y1="0" y2="${h - 16}" stroke="var(--line)"/><text x="${x}" y="${h - 3}" text-anchor="middle">${fmt((max * i) / 4)}</text>`;
  }
  bars.forEach((b, i) => {
    const y = i * rowH + 6;
    s += `<text x="${left - 6}" y="${y + 15}" text-anchor="end">${esc(b.label)}</text>`;
    if (b.value == null) { s += `<text x="${left + 4}" y="${y + 15}">ไม่มีข้อมูล</text>`; return; }
    s += `<rect x="${left}" y="${y}" width="${X(b.value) - left}" height="20" rx="3" fill="${b.color}" opacity=".8"/>`;
    if (b.ci) s += `<line x1="${X(b.ci[0])}" x2="${X(b.ci[1])}" y1="${y + 10}" y2="${y + 10}" stroke="var(--fg)" stroke-width="1.5"/>` +
      `<line x1="${X(b.ci[0])}" x2="${X(b.ci[0])}" y1="${y + 4}" y2="${y + 16}" stroke="var(--fg)"/><line x1="${X(b.ci[1])}" x2="${X(b.ci[1])}" y1="${y + 4}" y2="${y + 16}" stroke="var(--fg)"/>`;
    s += `<text x="${w - right + 6}" y="${y + 15}" style="fill:var(--fg)">${fmt(b.value)}</text>`;
  });
  return s + "</svg>";
}

// step survival curves: series [{label, color, pts:[[t,s],...]}]; curve starts at (0,1) and holds to tMax
function survivalChart(series, tMax, w = 560, h = 260) {
  const L = 38, R = 10, T = 8, B = 28, pw = w - L - R, ph = h - T - B;
  const X = (t) => L + (t / tMax) * pw, Y = (v) => T + (1 - v) * ph;
  let s = `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img">`;
  for (let i = 0; i <= 4; i++) {
    s += `<line x1="${L}" x2="${w - R}" y1="${Y(i / 4)}" y2="${Y(i / 4)}" stroke="var(--line)"/><text x="${L - 4}" y="${Y(i / 4) + 4}" text-anchor="end">${(i * 25)}%</text>`;
    s += `<text x="${X((tMax * i) / 4)}" y="${h - 10}" text-anchor="middle">${Math.round((tMax * i) / 4)}s</text>`;
  }
  series.forEach((se) => {
    if (!se.pts) return;
    let d = `M${X(0)},${Y(1)}`, prev = 1;
    se.pts.forEach(([t, v]) => { d += `L${X(t)},${Y(prev)}L${X(t)},${Y(v)}`; prev = v; });
    d += `L${X(tMax)},${Y(prev)}`;
    s += `<path d="${d}" fill="none" stroke="${se.color}" stroke-width="2"/>`;
  });
  return s + "</svg>";
}
