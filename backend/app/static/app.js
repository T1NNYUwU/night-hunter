// Shared helpers for the research pages (no framework).
const $ = (s, r = document) => r.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pct = (v, d = 1) => (v == null ? "-" : (v * 100).toFixed(d) + "%");
const num = (v, d = 3) => (v == null ? "-" : Number(v).toFixed(d));
const withCi = (v, ci) => (v == null ? "-" : pct(v) + (ci ? ` <small>${pct(ci[0], 0)}–${pct(ci[1], 0)}</small>` : ""));

let pending = 0;  // the loading stage stays until every request started with it has answered
// answers are kept per tab for a few minutes, so moving between pages does not load everything again
// (ponytail: data changes only when nights arrive; a new tab or CACHE_MS later always asks the server)
const CACHE_MS = 5 * 60 * 1000;
async function getJSON(url) {
  try {
    const hit = JSON.parse(sessionStorage.getItem("nh:" + url) || "null");
    if (hit && Date.now() - hit.at < CACHE_MS) { setTimeout(() => pending === 0 && bootDone()); return hit.body; }
  } catch (e) { /* storage off or full: just fetch */ }
  pending++;
  try {
    const r = await fetch(url);
    let body = null;
    try { body = await r.json(); } catch (e) { /* not json */ }
    if (!r.ok) { const e = new Error((body && body.detail) || r.statusText); e.status = r.status; throw e; }
    try { sessionStorage.setItem("nh:" + url, JSON.stringify({ at: Date.now(), body })); } catch (e) { /* full: skip */ }
    return body;
  } finally { if (--pending === 0) bootDone(); }
}
// the loading stage: covers the page until the first data arrives, then fades away
function bootDone() {
  const b = $("#loading"); if (!b || b.classList.contains("done")) return;
  b.classList.add("done"); setTimeout(() => b.remove(), 500);
}

// the sound ring: the hunter hears, it does not see
const RING = `<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="3" fill="var(--hunter)"/>
  <circle cx="10" cy="10" r="6" fill="none" stroke="var(--hunter)" stroke-opacity=".55" stroke-width="1.5"/><circle cx="10" cy="10" r="9" fill="none" stroke="var(--hunter)" stroke-opacity=".25" stroke-width="1.5"/></svg>`;

const PLAY_URL = "https://www.roblox.com/games/137354108090781";
function nav(active) {
  const links = [["/", "ภาพรวม"], ["/static/runs.html", "รอบที่เล่น"], ["/static/compare.html", "เปรียบเทียบ"], ["/static/report.html", "รายงาน"]];
  $("#nav").innerHTML = `<a class="brand" href="/">${RING}7 Nights Hunter</a>` +
    links.map(([h, t]) => `<a class="tab${t === active ? " on" : ""}" href="${h}"${t === active ? ' aria-current="page"' : ""}>${t}</a>`).join("") +
    `<a class="play" href="${PLAY_URL}" target="_blank" rel="noopener"><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 1l9 5-9 5z" fill="currentColor"/></svg>เล่นใน Roblox</a>`;
  document.body.insertAdjacentHTML("beforeend", `<div id="loading" role="status"><div class="boot">
    <span class="ear" aria-hidden="true"><i></i><i></i><i></i></span><b>Loading</b>
    <span>กำลังโหลดข้อมูลจากเซิร์ฟเวอร์</span></div></div>`);
}

function showError(el, msg) { bootDone(); el.innerHTML = `<div class="notice err">${esc(msg)}</div>`; }

// ---- words people read instead of internal ids ----------------------------------
const BRAIN = { rule: "Rule", belief: "Belief", pomcp: "POMCP", "pomcp+model": "POMCP + player model",
  "pomcp+fit": "POMCP + model fit on all bots", "pomcp+heldout": "POMCP + model, bot unseen",
  random: "Random (floor)", oracle: "Oracle (ceiling)" };
