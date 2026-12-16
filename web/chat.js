/* Goldie, the GoldenBrick assistant: chat by text or voice, attach drawings, and hand the collected project
   details to the estimate form. Voice uses the browser's built-in speech recognition and speech synthesis. */
(function () {
  const css = `
  #gd{max-width:1240px;margin:0 auto 18px;padding:0 24px}
  #gd .card{display:flex;flex-direction:column;gap:10px}
  #gd-head{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
  #gd-head img{width:44px;height:44px;border-radius:50%;border:2px solid #d4a72c}
  #gd-head .t{flex:1;min-width:200px}#gd-head .t b{font-size:16px}#gd-head .t small{display:block;color:var(--muted)}
  #gd-head select,#gd-head button{border:1px solid var(--line);background:transparent;color:var(--ink);border-radius:8px;padding:6px 9px;font:inherit;font-size:13px;cursor:pointer}
  #gd-log{max-height:300px;min-height:120px;overflow:auto;display:flex;flex-direction:column;gap:8px;padding:4px 2px}
  .gd-m{max-width:78%;padding:9px 12px;border-radius:14px;line-height:1.45;white-space:pre-wrap;word-wrap:break-word}
  .gd-m.bot{align-self:flex-start;background:var(--accent-soft);border:1px solid var(--line);border-bottom-left-radius:4px}
  .gd-m.me{align-self:flex-end;background:#d4a72c;color:#1a1408;border-bottom-right-radius:4px}
  .gd-m.sys{align-self:center;background:transparent;color:var(--muted);font-size:12px}
  .gd-m .use{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
  .gd-m .use button{border:0;border-radius:8px;padding:7px 11px;cursor:pointer;font:inherit;font-size:13px;font-weight:600;background:#1b2536;color:#fff}
  .gd-m .use button.go{background:#d4a72c;color:#1a1408}
  .gd-typing{align-self:flex-start;color:var(--muted);font-size:13px}
  #gd-in{display:flex;gap:8px;align-items:flex-end}
  #gd-in textarea{flex:1;min-height:44px;max-height:120px;resize:none;margin:0}
  #gd-in button{border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:10px;width:44px;height:44px;font-size:18px;cursor:pointer;flex:none}
  #gd-in button.send{background:#d4a72c;color:#1a1408;border-color:#d4a72c}
  #gd-in button.rec{background:#e5484d;color:#fff;border-color:#e5484d;animation:gdp 1s infinite}
  @keyframes gdp{50%{box-shadow:0 0 0 6px rgba(229,72,77,.25)}}
  #gd.min #gd-log,#gd.min #gd-in,#gd.min .gd-hint{display:none}
  .gd-hint{font-size:12px;color:var(--muted)}`;
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const LANGS = {en: ["English", "en-US"], ar: ["العربية", "ar-LB"], fr: ["Français", "fr-FR"]};
  const GREET = {
    en: "Hi, I'm Goldie 👋 I'll help you get a GoldenBrick estimate. What would you like to build, and where? You can type, press 🎤 to talk, or 📎 to attach drawings.",
    ar: "أهلاً، أنا غولدي 👋 سأساعدك في الحصول على تقدير من GoldenBrick. ماذا تريد أن تبني، وأين؟ يمكنك الكتابة أو الضغط على 🎤 للتحدث أو 📎 لإرفاق المخططات.",
    fr: "Bonjour, je suis Goldie 👋 Je vous aide à obtenir une estimation GoldenBrick. Que voulez-vous construire, et où ? Écrivez, appuyez sur 🎤 pour parler, ou 📎 pour joindre des plans.",
  };
  let history = [], lang = "en", speak = false, busy = false, rec = null, listening = false;

  function mount() {
    const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    const sec = document.createElement("section"); sec.id = "gd"; sec.setAttribute("aria-label", "GoldenBrick assistant");
    sec.innerHTML = `<div class="card">
      <div id="gd-head"><img src="/static/agents/ATLAS.png" alt="">
        <div class="t"><b>Goldie · your GoldenBrick assistant</b><small>Tell me about your project by text or voice. I'll fill in the estimate form for you.</small></div>
        <select id="gd-lang" aria-label="Language">${Object.entries(LANGS).map(([k, v]) => `<option value="${k}">${v[0]}</option>`).join("")}</select>
        <button type="button" id="gd-voice" aria-pressed="false" title="Read Goldie's replies aloud">🔈 Voice replies: off</button>
        <button type="button" id="gd-min" title="Hide or show the chat">Hide</button></div>
      <div id="gd-log" role="log" aria-live="polite"></div>
      <div id="gd-in">
        <button type="button" id="gd-att" title="Attach drawings (PDF, JPG, PNG, WEBP)" aria-label="Attach drawings">📎</button>
        <textarea id="gd-txt" rows="1" placeholder="e.g. 150 m² family house in Byblos, budget 60k, sea view" aria-label="Message"></textarea>
        <button type="button" id="gd-mic" title="Talk to Goldie" aria-label="Speak">🎤</button>
        <button type="button" id="gd-send" class="send" title="Send" aria-label="Send">➤</button></div>
      <div class="gd-hint" id="gd-hint">Goldie helps you prepare the request. The agent team makes the actual estimate when you press "Analyse my project".</div></div>`;
    const main = document.querySelector("main"); main.parentNode.insertBefore(sec, main);
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { const m = document.getElementById("gd-mic"); m.disabled = true; m.title = "Voice input needs Chrome or Edge"; m.style.opacity = .4; }
    if (!window.speechSynthesis) document.getElementById("gd-voice").hidden = true;
    document.getElementById("gd-send").onclick = send;
    document.getElementById("gd-txt").addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } });
    document.getElementById("gd-mic").onclick = toggleMic;
    document.getElementById("gd-att").onclick = () => document.getElementById("picker").click();
    document.getElementById("gd-lang").onchange = e => { lang = e.target.value; document.getElementById("gd-txt").dir = lang === "ar" ? "rtl" : "auto"; if (!history.length) greet(); };
    document.getElementById("gd-voice").onclick = e => {
      speak = !speak; e.target.textContent = `🔈 Voice replies: ${speak ? "on" : "off"}`; e.target.setAttribute("aria-pressed", speak);
      if (!speak && window.speechSynthesis) speechSynthesis.cancel();
    };
    document.getElementById("gd-min").onclick = e => { sec.classList.toggle("min"); e.target.textContent = sec.classList.contains("min") ? "Show" : "Hide"; };
    // tell Goldie when drawings are attached anywhere on the page
    const picker = document.getElementById("picker");
    picker.addEventListener("change", () => setTimeout(noteFiles, 50));
    document.addEventListener("drop", () => setTimeout(noteFiles, 50));
    greet();
  }

  let lastFileCount = 0;
  function attached() { try { return (typeof files !== "undefined" ? files : []).map(f => f.name); } catch (e) { return []; } }
  function noteFiles() {
    const names = attached();
    if (names.length > lastFileCount) add("sys", `📎 Attached: ${names.slice(lastFileCount).join(", ")}`);
    lastFileCount = names.length;
  }

  function greet() {
    document.getElementById("gd-log").innerHTML = "";
    add("bot", GREET[lang]); history = [];
  }

  function add(who, text, extra) {
    const log = document.getElementById("gd-log"), d = document.createElement("div");
    d.className = "gd-m " + who; d.textContent = text;
    if (lang === "ar") d.dir = "auto";
    if (extra) d.appendChild(extra);
    log.appendChild(d); log.scrollTop = log.scrollHeight; return d;
  }

  async function send() {
    const box = document.getElementById("gd-txt"), text = box.value.trim();
    if (!text || busy) return;
    box.value = ""; add("me", text); history.push({role: "user", text});
    busy = true;
    const typing = document.createElement("div"); typing.className = "gd-typing"; typing.textContent = "Goldie is typing…";
    document.getElementById("gd-log").appendChild(typing);
    try {
      const r = await fetch("/api/chat", {method: "POST", headers: {"Content-Type": "application/json"},
                                         body: JSON.stringify({messages: history, files: attached()})});
      const d = await r.json().catch(() => ({}));
      typing.remove();
      if (!r.ok) { add("sys", d.error || "Something went wrong."); history.pop(); return; }
      history.push({role: "assistant", text: d.reply});
      add("bot", d.reply, d.ready ? actions(d.fields || {}) : null);
      say(d.reply);
    } catch (e) { typing.remove(); add("sys", "No connection to the server."); history.pop(); }
    finally { busy = false; }
  }

  function actions(f) {
    const wrap = document.createElement("div"); wrap.className = "use";
    const use = document.createElement("button"); use.textContent = "Use these details"; use.onclick = () => fill(f, false);
    const go = document.createElement("button"); go.className = "go"; go.textContent = "Use and analyse now ▶"; go.onclick = () => fill(f, true);
    wrap.append(use, go); return wrap;
  }

  function fill(f, run) {
    const set = (id, v) => { const el = document.getElementById(id); if (el && v !== null && v !== undefined && v !== "") el.value = v; };
    set("ptype", f.project_type); set("parea", f.area_m2); set("pbudget", f.budget_usd); set("ploc", f.location);
    set("pquality", f.quality);
    if (f.notes) document.getElementById("brief").value = f.notes;
    add("sys", "✓ Details copied into the estimate form below.");
    if (window.showView) window.showView("new");
    document.getElementById("ptype").scrollIntoView({behavior: "smooth", block: "center"});
    if (run) setTimeout(() => document.getElementById("run").click(), 400);
  }

  function say(text) {
    if (!speak || !window.speechSynthesis) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text.replace(/[\u{1F300}-\u{1FAFF}]/gu, ""));
    u.lang = LANGS[lang][1];
    const v = speechSynthesis.getVoices().find(x => x.lang && x.lang.toLowerCase().startsWith(lang));
    if (v) u.voice = v;
    speechSynthesis.speak(u);
  }

  function toggleMic() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition, btn = document.getElementById("gd-mic");
    if (!SR) return;
    if (listening && rec) { rec.stop(); return; }
    rec = new SR(); rec.lang = LANGS[lang][1]; rec.interimResults = true; rec.continuous = false;
    const box = document.getElementById("gd-txt"), before = box.value;
    rec.onresult = e => { box.value = (before + " " + Array.from(e.results).map(r => r[0].transcript).join(" ")).trim(); };
    rec.onerror = e => add("sys", e.error === "not-allowed" ? "Microphone access was blocked. Allow it in the browser's address bar to talk to Goldie." : "I couldn't hear that. Try again or type instead.");
    rec.onend = () => { listening = false; btn.classList.remove("rec"); btn.textContent = "🎤"; if (box.value.trim() && box.value !== before) send(); };
    listening = true; btn.classList.add("rec"); btn.textContent = "■";
    if (window.speechSynthesis) speechSynthesis.cancel();
    rec.start();
  }

  mount();
})();
