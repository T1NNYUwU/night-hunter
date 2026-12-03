// Shared helpers for the research pages (no framework).
const $ = (s, r = document) => r.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pct = (v, d = 1) => (v == null ? "-" : (v * 100).toFixed(d) + "%");
const num = (v, d = 3) => (v == null ? "-" : Number(v).toFixed(d));
const withCi = (v, ci) => (v == null ? "-" : pct(v) + (ci ? ` <small>(${pct(ci[0], 0)}–${pct(ci[1], 0)})</small>` : ""));

async function getJSON(url) {
  const r = await fetch(url);
  let body = null;
  try { body = await r.json(); } catch (e) { /* not json */ }
  if (!r.ok) { const e = new Error((body && body.detail) || r.statusText); e.status = r.status; throw e; }
  $("#loading")?.remove();
  return body;
}

function nav(active) {
  const links = [["/", "ภาพรวม"], ["/static/runs.html", "รอบที่เล่น"], ["/static/compare.html", "เปรียบเทียบ"], ["/static/report.html", "รายงาน"]];
  $("#nav").innerHTML = '<a class="brand" href="/">7 Nights <span>Hunter</span></a>' +
    links.map(([h, t]) => `<a class="tab${t === active ? " on" : ""}" href="${h}"${t === active ? ' aria-current="page"' : ""}>${t}</a>`).join("");
  $("#msg")?.insertAdjacentHTML("beforeend", '<div class="notice" id="loading" role="status">กำลังโหลดข้อมูล ถ้าเซิร์ฟเวอร์เพิ่งตื่นอาจใช้เวลาราว 30 วินาที</div>');
}

function showError(el, msg) { el.innerHTML = `<div class="notice err">${esc(msg)}</div>`; }

// ---- words people read instead of internal ids ----------------------------------
const BRAIN = { rule: "กฎตายตัว (rule)", belief: "ความเชื่อ (belief)", pomcp: "วางแผน (POMCP)", "pomcp+model": "วางแผน + โมเดลผู้เล่น",
  random: "สุ่ม (พื้นล่าง)", oracle: "รู้ตำแหน่ง (เพดาน)" };
const BOT = { hider: "บอทซ่อนตู้", collector: "บอทเก็บของ", decoy: "บอทปาของล่อ", wanderer: "บอทเดินสุ่ม" };
const MAP = { "mansion-25": "คฤหาสน์ 25 ห้อง", "mansion-16": "บ้าน 16 ห้อง (เดิม)" };
const SOURCE = { closed: "เพลย์เทสต์ (ยินยอม)", public: "ผู้เล่นทั่วไป", sim: "ตัวจำลอง" };
const REASON = { plan: "วางแผนใหม่", follow: "เดินตามแผนเดิม", search: "ค้นที่ที่น่าจะอยู่", sweep: "กวาดหาทั้งบริเวณ", chase: "พุ่งตามเสียง", wander: "เดินสุ่ม" };
const EVENT = { down: "ล้ม", catch: "ถูกจับ", catch_try: "ปีศาจพุ่งจับ", noise: "เสียง", hide: "เข้าที่ซ่อน", unhide: "ออกจากที่ซ่อน",
  item: "ใช้ไอเทม", revive: "ช่วยเพื่อน", objective: "ภารกิจ", escape: "หนีออก", search: "ปีศาจค้น", gasp: "หอบ" };
const label = (map, v) => (v == null ? "-" : map[v] || v);
function result(r) {
  if (r === "aborted") return '<span class="res left">ออกกลางคืน</span>';
  if (["Win", "Survived", "Complete"].includes(r)) return `<span class="res survived">${r === "Complete" ? "รอดครบ 7 คืน" : "รอด"}</span>`;
  return '<span class="res caught">ปีศาจชนะ</span>';
}

// ---- small SVG chart helpers -------------------------------------------------
const COLORS = ["var(--a)", "var(--b)"];