// colour follows the brain everywhere; baselines stay neutral
const BRAIN_COLOR = { rule: "var(--c1)", belief: "var(--c2)", pomcp: "var(--c3)", "pomcp+model": "var(--c4)",
  "pomcp+fit": "var(--c5)", "pomcp+heldout": "var(--c6)", random: "var(--text-3)", oracle: "var(--text-2)" };
// canvas cannot read CSS variables: resolve them once (replay)
const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const BOT = { hider: "บอทซ่อนตู้", collector: "บอทเก็บของ", decoy: "บอทปาของล่อ", wanderer: "บอทเดินสุ่ม" };
const MAP = { "mansion-25": "คฤหาสน์ 25 ห้อง", "mansion-16": "บ้าน 16 ห้อง (เดิม)" };
const SOURCE = { closed: "เพลย์เทสต์ (ยินยอม)", public: "ผู้เล่นทั่วไป", sim: "ตัวจำลอง" };
const REASON = { plan: "วางแผนใหม่", follow: "เดินตามแผนเดิม", search: "ค้นที่ที่น่าจะอยู่", sweep: "กวาดหาทั้งบริเวณ", chase: "พุ่งตามเสียง", wander: "เดินสุ่ม" };
const EVENT = { down: "ล้ม", catch: "ถูกจับ", catch_try: "ปีศาจพุ่งจับ", noise: "เสียง", hide: "เข้าที่ซ่อน", unhide: "ออกจากที่ซ่อน",
  item: "ใช้ไอเทม", revive: "ช่วยเพื่อน", objective: "ภารกิจ", escape: "หนีออก", search: "ปีศาจค้น", gasp: "หอบ" };
// what each simulator run is, by experiment name (the part before @commit)
// A new run posted to /v1/sim shows up on the report and compare pages by itself; add a line below to describe it.
// [name, what the newest run is, what the runs before it were]
const SETS = {
  main: ["ชุดหลัก, โลกแบบง่าย", "ทั้ง 2 แผนที่, สมอง 6 แบบ × บอท 4 แบบ × 200 คืน ทุกห้องห่างกันเท่ากัน ถูกจับแล้วออกเลย ปีศาจเดิน 13 ได้ยิน 0.9",
    "ตั้งค่าเหมือนชุดใหม่ แต่ใช้ปีศาจ บอท และบ้านของวันที่ 4 ธ.ค. ซึ่งปีศาจเชื่อเสียงน้อยกว่า"],
  heldout: ["ทดสอบโมเดลผู้เล่น", "เทียบโมเดลที่ฝึกจากบอททุกแบบ (fit) กับโมเดลที่ไม่เคยเห็นบอทตัวที่ทดสอบ (heldout) ตั้งค่าเหมือนชุดหลัก",
    "ตั้งค่าเหมือนชุดใหม่ แต่ใช้ปีศาจ บอท และบ้านของวันที่ 4 ธ.ค."],
  "game-n1": ["โลกเหมือนเกม, คืนที่ 1", "คฤหาสน์ 25 ห้อง ระยะเดินจริงตามผังบ้าน ช่วยเพื่อนที่ล้มได้ ปีศาจเดิน 9 พุ่ง 14 ได้ยิน 0.7 ต้องเก็บของ 3 ชิ้น กลางวันบอทอยู่ได้แค่โถงหน้า เหมือนในเกม",
    "ปีศาจเดิน 10 พุ่ง 15 ได้ยิน 0.75 ต้องเก็บของ 3 ชิ้น ไม่มีช่วงกลางวัน บอททุกตัวเริ่มคืนที่โถงหน้า"],
  "game-n4": ["โลกเหมือนเกม, คืนที่ 4", "เหมือนคืนที่ 1 แต่ปีศาจเดิน 11 พุ่ง 17 ได้ยิน 0.85 ต้องเก็บของ 5 ชิ้น",
    "ปีศาจเดิน 13 พุ่ง 18 ได้ยิน 0.9 ต้องเก็บของ 6 ชิ้น ไม่มีช่วงกลางวัน บอททุกตัวเริ่มคืนที่โถงหน้า"],
};
const setName = (k) => k.slice(0, k.lastIndexOf("@"));
// available comes oldest first; give it back newest first, with the runs that a newer one replaced at the end
function setList(available) {
  const all = available.map((k, i) => { const n = setName(k), d = SETS[n] || ["ชุด " + n, "ชุดใหม่ ยังไม่มีคำอธิบาย"],
      old = available.slice(i + 1).some((o) => setName(o) === n);
    return { key: k, old, name: d[0] + (old ? " (ชุดเก่า)" : ""), text: (old && d[2]) || d[1] }; }).reverse();
  return [...all.filter((s) => !s.old), ...all.filter((s) => s.old)];
}
const label = (map, v) => (v == null ? "-" : map[v] || v);
function result(r, afk) {
  if (afk) return '<span class="res left" title="ทุกคนยืนนิ่งติดกันเกิน 90 วินาที และทั้งคืนไม่มีใครทำอะไร จึงไม่นับในสถิติ">ไม่ได้เล่น (AFK)</span>';
  if (r === "aborted") return '<span class="res left">ออกกลางคืน</span>';
  if (["Win", "Survived", "Complete"].includes(r)) return `<span class="res survived">${r === "Complete" ? "รอดครบ 7 คืน" : "รอด"}</span>`;
  return '<span class="res caught">ปีศาจชนะ</span>';
}
// a player is a random pseudonym, never a Roblox name or id; logs before 2026-12-06 have none
const playerLink = (pid) => `<a class="id" href="/static/runs.html?player=${encodeURIComponent(pid)}" title="ดูทุกคืนของผู้เล่นคนนี้">${esc(String(pid).replace(/-/g, "").slice(0, 6))}</a>`;
const keyRow = (rows) => `<div class="key">${rows.map(([t, c]) => `<span><i style="background:${c}"></i>${esc(t)}</span>`).join("")}</div>`;

