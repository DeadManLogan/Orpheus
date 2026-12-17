"""Generates build/<project>/audition.html: listen, compare, give verdicts.

The page is static (no server). Verdicts live in the browser's localStorage
until you press "Copy feedback" and paste the text to the agent."""

import json
import os
from datetime import date
from pathlib import Path

from .project import Project


def _rel(path, base):
    return Path(os.path.relpath(path, base)).as_posix()


def generate(project: Project):
    page = project.build_dir / "audition.html"
    project.build_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for s in project.sounds():
        report = project.load_report(s["id"])
        entry = {
            "id": s["id"], "category": s["category"], "status": s["status"],
            "event": s["event"], "description": s["description"],
            "notes": s.get("notes") or [], "built": report is not None,
        }
        if report:
            entry["result"] = report["result"]
            entry["key"] = s["id"] + ":" + ":".join(v["hash"] for v in report["variations"])
            entry["files"] = [_rel(v["path"], project.build_dir) for v in report["variations"]]
            img = report["variations"][0]["image"]
            entry["image"] = _rel(img, project.build_dir) if img else None
            entry["metrics"] = report["variations"][0]["metrics"]
            entry["problems"] = [f"{c['status']} {v['file']} {c['check']}: {c['detail']}"
                                 for v in report["variations"] for c in v["checks"]
                                 if c["status"] != "PASS"]
        items.append(entry)
    html = (TEMPLATE.replace("/*DATA*/", json.dumps(items))
            .replace("__DATE__", date.today().isoformat())
            .replace("__PROJECT__", project.name))
    page.write_text(html, encoding="utf-8")
    return page


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>__PROJECT__ - SFX audition</title>
<style>
  :root { --bg:#16181d; --card:#20232b; --text:#e6e6e6; --dim:#9aa0aa; --ok:#4caf7d;
          --bad:#e0565b; --warn:#e0a23a; --accent:#6ea8fe; }
  * { box-sizing:border-box; }
  body { margin:0; font:14px/1.45 system-ui, sans-serif; background:var(--bg); color:var(--text); padding-bottom:90px; }
  header { padding:16px 24px; border-bottom:1px solid #2c303a; }
  h1 { margin:0 0 4px; font-size:20px; }
  .help { color:var(--dim); margin:0; }
  .filters { margin-top:10px; display:flex; gap:6px; flex-wrap:wrap; }
  .filters button.on { background:var(--accent); color:#000; }
  main { padding:16px 24px; display:grid; gap:14px; grid-template-columns:repeat(auto-fill,minmax(560px,1fr)); }
  .card { background:var(--card); border-radius:10px; padding:14px 16px; border-left:4px solid #444; }
  .card.v-approve { border-left-color:var(--ok); } .card.v-reject { border-left-color:var(--bad); }
  .top { display:flex; align-items:baseline; gap:8px; flex-wrap:wrap; }
  .id { font-weight:700; font-size:16px; font-family:ui-monospace, monospace; }
  .badge { font-size:11px; padding:1px 7px; border-radius:9px; background:#333a46; color:var(--dim); }
  .badge.approved { background:#1f4632; color:#9fe0bd; } .badge.rejected { background:#4a2224; color:#f2a8aa; }
  .badge.draft { background:#2c3a55; color:#b5cdf7; } .badge.FAIL { background:#4a2224; color:#f2a8aa; }
  .badge.WARN { background:#4a3a1c; color:#f0cf8f; }
  .desc { color:var(--dim); margin:4px 0 8px; }
  .row { display:flex; gap:6px; flex-wrap:wrap; align-items:center; margin:6px 0; }
  button { background:#323846; color:var(--text); border:0; border-radius:6px; padding:6px 11px; cursor:pointer; font:inherit; }
  button:hover { filter:brightness(1.25); }
  button.play { background:#2b4f7e; }
  .chips { display:flex; gap:5px; flex-wrap:wrap; margin:6px 0; }
  .chip { font-size:12px; background:#2a2e38; padding:2px 7px; border-radius:5px; color:var(--dim); }
  .chip b { color:var(--text); font-weight:600; }
  img.spec { width:100%; border-radius:6px; margin-top:6px; cursor:zoom-in; display:none; }
  img.spec.show { display:block; }
  .problems { color:var(--warn); font-size:12px; margin:4px 0; padding-left:18px; }
  .history { color:var(--dim); font-size:12px; margin:4px 0; padding-left:18px; }
  .verdict button.sel-approve { background:var(--ok); color:#000; }
  .verdict button.sel-reject { background:var(--bad); color:#000; }
  .verdict input { flex:1; min-width:200px; background:#15171c; color:var(--text); border:1px solid #333a46; border-radius:6px; padding:6px 8px; font:inherit; }
  footer { position:fixed; bottom:0; left:0; right:0; background:#101216ee; border-top:1px solid #2c303a; padding:12px 24px; display:flex; gap:12px; align-items:center; }
  footer .count { color:var(--dim); }
  #out { display:none; position:fixed; inset:10% 15%; background:var(--card); border-radius:10px; padding:16px; box-shadow:0 10px 40px #000a; }
  #out textarea { width:100%; height:calc(100% - 50px); background:#15171c; color:var(--text); border:0; font:13px ui-monospace, monospace; padding:10px; }
  .empty { color:var(--dim); padding:20px; }
</style></head><body>
<header>
  <h1>__PROJECT__ &middot; SFX audition</h1>
  <p class="help">Play each sound, mark it <b>Approve</b> or <b>Reject</b>, and say what to change in your own words
  ("too clicky", "lower", "more like a coin"). Then press <b>Copy feedback</b> and paste it to the agent.
  "In game" plays random variations with slight pitch changes, like the game will.</p>
  <div class="filters" id="filters"></div>
</header>
<main id="list"></main>
<footer>
  <button id="copy">Copy feedback</button>
  <button id="clear">Clear my verdicts</button>
  <span class="count" id="count"></span>
</footer>
<div id="out"><textarea id="outText" readonly></textarea>
  <div class="row"><span class="count">Copied to clipboard if your browser allowed it; otherwise select all and copy.</span>
  <button onclick="document.getElementById('out').style.display='none'">Close</button></div></div>
<script>
const SOUNDS = /*DATA*/;
const STORE = "orpheus-sfx-verdicts-__PROJECT__";
let verdicts = JSON.parse(localStorage.getItem(STORE) || "{}");
let filter = "review";
const save = () => { localStorage.setItem(STORE, JSON.stringify(verdicts)); updateCount(); };
const playing = [];

function play(src, rate = 1) {
  const a = new Audio(src);
  a.preservesPitch = false; a.mozPreservesPitch = false; a.webkitPreservesPitch = false;
  a.playbackRate = rate; a.play(); playing.push(a);
}
function inGame(files) {
  for (let i = 0; i < 6; i++) setTimeout(() => {
    const f = files[Math.floor(Math.random() * files.length)];
    play(f, Math.pow(2, (Math.random() * 2 - 1) * 1 / 12));   // +/- 1 semitone
  }, i * 330);
}
function chip(label, value, unit = "") {
  return value === null || value === undefined ? "" : `<span class="chip">${label} <b>${value}${unit}</b></span>`;
}
function esc(s) { return String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }

function card(s) {
  const v = s.built ? (verdicts[s.key] || {}) : {};
  const el = document.createElement("div");
  el.className = "card" + (v.verdict ? " v-" + v.verdict : "");
  let html = `<div class="top"><span class="id">${esc(s.id)}</span>
    <span class="badge">${esc(s.category)}</span><span class="badge ${esc(s.status)}">${esc(s.status)}</span>
    ${s.result && s.result !== "PASS" ? `<span class="badge ${s.result}">QA ${s.result}</span>` : ""}</div>
    <div class="desc"><b>When:</b> ${esc(s.event)}<br><b>Sound:</b> ${esc(s.description)}</div>`;
  if (s.notes.length) html += `<ul class="history">${s.notes.map(n => `<li>${esc(n)}</li>`).join("")}</ul>`;
  if (!s.built) { el.innerHTML = html + `<div class="empty">Not built yet.</div>`; return el; }
  const m = s.metrics;
  html += `<div class="row">${s.files.map((f, i) => `<button class="play" data-f="${esc(f)}">&#9654; ${s.files.length > 1 ? "var " + (i + 1) : "play"}</button>`).join("")}
    <button class="ingame">In game &times;6</button><button class="spec-toggle">Picture</button></div>
    <div class="chips">${chip("length", m.duration_s, " s")}${chip("loudness", m.loudness)}${chip("attack", m.attack_ms, " ms")}
    ${chip("decay", m.decay_ms, " ms")}${chip("brightness", m.centroid_hz, " Hz")}${chip("noisiness", m.noisiness)}
    ${m.pitch_start_hz ? chip("pitch", m.pitch_start_hz + "&rarr;" + m.pitch_end_hz, " Hz") : ""}</div>`;
  if (s.problems.length) html += `<ul class="problems">${s.problems.map(p => `<li>${esc(p)}</li>`).join("")}</ul>`;
  if (s.image) html += `<img class="spec" src="${esc(s.image)}" alt="waveform and spectrogram">`;
  html += `<div class="row verdict">
    <button data-v="approve" class="${v.verdict === "approve" ? "sel-approve" : ""}">Approve</button>
    <button data-v="reject" class="${v.verdict === "reject" ? "sel-reject" : ""}">Reject</button>
    <input placeholder="What should change? (optional for approve)" value="${esc(v.note || "")}"></div>`;
  el.innerHTML = html;
  el.querySelectorAll("button.play").forEach(b => b.onclick = () => play(b.dataset.f));
  el.querySelector(".ingame").onclick = () => inGame(s.files);
  const img = el.querySelector("img.spec");
  el.querySelector(".spec-toggle").onclick = () => img && img.classList.toggle("show");
  if (img) img.onclick = () => window.open(img.src);
  el.querySelectorAll(".verdict button").forEach(b => b.onclick = () => {
    const cur = verdicts[s.key] || {};
    cur.verdict = cur.verdict === b.dataset.v ? undefined : b.dataset.v;
    cur.id = s.id; verdicts[s.key] = cur; save(); render();
  });
  el.querySelector(".verdict input").oninput = e => {
    const cur = verdicts[s.key] || {}; cur.note = e.target.value; cur.id = s.id; verdicts[s.key] = cur; save();
  };
  return el;
}

const FILTERS = {
  review: ["To review", s => s.built && (s.status === "draft" || s.status === "requested")],
  rejected: ["Rejected", s => s.status === "rejected"],
  approved: ["Approved", s => s.status === "approved"],
  all: ["All", s => true],
};
function render() {
  const f = document.getElementById("filters"); f.innerHTML = "";
  for (const [k, [label, fn]] of Object.entries(FILTERS)) {
    const b = document.createElement("button");
    b.textContent = `${label} (${SOUNDS.filter(fn).length})`;
    b.className = filter === k ? "on" : ""; b.onclick = () => { filter = k; render(); };
    f.appendChild(b);
  }
  const list = document.getElementById("list"); list.innerHTML = "";
  const shown = SOUNDS.filter(FILTERS[filter][1]);
  if (!shown.length) list.innerHTML = `<div class="empty">Nothing here.</div>`;
  shown.forEach(s => list.appendChild(card(s)));
  updateCount();
}
function current() {
  return SOUNDS.filter(s => s.built && verdicts[s.key] && verdicts[s.key].verdict)
               .map(s => ({ id: s.id, ...verdicts[s.key] }));
}
function updateCount() { document.getElementById("count").textContent = `${current().length} verdict(s) ready to copy`; }
document.getElementById("copy").onclick = () => {
  const lines = current().map(v => `- ${v.id}: ${v.verdict.toUpperCase()}${v.note ? " - " + v.note : ""}`);
  const text = lines.length ? `SFX review feedback for __PROJECT__ (__DATE__)\n` + lines.join("\n") : "No verdicts yet.";
  document.getElementById("outText").value = text;
  document.getElementById("out").style.display = "block";
  document.getElementById("outText").select();
  if (navigator.clipboard) navigator.clipboard.writeText(text).catch(() => {});
};
document.getElementById("clear").onclick = () => {
  if (confirm("Clear all verdicts on this page?")) { verdicts = {}; save(); render(); }
};
render();
</script></body></html>
"""
