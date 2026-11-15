/* Sign-in / sign-up with two-step verification (authenticator app), the signed-in user bar and the
   encrypted estimate history. The session lives in an HttpOnly cookie the page's JavaScript cannot read. */
(function () {
  const css = `
  #au-ov{position:fixed;inset:0;z-index:80;background:radial-gradient(circle at 50% 30%,#1a2740,#07090e 75%);display:flex;align-items:center;justify-content:center;padding:16px;overflow:auto}
  #au-ov[hidden],#au-hist[hidden]{display:none!important}
  #au-card{width:min(420px,100%);background:#10151f;border:1px solid #2a3650;border-radius:16px;padding:26px;color:#dfe6f2;box-shadow:0 30px 80px rgba(0,0,0,.55)}
  #au-card h1{margin:0 0 4px;font-size:22px;color:#fff}#au-card h1 span{color:#d4a72c}
  #au-card p{margin:6px 0 14px;color:#9aa8bf;font-size:14px}
  #au-card label{display:block;font-size:13px;color:#9aa8bf;margin:10px 0 4px}
  #au-card input{width:100%;box-sizing:border-box;padding:11px 12px;border-radius:9px;border:1px solid #2c3a55;background:#0a0e15;color:#fff;font:inherit}
  #au-card input:focus{outline:2px solid #d4a72c;border-color:transparent}
  #au-card .code{letter-spacing:.5em;text-align:center;font-size:22px}
  #au-card button.main{width:100%;margin-top:16px;padding:12px;border:0;border-radius:10px;background:#d4a72c;color:#1a1408;font-weight:700;font:inherit;font-weight:700;cursor:pointer}
  #au-card button.main:disabled{opacity:.6;cursor:wait}
  #au-card .link{background:none;border:0;color:#d4a72c;cursor:pointer;font:inherit;padding:0;text-decoration:underline}
  #au-card .err{background:#3a1416;border:1px solid #6b2328;color:#ffb3b8;border-radius:8px;padding:8px 10px;font-size:13px;margin-top:12px}
  #au-card .ok{color:#7ad69b;font-size:13px}
  #au-qr{background:#fff;padding:10px;border-radius:10px;width:184px;height:184px;margin:8px auto}
  #au-secret{font-family:ui-monospace,Consolas,monospace;font-size:13px;word-break:break-all;background:#0a0e15;border:1px dashed #2c3a55;border-radius:8px;padding:8px;text-align:center;color:#f2d27a}
  #au-card .steps{font-size:12px;color:#7f8ca3;margin-top:14px;border-top:1px solid #1e2838;padding-top:10px}
  #au-bar{margin-left:auto;display:flex;gap:8px;align-items:center;font-size:13px;flex-wrap:wrap}
  #au-bar .who{color:var(--muted)}#au-bar button{border:1px solid var(--line);background:transparent;color:var(--ink);border-radius:8px;padding:6px 10px;cursor:pointer;font:inherit}
  #au-hist{position:fixed;inset:0;z-index:60;background:rgba(5,8,14,.7);display:flex;align-items:center;justify-content:center;padding:16px}
  #au-hbox{background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:14px;width:min(760px,100%);max-height:88vh;overflow:auto;padding:18px}
  #au-hbox table{width:100%;border-collapse:collapse;font-size:13px}#au-hbox td,#au-hbox th{padding:7px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}`;
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const post = (url, body) => fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body || {})})
    .then(async r => ({ok: r.ok, data: await r.json().catch(() => ({}))}));
  let state = {mode: "login", id: null, email: ""};

  function mount() {
    const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    const ov = document.createElement("div"); ov.id = "au-ov"; ov.hidden = true;
    ov.innerHTML = `<div id="au-card" role="dialog" aria-modal="true" aria-labelledby="au-title"></div>`;
    document.body.appendChild(ov);
    const h = document.createElement("div"); h.id = "au-hist"; h.hidden = true;
    h.innerHTML = `<div id="au-hbox"></div>`; document.body.appendChild(h);
    h.addEventListener("click", e => { if (e.target === h) h.hidden = true; });
    const bar = document.createElement("div"); bar.id = "au-bar";
    const header = document.querySelector("header"); if (header) { header.style.display = "flex"; header.style.alignItems = "center"; header.style.gap = "14px"; header.style.flexWrap = "wrap"; header.appendChild(bar); }
  }

  function render(err) {
    const c = document.getElementById("au-card"), m = state.mode;
    const head = `<h1 id="au-title">GoldenBrick Guild<span>.</span></h1>`;
    const e = err ? `<div class="err" role="alert">${esc(err)}</div>` : "";
    if (m === "login") c.innerHTML = `${head}<p>Sign in to get your estimate. Your projects are stored encrypted and only you can see them.</p>
      <form id="au-f"><label for="au-e">Email</label><input id="au-e" type="email" autocomplete="email" required value="${esc(state.email)}">
      <label for="au-p">Password</label><input id="au-p" type="password" autocomplete="current-password" required>
      <button class="main" type="submit">Continue</button>${e}</form>
      <p style="margin-top:14px">New here? <button class="link" data-go="signup">Create an account</button></p>`;
    if (m === "signup") c.innerHTML = `${head}<p>Create your account. A real email is required, and sign-in is protected by a second step.</p>
      <form id="au-f"><label for="au-e">Email</label><input id="au-e" type="email" autocomplete="email" required value="${esc(state.email)}">
      <label for="au-p">Password (10+ characters, letters and numbers)</label><input id="au-p" type="password" autocomplete="new-password" minlength="10" required>
      <label for="au-p2">Repeat password</label><input id="au-p2" type="password" autocomplete="new-password" required>
      <button class="main" type="submit">Create account</button>${e}</form>
      <p style="margin-top:14px">Already have an account? <button class="link" data-go="login">Sign in</button></p>`;
    if (m === "setup") c.innerHTML = `${head}<p><b>Step 2 of 2 · turn on two-step sign-in.</b> Scan this QR code with Google Authenticator, Microsoft Authenticator or Authy, then type the 6-digit code it shows.</p>
      <div id="au-qr" aria-label="QR code for your authenticator app"></div>
      <div id="au-secret" title="Or type this key into the app">${esc(state.secret)}</div>
      <form id="au-f"><label for="au-c">6-digit code</label><input id="au-c" class="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" pattern="[0-9]{6}" required>
      <button class="main" type="submit">Verify and finish</button>${e}</form>
      <div class="steps">No phone app? The key above works in any TOTP app. Codes change every 30 seconds and each one works only once.</div>`;
    if (m === "code") c.innerHTML = `${head}<p><b>Two-step sign-in.</b> Open your authenticator app and type the current 6-digit code for GoldenBrick Guild.</p>
      <form id="au-f"><label for="au-c">6-digit code</label><input id="au-c" class="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" pattern="[0-9]{6}" required>
      <button class="main" type="submit">Sign in</button>${e}</form>
      <p style="margin-top:14px"><button class="link" data-go="login">Back</button></p>`;
    c.querySelectorAll("[data-go]").forEach(b => b.onclick = () => { state.mode = b.dataset.go; render(); });
    if (m === "setup" && window.QRCode) new QRCode(document.getElementById("au-qr"), {text: state.uri, width: 164, height: 164, correctLevel: QRCode.CorrectLevel.M});
    const f = document.getElementById("au-f"); f.onsubmit = submit;
    const first = f.querySelector("input:not([value]), input[value='']") || f.querySelector("input"); if (first) first.focus();
  }

  async function submit(ev) {
    ev.preventDefault();
    const btn = ev.target.querySelector("button.main"); btn.disabled = true;
    const v = id => (document.getElementById(id) || {}).value || "";
    let r;
    try {
      if (state.mode === "login") {
        state.email = v("au-e");
        r = await post("/api/auth/login", {email: state.email, password: v("au-p")});
        if (r.ok) { state = {...state, mode: "code", id: r.data.login_id}; return render(); }
      } else if (state.mode === "signup") {
        state.email = v("au-e");
        if (v("au-p") !== v("au-p2")) return render("The two passwords do not match.");
        r = await post("/api/auth/signup", {email: state.email, password: v("au-p")});
        if (r.ok) { state = {...state, mode: "setup", id: r.data.setup_id, secret: r.data.secret, uri: r.data.otpauth_uri}; return render(); }
      } else {
        r = await post(state.mode === "setup" ? "/api/auth/setup-verify" : "/api/auth/login-verify", {id: state.id, code: v("au-c")});
        if (r.ok) return signedIn(r.data.email);
      }
      render(r.data.error || "Something went wrong. Please try again.");
    } catch (e) { render("No connection to the server. Please try again."); }
  }

  function signedIn(email) {
    state = {mode: "login", id: null, email};
    document.getElementById("au-ov").hidden = true;
    document.getElementById("au-bar").innerHTML = `<span class="who">Signed in as <b>${esc(email)}</b></span>
      <button type="button" id="au-h">My estimates</button><button type="button" id="au-out">Sign out</button>`;
    document.getElementById("au-out").onclick = async () => { await post("/api/auth/logout"); location.reload(); };
    document.getElementById("au-h").onclick = history;
  }

  function showAuth(mode) {
    state.mode = mode || state.mode || "login";
    document.getElementById("au-bar").innerHTML = "";
    document.getElementById("au-ov").hidden = false; render();
  }

  async function history() {
    const box = document.getElementById("au-hbox"); document.getElementById("au-hist").hidden = false;
    box.innerHTML = "Loading…";
    const r = await fetch("/api/history"); if (r.status === 401) { document.getElementById("au-hist").hidden = true; return showAuth("login"); }
    const list = await r.json();
    const money = n => n == null ? "-" : "$" + Math.round(n).toLocaleString();
    box.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center"><h2 style="margin:0">My estimates</h2><button type="button" id="au-hc" style="border:1px solid var(--line);background:transparent;color:var(--ink);border-radius:8px;padding:6px 10px;cursor:pointer">Close</button></div>
      <p style="color:var(--muted);font-size:13px">Stored encrypted (AES-256-GCM) and readable only after you sign in.</p>` +
      (list.length ? `<table><thead><tr><th>When</th><th>Project / brief</th><th>Result</th><th>Total</th></tr></thead><tbody>` +
        list.map(e => `<tr><td>${esc(new Date(e.created * 1000).toLocaleString())}</td><td><b>${esc(e.project || "")}</b><br><span style="color:var(--muted)">${esc((e.brief || "").slice(0, 160))}</span></td>
          <td>${esc(e.status || "")}${e.lines ? " · " + e.lines + " lines" : ""}</td><td>${money(e.total_usd)}</td></tr>`).join("") + `</tbody></table>`
        : `<p>No estimates yet. Run one and it will appear here.</p>`);
    document.getElementById("au-hc").onclick = () => document.getElementById("au-hist").hidden = true;
  }

  // any API call that answers 401 (session expired or signed out) brings the sign-in screen back
  const origFetch = window.fetch.bind(window);
  window.fetch = async (...args) => {
    const res = await origFetch(...args);
    const url = String(args[0] && args[0].url || args[0] || "");
    if (res.status === 401 && url.startsWith("/api/") && !url.startsWith("/api/auth/")) showAuth("login");
    return res;
  };

  mount();
  origFetch("/api/auth/me").then(r => r.ok ? r.json().then(d => signedIn(d.email)) : showAuth("login")).catch(() => showAuth("login"));
})();