// ---- small SVG chart helpers: recessive grid, mono ticks, hover via <title> ----------
const COLORS = ["var(--a)", "var(--b)"];

// bars: [{label, value, ci:[lo,hi]|null, color}] on a 0..max axis
function barChart(bars, { max = 1, fmt = (v) => pct(v, 0), w = 520, rowH = 32, left = 150 } = {}) {
  const right = 56, h = bars.length * rowH + 24, pw = w - left - right;
  const X = (v) => left + Math.max(0, Math.min(1, v / max)) * pw;
  let s = `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img">`;
  for (let i = 0; i <= 4; i++) {
    const x = left + (pw * i) / 4;
    s += `<line x1="${x}" x2="${x}" y1="0" y2="${h - 20}" stroke="var(--line)"/><text x="${x}" y="${h - 4}" text-anchor="middle">${fmt((max * i) / 4)}</text>`;
  }
  bars.forEach((b, i) => {
    const y = i * rowH + 4;
    s += `<g><title>${esc(b.label)}: ${b.value == null ? "ไม่มีข้อมูล" : fmt(b.value)}${b.ci ? ` (CI95 ${fmt(b.ci[0])}–${fmt(b.ci[1])})` : ""}</title>`;
    s += `<rect class="hit" x="0" y="${y}" width="${w}" height="${rowH}"/><text class="lab" x="${left - 12}" y="${y + 17}" text-anchor="end">${esc(b.label)}</text>`;
    if (b.value == null) { s += `<text x="${left + 4}" y="${y + 17}">ไม่มีข้อมูล</text></g>`; return; }
    s += `<rect class="mark" x="${left}" y="${y + 6}" width="${Math.max(2, X(b.value) - left)}" height="14" rx="3" fill="${b.color}"/>`;
    if (b.ci) s += `<line x1="${X(b.ci[0])}" x2="${X(b.ci[1])}" y1="${y + 13}" y2="${y + 13}" stroke="var(--text)" stroke-width="1.5"/>` +
      `<line x1="${X(b.ci[0])}" x2="${X(b.ci[0])}" y1="${y + 8}" y2="${y + 18}" stroke="var(--text)"/><line x1="${X(b.ci[1])}" x2="${X(b.ci[1])}" y1="${y + 8}" y2="${y + 18}" stroke="var(--text)"/>`;
    s += `<text class="val" x="${w - right + 8}" y="${y + 17}">${fmt(b.value)}</text></g>`;
  });
  return s + "</svg>";
}

