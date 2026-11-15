/* Agent graph: the task flow from the Obsidian vault map (/api/flowgraph), drawn like Obsidian's graph view,
   with live state from the current job and a replay of the last run's REAL events. Nothing here is simulated:
   nodes light up only from task statuses and events the server reported. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const R = 28, SRC_W = 150, SRC_H = 40;
  let G = null, AG = {}, layout = null, svg = null, last = null, replaying = false, timers = [];
  const state = {}, active = new Set();

  const css = `
  #ag-modal{position:fixed;inset:0;z-index:50;background:rgba(5,8,14,.78);display:flex;align-items:center;justify-content:center;padding:16px}
  #ag-modal[hidden]{display:none!important}
  #ag-box{background:#0f141d;border:1px solid #263247;border-radius:14px;width:min(1240px,100%);max-height:96vh;display:flex;flex-direction:column;color:#d7deea;box-shadow:0 20px 60px rgba(0,0,0,.5)}
  #ag-head{display:flex;gap:10px;align-items:center;padding:12px 16px;border-bottom:1px solid #1e2838;flex-wrap:wrap}
  #ag-head h3{margin:0;font-size:15px;letter-spacing:.04em;text-transform:uppercase;flex:1;min-width:200px}
  #ag-head button{background:#1b2536;color:#d7deea;border:1px solid #2c3a52;border-radius:8px;padding:7px 12px;cursor:pointer;font:inherit}
  #ag-head button:hover{border-color:#d4a72c}#ag-head button:disabled{opacity:.45;cursor:not-allowed}
  #ag-head .gold{background:#d4a72c;color:#1a1408;border-color:#d4a72c;font-weight:600}
  #ag-wrap{position:relative;overflow:hidden;flex:1;min-height:340px;background:radial-gradient(circle at 50% 35%,#16233a,#0b0f17 70%)}
  #ag-svg{width:100%;height:100%;display:block;cursor:grab;touch-action:none}
  #ag-cap{padding:10px 16px;border-top:1px solid #1e2838;font-size:13px;min-height:22px;color:#b9c4d6}
  #ag-cap b{color:#fff}
  #ag-legend{padding:0 16px 12px;font-size:12px;color:#8693a8}
  #ag-tip{position:absolute;pointer-events:none;background:#121a27;border:1px solid #2c3a52;border-radius:8px;padding:8px 10px;font-size:12px;max-width:300px;color:#d7deea}
  .ag-e{fill:none;stroke:#3a4a66;stroke-width:1.6;transition:stroke .3s,opacity .3s}
  .ag-e.reads{stroke-dasharray:4 5;stroke:#33506e}
  .ag-e.back{stroke-dasharray:2 6}
  .ag-e.on{stroke:#d4a72c;stroke-width:2.6;stroke-dasharray:8 6;animation:agflow .8s linear infinite}
  .ag-e.done{stroke:#3fa36b}
  .ag-e.dim,.ag-n.dim{opacity:.15}
  @keyframes agflow{to{stroke-dashoffset:-28}}
  .ag-n text{fill:#cfd8e6;font-size:12px;text-anchor:middle;pointer-events:none}
  .ag-n .sub{fill:#7f8ca3;font-size:10px}
  .ag-n .ring{fill:none;stroke-width:3}
  .ag-n.running .ring{stroke:#d4a72c!important;animation:agpulse 1s ease-in-out infinite}
  .ag-n.done .ring{stroke:#3fa36b!important}.ag-n.failed .ring{stroke:#e5484d!important}
  .ag-n.skipped{opacity:.4}
  .ag-n.flash .ring{stroke:#fff!important;stroke-width:5}
  @keyframes agpulse{50%{stroke-width:7;stroke-opacity:.5}}
  .ag-src rect{fill:#121c2b;stroke:#2f4566;stroke-width:1.4}
  .ag-src.on rect{stroke:#d4a72c;stroke-width:2.4}`;

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const human = s => String(s ?? "").replace(/\b(ATLAS|ARCHON|STRUCTA|QUANT|MATERIA|COSTA|VISTA|VERITAS)\b/g, m => (AG[m] && AG[m].display_name) || m);

  function buildModal() {
    if (document.getElementById("ag-modal")) return;
    const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    const m = document.createElement("div"); m.id = "ag-modal"; m.hidden = true;
    m.innerHTML = `<div id="ag-box" role="dialog" aria-modal="true" aria-label="Agent graph">
      <div id="ag-head"><h3>Agent graph · how a request moves through GoldenBrick Guild</h3>
        <button id="ag-replay" class="gold">▶ Replay last run</button><button id="ag-fit">Fit</button><button id="ag-close">Close ✕</button></div>
      <div id="ag-wrap"><svg id="ag-svg"></svg><div id="ag-tip" hidden></div></div>
      <div id="ag-cap">Loading the map…</div>
      <div id="ag-legend"></div></div>`;
    document.body.appendChild(m);
    m.addEventListener("click", e => { if (e.target === m) api.close(); });
    document.getElementById("ag-close").onclick = () => api.close();
    document.getElementById("ag-fit").onclick = fit;
    document.getElementById("ag-replay").onclick = replay;
    document.addEventListener("keydown", e => { if (e.key === "Escape" && !m.hidden) api.close(); });
  }

  // ---------------------------------------------------------------- layout (columns by longest path)
  function computeLayout() {
    const flow = G.nodes.filter(n => n.kind !== "source"), ids = new Set(flow.map(n => n.id));
    const out = {}, inc = {};
    flow.forEach(n => { out[n.id] = []; inc[n.id] = 0; });
    G.edges.filter(e => e.kind === "handoff" && ids.has(e.from) && ids.has(e.to)).forEach(e => { out[e.from].push(e); inc[e.to]++; });
    const start = flow.find(n => n.kind === "step" && !inc[n.id]) || flow[0];
    // loops (quality report, revisions) are edges that go back to a node closer to the start (BFS distance);
    // this does not depend on the order the notes were read in
    const dist = {[start.id]: 0}, queue = [start.id];
    while (queue.length) { const id = queue.shift(); for (const e of out[id]) if (dist[e.to] == null) { dist[e.to] = dist[id] + 1; queue.push(e.to); } }
    const back = new Set();
    Object.values(out).flat().forEach(e => { if ((dist[e.to] ?? 99) < (dist[e.from] ?? 99)) back.add(e); });
    const depth = {}; flow.forEach(n => depth[n.id] = 0);
    for (let k = 0; k < flow.length; k++)                       // longest path over forward edges (bounded)
      Object.values(out).flat().forEach(e => { if (!back.has(e) && depth[e.to] < depth[e.from] + 1) depth[e.to] = Math.min(depth[e.from] + 1, flow.length); });
    let maxD = Math.max(...Object.values(depth));
    flow.forEach(n => { if (n.kind === "step" && !out[n.id].length && n.id !== start.id) depth[n.id] = maxD + 1; });
    maxD = Math.max(...Object.values(depth));
    const cols = {}; flow.forEach(n => (cols[depth[n.id]] = cols[depth[n.id]] || []).push(n));
    const W = 170 * (maxD + 1) + 80, top = 90, mid = 250;
    const pos = {};
    Object.entries(cols).forEach(([d, ns]) => {
      const gap = 130;
      ns.forEach((n, i) => pos[n.id] = {x: 60 + 40 + d * 170, y: mid + (i - (ns.length - 1) / 2) * gap});
    });
    // data sources: a row underneath, near the agents that read them
    const srcs = G.nodes.filter(n => n.kind === "source").map(n => {
      const users = G.edges.filter(e => e.from === n.id).map(e => pos[e.to]).filter(Boolean);
      return {n, x: users.length ? users.reduce((a, p) => a + p.x, 0) / users.length : W / 2};
    }).sort((a, b) => a.x - b.x);
    const srcY = mid + 260;
    for (let i = 0; i < srcs.length; i++) {
      if (i && srcs[i].x < srcs[i - 1].x + SRC_W + 18) srcs[i].x = srcs[i - 1].x + SRC_W + 18;
    }
    const overflow = srcs.length ? srcs[srcs.length - 1].x + SRC_W / 2 + 30 - W : 0;
    srcs.forEach(s => pos[s.n.id] = {x: s.x - Math.max(0, overflow), y: srcY});
    return {pos, back, W: Math.max(W, 900), H: srcY + 70, top};
  }

  function edgePath(e) {
    const a = layout.pos[e.from], b = layout.pos[e.to];
    if (e.kind === "reads") return `M${a.x},${a.y - SRC_H / 2} C${a.x},${a.y - 90} ${b.x},${b.y + 110} ${b.x},${b.y}`;
    if (layout.back.has(e)) {                          // revision / report loops: arc underneath
      const dip = Math.max(a.y, b.y) + 95 + Math.abs(a.x - b.x) * 0.08;
      return `M${a.x},${a.y} C${a.x},${dip} ${b.x},${dip} ${b.x},${b.y}`;
    }
    const span = Math.abs(b.x - a.x) / 170;
    if (span > 1.5) {                                  // long jump: arc over the top
      const rise = Math.min(a.y, b.y) - 70 - span * 14;
      return `M${a.x},${a.y} C${a.x + 40},${rise} ${b.x - 40},${rise} ${b.x},${b.y}`;
    }
    const dx = (b.x - a.x) / 2;
    return `M${a.x},${a.y} C${a.x + dx},${a.y} ${b.x - dx},${b.y} ${b.x},${b.y}`;
  }

  // ---------------------------------------------------------------- drawing
  function draw() {
    layout = computeLayout();
    svg = document.getElementById("ag-svg");
    svg.innerHTML = "";
    const defs = el("defs", {}, svg);
    [["ag-arrow", "#4a5d80"], ["ag-arrow-on", "#d4a72c"], ["ag-arrow-done", "#3fa36b"]].forEach(([id, c]) => {
      const mk = el("marker", {id, viewBox: "0 0 10 10", refX: 10 + R * 10 / 11, refY: 5, markerWidth: 11, markerHeight: 11,
                               markerUnits: "userSpaceOnUse", orient: "auto-start-reverse"}, defs);
      el("path", {d: "M0,0 L10,5 L0,10 z", fill: c}, mk);
    });
    const vp = el("g", {id: "ag-vp"}, svg);
    const eg = el("g", {}, vp), ng = el("g", {}, vp);
    G.edges.forEach((e, i) => {
      if (!layout.pos[e.from] || !layout.pos[e.to]) return;
      const p = el("path", {d: edgePath(e), class: "ag-e" + (e.kind === "reads" ? " reads" : "") + (layout.back.has(e) ? " back" : ""),
                            "data-i": i, "marker-end": "url(#ag-arrow)"}, eg);
      el("title", {}, p).textContent = `${human(e.from)} → ${human(e.to)}${e.label && e.label !== "reads" ? ": " + e.label : ""}`;
      e._el = p;
    });
    G.nodes.forEach(n => {
      const p = layout.pos[n.id]; if (!p) return;
      const g = el("g", {class: "ag-n" + (n.kind === "source" ? " ag-src" : ""), transform: `translate(${p.x},${p.y})`, "data-id": n.id}, ng);
      n._el = g;
      if (n.kind === "source") {
        el("rect", {x: -SRC_W / 2, y: -SRC_H / 2, width: SRC_W, height: SRC_H, rx: 9}, g);
        el("text", {y: -2}, g).textContent = n.label;
        el("text", {y: 12, class: "sub"}, g).textContent = (n.detail || "").slice(0, 34);
      } else {
        const a = n.agent ? AG[n.agent] : null, color = a ? a.color : "#d4a72c";
        el("circle", {r: R, fill: "#0d1420"}, g);
        if (a && a.avatar) {
          const cp = el("clipPath", {id: "cp-" + n.agent}, defs); el("circle", {r: R - 3}, cp);
          el("image", {href: "/static/agents/" + a.avatar, x: -(R - 3), y: -(R - 3), width: 2 * (R - 3), height: 2 * (R - 3),
                       "clip-path": `url(#cp-${n.agent})`}, g);
        } else {
          el("text", {y: 5, style: "font-size:15px;fill:#d4a72c"}, g).textContent = n.id.startsWith("1") ? "✉" : "★";
        }
        el("circle", {r: R, class: "ring", stroke: color}, g);
        el("text", {y: R + 16}, g).textContent = n.agent ? (a ? a.display_name || n.agent : n.label) : n.label.replace(/^\d+\s*/, "");
        if (a) el("text", {y: R + 29, class: "sub"}, g).textContent = a.title;
      }
      g.addEventListener("mouseenter", ev => focus(n, ev));
      g.addEventListener("mouseleave", unfocus);
    });
    const src = G.source === "obsidian" ? "your Obsidian vault (Koukss / GoldenBrick Guild)" : "the code (Obsidian map not found)";
    document.getElementById("ag-legend").innerHTML =
      `Solid arrows: hand-offs, read from ${esc(src)}. Dashed arrows: data an agent reads. Dotted arcs: quality report and revision loops (max 2).
       Gold = working now, green = done, red = failed. Drag to pan, scroll to zoom, hover a node for details.`;
    fit(); paint();
  }

  // ---------------------------------------------------------------- pan / zoom
  let vb = null;
  function setVB() { svg.setAttribute("viewBox", vb.join(" ")); }
  function fit() { if (!layout) return; vb = [0, 0, layout.W, layout.H]; setVB(); }
  function bindPanZoom() {
    const s = document.getElementById("ag-svg"); let drag = null;
    s.addEventListener("pointerdown", e => { drag = {x: e.clientX, y: e.clientY, vb: vb.slice()}; s.setPointerCapture(e.pointerId); s.style.cursor = "grabbing"; });
    s.addEventListener("pointerup", () => { drag = null; s.style.cursor = "grab"; });
    s.addEventListener("pointermove", e => {
      if (!drag) return; const k = vb[2] / s.clientWidth;
      vb[0] = drag.vb[0] - (e.clientX - drag.x) * k; vb[1] = drag.vb[1] - (e.clientY - drag.y) * k; setVB();
    });
    s.addEventListener("wheel", e => {
      e.preventDefault(); const f = e.deltaY > 0 ? 1.12 : 1 / 1.12, r = s.getBoundingClientRect();
      const mx = vb[0] + (e.clientX - r.left) / r.width * vb[2], my = vb[1] + (e.clientY - r.top) / r.height * vb[3];
      vb = [mx - (mx - vb[0]) * f, my - (my - vb[1]) * f, vb[2] * f, vb[3] * f]; setVB();
    }, {passive: false});
  }

  // ---------------------------------------------------------------- hover
  function focus(n, ev) {
    const linked = new Set([n.id]);
    G.edges.forEach(e => { if (e.from === n.id || e.to === n.id) { linked.add(e.from); linked.add(e.to); } });
    G.nodes.forEach(m => m._el && m._el.classList.toggle("dim", !linked.has(m.id)));
    G.edges.forEach(e => e._el && e._el.classList.toggle("dim", !(e.from === n.id || e.to === n.id)));
    const outs = G.edges.filter(e => e.from === n.id && e.kind === "handoff").map(e => `→ <b>${esc(human(e.to))}</b>: ${esc(e.label)}`);
    const reads = G.edges.filter(e => e.to === n.id && e.kind === "reads").map(e => esc(G.nodes.find(m => m.id === e.from).label));
    const a = n.agent ? AG[n.agent] : null, tip = document.getElementById("ag-tip");
    tip.innerHTML = `<b>${esc(a ? a.display_name : n.label)}</b>${a ? " · " + esc(a.title) : ""}
      ${a ? `<div style="margin:4px 0;color:#9fb0c8">${esc(a.role)}</div>` : n.detail ? `<div>${esc(n.detail)}</div>` : ""}
      ${reads.length ? `<div>Reads: ${reads.join(", ")}</div>` : ""}${outs.length ? `<div style="margin-top:4px">${outs.join("<br>")}</div>` : ""}
      ${state[n.id] ? `<div style="margin-top:4px">Status: <b>${esc(state[n.id])}</b></div>` : ""}`;
    const w = document.getElementById("ag-wrap").getBoundingClientRect();
    tip.style.left = Math.min(ev.clientX - w.left + 14, w.width - 310) + "px"; tip.style.top = (ev.clientY - w.top + 14) + "px";
    tip.hidden = false;
  }
  function unfocus() {
    G.nodes.forEach(m => m._el && m._el.classList.remove("dim"));
    G.edges.forEach(e => e._el && e._el.classList.remove("dim"));
    document.getElementById("ag-tip").hidden = true;
  }

  // ---------------------------------------------------------------- state painting
  const nodeOf = agent => G.nodes.find(n => n.agent === agent);
  const stepNode = first => G.nodes.find(n => n.kind === "step" && n.id.trim().startsWith(first));
  function paint() {
    if (!G || !svg) return;
    G.nodes.forEach(n => { if (n._el) { n._el.classList.remove("running", "done", "failed", "skipped", "on"); if (state[n.id]) n._el.classList.add(state[n.id]); } });
    G.edges.forEach((e, i) => {
      if (!e._el) return;
      const on = active.has(i), done = !on && e.kind === "handoff" && state[e.from] === "done" && ["done", "running"].includes(state[e.to]) && !layout.back.has(e);
      e._el.classList.toggle("on", on); e._el.classList.toggle("done", done);
      e._el.setAttribute("marker-end", `url(#${on ? "ag-arrow-on" : done ? "ag-arrow-done" : "ag-arrow"})`);
      if (on && e.kind === "reads") G.nodes.find(n => n.id === e.from)._el.classList.add("on");
    });
  }
  function edgesInto(id, kind) { const r = []; G.edges.forEach((e, i) => { if (e.to === id && e.kind === kind) r.push(i); }); return r; }

  function fromJob(j) {                               // live state from the job the page is polling
    for (const k in state) delete state[k]; active.clear();
    if (!G || !j) return;
    const org = j.org || {}, running = j.status === "running";
    const client = stepNode("1"), fin = G.nodes.find(n => n.kind === "step" && n !== client), atlas = nodeOf("ATLAS");
    if (client) state[client.id] = "done";
    const tasks = {}; (org.tasks || []).forEach(t => tasks[t.agent] = t);
    for (const [agent, t] of Object.entries(tasks)) {
      const n = nodeOf(agent); if (!n) continue;
      state[n.id] = t.status === "pending" ? "" : t.status;
      if (t.status === "running") {
        edgesInto(n.id, "reads").forEach(i => active.add(i));
        edgesInto(n.id, "handoff").forEach(i => { if (state[G.edges[i].from] === "done") active.add(i); });
      }
    }
    if (atlas) {
      state[atlas.id] = running ? "running" : org.status ? (org.status === "failed" ? "failed" : "done") : "";
      if (running && !(org.tasks || []).length) {
        edgesInto(atlas.id, "reads").forEach(i => active.add(i));
        edgesInto(atlas.id, "handoff").forEach(i => { if (G.edges[i].from === (client && client.id)) active.add(i); });
      }
    }
    if (fin && !running && ["complete", "partial"].includes(org.status)) state[fin.id] = "done";
  }

  // ---------------------------------------------------------------- replay of the last run's real events
  function caption(html) { document.getElementById("ag-cap").innerHTML = html; }
  function stopReplay() { timers.forEach(clearTimeout); timers = []; replaying = false; }
  function replay() {
    if (!last || !(last.events || []).length) { caption("No run to replay yet. Run an estimate, then open this graph again."); return; }
    stopReplay(); replaying = true;
    for (const k in state) delete state[k]; active.clear();
    const evs = last.events.filter(e => e.agent), maxT = Math.max(1, ...evs.map(e => e.t || 0));
    const client = stepNode("1"), fin = G.nodes.find(n => n.kind === "step" && n !== client);
    if (client) state[client.id] = "done";
    paint();
    let prevAt = -400;
    evs.forEach((ev, idx) => {
      const at = Math.max(prevAt + 450, ((ev.t || 0) / maxT) * 14000); prevAt = at;
      timers.push(setTimeout(() => {
        const n = nodeOf(ev.agent); if (!n) return;
        active.clear();
        if (ev.kind === "done" && ev.agent === "ATLAS") {
          state[n.id] = "done"; if (fin) { state[fin.id] = "done"; G.edges.forEach((e, i) => { if (e.to === fin.id) active.add(i); }); }
        } else if (["result"].includes(ev.kind)) {
          state[n.id] = "done";
        } else if (ev.kind === "error") {
          state[n.id] = ev.agent === "ATLAS" ? "running" : "failed";
        } else {
          if (state[n.id] !== "done") state[n.id] = "running";
          if (["fetch", "start", "tool"].includes(ev.kind)) edgesInto(n.id, "reads").forEach(i => active.add(i));
          if (ev.kind === "start" || (ev.agent === "ATLAS" && idx === 0))
            edgesInto(n.id, "handoff").forEach(i => { if (state[G.edges[i].from] === "done" || G.edges[i].from === (client && client.id)) active.add(i); });
          if (ev.kind === "revision") G.edges.forEach((e, i) => { if (e.from === (nodeOf("VERITAS") || {}).id && layout.back.has(e)) active.add(i); });
        }
        n._el.classList.add("flash"); setTimeout(() => n._el && n._el.classList.remove("flash"), 380);
        paint();
        caption(`<span style="color:#7f8ca3">${(ev.t || 0).toFixed(1)}s · step ${idx + 1}/${evs.length}</span> &nbsp;
          <b>${esc(human(ev.agent))}</b> ${esc(ev.kind)}: ${esc(human(ev.text)).slice(0, 220)}`);
        if (idx === evs.length - 1) timers.push(setTimeout(() => { replaying = false; fromJob(last); paint(); }, 2500));
      }, at));
    });
  }

  // ---------------------------------------------------------------- public API
  const api = {
    async open() {
      buildModal();
      document.getElementById("ag-modal").hidden = false;
      try {
        if (!G) {
          const [g, agents] = await Promise.all([fetch("/api/flowgraph").then(r => r.json()), fetch("/api/agents").then(r => r.json())]);
          G = g; agents.forEach(a => AG[a.name] = a); draw(); bindPanZoom();
        } else fit();
        fromJob(last); paint();
        const n = last && (last.events || []).length;
        document.getElementById("ag-replay").disabled = !n;
        caption(last ? (last.status === "running" ? "Live: the graph follows the agents as they work." :
                        `Last run: ${n} real event(s). Press <b>Replay</b> to watch how the agents fetched data and completed each task.`)
                     : "This is the task flow from your Obsidian map. Run an estimate to see the agents light up live.");
      } catch (e) { caption("Could not load the agent graph."); }
    },
    close() { stopReplay(); document.getElementById("ag-modal").hidden = true; },
    update(j) {                                       // called on every poll of the job
      last = j;
      const m = document.getElementById("ag-modal");
      if (!m || m.hidden || replaying || !G) return;
      fromJob(j); paint();
      document.getElementById("ag-replay").disabled = !(j.events || []).length;
      if (j.status === "running") {
        const ev = (j.events || []).filter(e => e.agent).slice(-1)[0];
        if (ev) caption(`<span style="color:#7f8ca3">live · ${(ev.t || 0).toFixed(1)}s</span> &nbsp;<b>${esc(human(ev.agent))}</b>: ${esc(human(ev.text)).slice(0, 220)}`);
      }
    },
  };
  window.AgentGraph = api;
})();