// bars: [{label, value, ci:[lo,hi]|null, color}] on a 0..max axis
function barChart(bars, { max = 1, fmt = (v) => pct(v, 0), w = 380, rowH = 34, left = 64 } = {}) {
  const right = 56, h = bars.length * rowH + 22, pw = w - left - right;
  const X = (v) => left + Math.max(0, Math.min(1, v / max)) * pw;
  let s = `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img">`;
  for (let i = 0; i <= 4; i++) {
    const x = left + (pw * i) / 4;
    s += `<line x1="${x}" x2="${x}" y1="0" y2="${h - 18}" stroke="var(--rule)"/><text x="${x}" y="${h - 3}" text-anchor="middle">${fmt((max * i) / 4)}</text>`;
  }
  bars.forEach((b, i) => {
    const y = i * rowH + 6;
    s += `<text x="${left - 8}" y="${y + 15}" text-anchor="end">${esc(b.label)}</text>`;
    if (b.value == null) { s += `<text x="${left + 4}" y="${y + 15}">ไม่มีข้อมูล</text>`; return; }
    s += `<rect x="${left}" y="${y + 3}" width="${Math.max(1, X(b.value) - left)}" height="14" rx="2" fill="${b.color}"/>`;
    if (b.ci) s += `<line x1="${X(b.ci[0])}" x2="${X(b.ci[1])}" y1="${y + 10}" y2="${y + 10}" stroke="var(--bone)" stroke-width="1.5"/>` +
      `<line x1="${X(b.ci[0])}" x2="${X(b.ci[0])}" y1="${y + 4}" y2="${y + 16}" stroke="var(--bone)"/><line x1="${X(b.ci[1])}" x2="${X(b.ci[1])}" y1="${y + 4}" y2="${y + 16}" stroke="var(--bone)"/>`;
    s += `<text x="${w - right + 8}" y="${y + 15}" style="fill:var(--bone)">${fmt(b.value)}</text>`;
  });
  return s + "</svg>";
}

// step survival curves: series [{color, pts:[[t,s],...]}]; curve starts at (0,1) and holds to tMax
function survivalChart(series, tMax, w = 560, h = 260) {
  const L = 42, R = 12, T = 8, B = 28, pw = w - L - R, ph = h - T - B;
  const X = (t) => L + (t / tMax) * pw, Y = (v) => T + (1 - v) * ph;
  let s = `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img">`;
  for (let i = 0; i <= 4; i++) {
    s += `<line x1="${L}" x2="${w - R}" y1="${Y(i / 4)}" y2="${Y(i / 4)}" stroke="var(--rule)"/><text x="${L - 6}" y="${Y(i / 4) + 4}" text-anchor="end">${i * 25}%</text>`;
    s += `<text x="${X((tMax * i) / 4)}" y="${h - 8}" text-anchor="middle">${Math.round((tMax * i) / 4)} วิ</text>`;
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

// lines over time: series [{color, pts:[[t,v],...]}] on 0..max
function lineChart(series, { tMax, max = 1, fmt = (v) => pct(v, 0), w = 560, h = 240 } = {}) {
  tMax = tMax || Math.max(1, ...series.flatMap((s) => (s.pts || []).map((p) => p[0])));
  const L = 42, R = 12, T = 8, B = 28, pw = w - L - R, ph = h - T - B;
  const X = (t) => L + (t / tMax) * pw, Y = (v) => T + (1 - Math.min(1, v / max)) * ph;
  let s = `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img">`;
  for (let i = 0; i <= 4; i++) {
    s += `<line x1="${L}" x2="${w - R}" y1="${Y((max * i) / 4)}" y2="${Y((max * i) / 4)}" stroke="var(--rule)"/><text x="${L - 6}" y="${Y((max * i) / 4) + 4}" text-anchor="end">${fmt((max * i) / 4)}</text>`;
    s += `<text x="${X((tMax * i) / 4)}" y="${h - 8}" text-anchor="middle">${Math.round((tMax * i) / 4)} วิ</text>`;
  }
  series.forEach((se) => {
    if (!se.pts || !se.pts.length) return;
    s += `<path d="${se.pts.map(([t, v], i) => `${i ? "L" : "M"}${X(t)},${Y(v)}`).join("")}" fill="none" stroke="${se.color}" stroke-width="2"/>`;
    se.pts.forEach(([t, v]) => (s += `<circle cx="${X(t)}" cy="${Y(v)}" r="2.5" fill="${se.color}"/>`));
  });
  return s + "</svg>";
}