function axes(L, R, w, h, X, Y, max, tMax, fmt) {
  let s = "";
  for (let i = 0; i <= 4; i++) {
    s += `<line x1="${L}" x2="${w - R}" y1="${Y((max * i) / 4)}" y2="${Y((max * i) / 4)}" stroke="var(--line)"/><text x="${L - 8}" y="${Y((max * i) / 4) + 4}" text-anchor="end">${fmt((max * i) / 4)}</text>`;
    s += `<text x="${X((tMax * i) / 4)}" y="${h - 6}" text-anchor="middle">${Math.round((tMax * i) / 4)} วิ</text>`;
  }
  return s;
}

// step survival curves: series [{color, name, pts:[[t,s],...]}]; curve starts at (0,1) and holds to tMax
function survivalChart(series, tMax, w = 560, h = 240) {
  const L = 44, R = 12, T = 8, B = 28, pw = w - L - R, ph = h - T - B;
  const X = (t) => L + (t / tMax) * pw, Y = (v) => T + (1 - v) * ph;
  let s = `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img">` + axes(L, R, w, h, X, Y, 1, tMax, (v) => pct(v, 0));
  series.forEach((se) => {
    if (!se.pts) return;
    let d = `M${X(0)},${Y(1)}`, prev = 1;
    se.pts.forEach(([t, v]) => { d += `L${X(t)},${Y(prev)}L${X(t)},${Y(v)}`; prev = v; });
    d += `L${X(tMax)},${Y(prev)}`;
    s += `<path d="${d}" fill="none" stroke="${se.color}" stroke-width="2"/>`;
    se.pts.forEach(([t, v]) => (s += `<circle cx="${X(t)}" cy="${Y(v)}" r="6" class="hit"><title>${esc(se.name || "")} ${Math.round(t)} วิ: รอด ${pct(v, 0)}</title></circle>`));
  });
  return s + "</svg>";
}

// lines over time: series [{color, name, pts:[[t,v],...]}] on 0..max
function lineChart(series, { tMax, max = 1, fmt = (v) => pct(v, 0), w = 560, h = 240 } = {}) {
  tMax = tMax || Math.max(1, ...series.flatMap((s) => (s.pts || []).map((p) => p[0])));
  const L = 44, R = 12, T = 8, B = 28, pw = w - L - R, ph = h - T - B;
  const X = (t) => L + (t / tMax) * pw, Y = (v) => T + (1 - Math.min(1, v / max)) * ph;
  let s = `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img">` + axes(L, R, w, h, X, Y, max, tMax, fmt);
  series.forEach((se) => {
    if (!se.pts || !se.pts.length) return;
    s += `<path d="${se.pts.map(([t, v], i) => `${i ? "L" : "M"}${X(t)},${Y(v)}`).join("")}" fill="none" stroke="${se.color}" stroke-width="2" stroke-linejoin="round"/>`;
    se.pts.forEach(([t, v]) => (s += `<g><title>${esc(se.name || "")} ${Math.round(t)} วิ: ${fmt(v)}</title><circle cx="${X(t)}" cy="${Y(v)}" r="8" class="hit"/><circle cx="${X(t)}" cy="${Y(v)}" r="3" fill="${se.color}" stroke="var(--surface)" stroke-width="2"/></g>`));
  });
  return s + "</svg>";
}
