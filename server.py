"""GoldenBrick Guild web app (Python standard library only).

    python server.py                  # http://127.0.0.1:8000  (this computer only)
    python server.py --host 0.0.0.0   # let other devices on the Wi-Fi open it (anyone on the
                                      # network can then spend your API credit - demo only)

Security controls here: unguessable job ids, per-browser ownership cookie checked on every job endpoint,
same-origin check on POST, per-IP rate limit, request-size limits, upload re-validation by the input guard,
security headers, job expiry, upload clean-up, and generic error messages (details only in the server log).
"""
from __future__ import annotations

import argparse
import base64
import binascii
import http.cookies
import json
import logging
import os
import re
import secrets
import shutil
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import anthropic

from goldenbrick.agent import run_agent
from goldenbrick import auth, chat, flowgraph
from goldenbrick.agent import make_client, usage_cost
from goldenbrick.agents import directory, run_org
from goldenbrick.agents.state import OrgRun
from goldenbrick.input_guard import ALLOWED, InputRejected
from goldenbrick.render import render_svg
from goldenbrick.report import to_csv, to_html
from goldenbrick.tools import ToolContext, run_tool

log = logging.getLogger("goldenbrick.server")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

HERE = Path(__file__).parent
INDEX = HERE / "web" / "index.html"
MAX_BODY = 40 * 1024 * 1024
SESSION_COOKIE = "gb_session"
ACCOUNT_COOKIE = "gb_account"                # the user's account, sealed with the server key (survives host wipes)
STORE = auth.Store.from_env()                # encrypted accounts + estimates (see goldenbrick/auth.py)
AUTH_RATE: dict[str, list[float]] = {}
AUTH_LIMIT = 20                              # sign-in / sign-up attempts per IP per minute
CHAT_RATE: dict[str, list[float]] = {}
CHAT_LIMIT = 30                              # assistant messages per IP per minute
RATE_LIMIT, RATE_WINDOW = 10, 60.0          # job creations per IP per minute
JOB_TTL, MAX_JOBS = 2 * 3600, 200
JOBS: dict[str, dict] = {}
RATE: dict[str, list[float]] = {}
LOCK = threading.Lock()
# public demo protection: a daily cap on AI spend and on simultaneous analyses (0 = no cap, e.g. on your laptop)
MAX_DAILY_USD = float(os.environ.get("MAX_DAILY_USD", "0") or 0)
DEMO_MODE = os.environ.get("DEMO_MODE") == "1"   # demo link: skip sign-in, every visitor is a guest (the daily AI budget still applies)
DEMO_UID = "demo-guest"
MAX_RUNNING = int(os.environ.get("MAX_RUNNING", "4") or 4)
SPEND = {"day": "", "usd": 0.0}


def _spent_today() -> float:
    today = time.strftime("%Y-%m-%d", time.gmtime())
    if SPEND["day"] != today:
        SPEND.update(day=today, usd=0.0)
    return SPEND["usd"]


def _record_spend(usd: float) -> None:
    with LOCK:
        _spent_today()
        SPEND["usd"] += max(0.0, float(usd or 0))

STATIC_FILES = {"three.min.js": "vendor/three.min.js", "viewer3d.js": "viewer3d.js", "graph.js": "graph.js",
                "qrcode.min.js": "vendor/qrcode.min.js", "auth.js": "auth.js", "chat.js": "chat.js"}
AVATARS = {a["avatar"] for a in directory() if a["avatar"]}
CSP_PAGE = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
CSP_DOC = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'"


def _api_error_message(e: anthropic.APIStatusError) -> str:
    text = str(e).lower()
    if "credit" in text:
        return "Out of API credit - top up in the Anthropic Console."
    if e.status_code == 429:
        return "Claude is rate-limiting requests right now. Wait a minute and try again."
    return f"The AI service returned an error ({e.status_code}). Please try again."


def _run_job(job_id: str, brief: str, paths: list[Path], tmp: Path, engine: str) -> None:
    job = JOBS[job_id]

    def on_event(kind: str, text: str):                     # single-agent engine events
        with LOCK:
            job["events"].append({"agent": None, "kind": kind, "text": text[:600]})

    try:
        if engine == "single":
            res = run_agent(brief, paths, on_event=on_event)          # ask -> no answer, approve -> declined
            boq = res.project.boq()
            meta = {"turns": res.turns, "human_interventions": res.human_interventions, "cost_usd": res.cost_usd,
                    "stop_reason": res.stop_reason}
            drawing = None if boq.get("rejected") else render_svg(res.project)
            with LOCK:
                job.update(status="done", project=res.project, boq=boq, run=meta, summary=res.summary, drawing=drawing)
        else:
            run: OrgRun = job["org_run"]
            run_org(brief, paths, run=run)
            boq = run.project.boq() if run.project else None
            meta = {"turns": sum(t.attempts for t in run.tasks.values()), "human_interventions": 0,
                    "cost_usd": run.cost_usd(), "revisions": run.revisions, "org_status": run.status}
            with LOCK:
                job.update(status="done", project=run.project, boq=boq, run=meta, summary=run.final, drawing=run.drawing)
    except InputRejected as e:
        with LOCK:
            job.update(status="rejected", problems=e.problems)
    except anthropic.APIConnectionError:
        with LOCK:
            job.update(status="error", error="No connection to Claude (network dropped). Check the Wi-Fi and try again.")
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
        with LOCK:
            job.update(status="error", error="The API key in .env is invalid or has no access.")
    except anthropic.APIStatusError as e:
        log.warning("API status error: %s", e)
        with LOCK:
            job.update(status="error", error=_api_error_message(e))
    except Exception:                                      # keep the server alive; never show internals to the browser
        log.exception("job %s failed", job_id[:6])
        with LOCK:
            job.update(status="error", error="Something went wrong on the server. Please try again.")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)             # uploaded files are not kept
        cost = (job.get("run") or {}).get("cost_usd")
        if cost is None and job.get("org_run") is not None:
            cost = job["org_run"].cost_usd()               # failed runs still spent tokens
        _record_spend(cost or 0.0)
        try:                                               # keep the client's estimate, encrypted, in their account
            boq = job.get("boq") or {}
            STORE.save_estimate(job["owner"], {
                "brief": brief[:4000], "status": job.get("status"), "summary": (job.get("summary") or "")[:6000],
                "project": boq.get("project"), "total_usd": boq.get("grand_total_usd"), "quality": boq.get("quality"),
                "estimate_type": boq.get("estimate_type"), "lines": len(boq.get("lines") or []),
                "error": job.get("error"), "files": [p.name.split("_", 1)[-1] for p in paths]})
        except Exception:
            log.exception("could not save estimate")


def _purge_jobs() -> None:
    now = time.time()
    with LOCK:
        for jid in [j for j, v in JOBS.items() if now - v["created"] > JOB_TTL and v["status"] != "running"]:
            del JOBS[jid]
        while len(JOBS) >= MAX_JOBS:
            finished = [j for j, v in JOBS.items() if v["status"] != "running"]
            if not finished:
                break
            del JOBS[min(finished, key=lambda j: JOBS[j]["created"])]


class Handler(BaseHTTPRequestHandler):
    server_version = "GoldenBrick Guild"

    def log_message(self, fmt, *args):  # quieter console
        pass

    # ------------------------------------------------------------ helpers
    def _cookie_value(self, name: str) -> str | None:
        raw = self.headers.get("Cookie")
        if not raw:
            return None
        try:
            c = http.cookies.SimpleCookie(raw)
        except http.cookies.CookieError:
            return None
        return c[name].value if name in c else None

    def _token(self) -> str | None:
        return self._cookie_value(SESSION_COOKIE)

    def _account(self) -> str | None:
        return self._cookie_value(ACCOUNT_COOKIE)

    def _owner(self) -> str | None:
        """The signed-in user's id, from a valid, unexpired session token (None if not signed in)."""
        return STORE.session_user(self._token(), self._account()) or (DEMO_UID if DEMO_MODE else None)

    def _add_cookie(self, name: str, value: str, max_age: int) -> None:
        secure = "; Secure" if os.environ.get("TRUST_PROXY") == "1" and self.headers.get("X-Forwarded-Proto") == "https" else ""
        self._cookies = getattr(self, "_cookies", []) + [f"{name}={value}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}{secure}"]

    def _set_session(self, token: str | None, uid: str | None = None) -> None:
        if token:
            self._add_cookie(SESSION_COOKIE, token, auth.SESSION_TTL)
            if uid:                                     # the account itself, sealed, kept by the browser for a year
                self._add_cookie(ACCOUNT_COOKIE, STORE.account_cookie(uid), 365 * 24 * 3600)
        else:
            self._add_cookie(SESSION_COOKIE, "", 0)     # sign-out ends the session; the account stays remembered

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None, csp: str = CSP_PAGE):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", csp)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        for ck in getattr(self, "_cookies", []):
            self.send_header("Set-Cookie", ck)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj):
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _same_origin(self) -> bool:
        origin = self.headers.get("Origin")
        return not origin or origin.split("://", 1)[-1] == self.headers.get("Host", "")

    def _read_body(self) -> None:
        """Always consume the request body before answering: replying and closing with unread data makes
        the OS reset the connection, and the client would see 'connection aborted' instead of our message."""
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        self._declared = n
        self._raw = self.rfile.read(n) if 0 < n <= MAX_BODY else b""

    def _body(self) -> dict | None:
        n = getattr(self, "_declared", 0)
        if n <= 0 or n > MAX_BODY:
            self._json(413, {"error": "Request too large (max 40 MB)."})
            return None
        try:
            data = json.loads(self._raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._json(400, {"error": "Invalid JSON."})
            return None
        if not isinstance(data, dict):
            self._json(400, {"error": "Invalid request."})
            return None
        return data

    def _job(self, job_id: str) -> dict | None:
        job = JOBS.get(job_id)
        owner = self._owner()
        if not job or not owner or not secrets.compare_digest(job["owner"], owner):
            self._json(404, {"error": "Unknown job."})        # same answer for "missing" and "not yours"
            return None
        return job

    def _view(self, job: dict) -> dict:
        with LOCK:
            view = {k: job[k] for k in ("status", "boq", "run", "summary", "problems", "error") if k in job}
            view["has_drawing"] = bool(job.get("drawing"))
            run: OrgRun | None = job.get("org_run")
        if run is not None:
            with run._lock:
                view["events"] = list(run.events)
            view["org"] = run.public()
        else:
            with LOCK:
                view["events"] = list(job["events"])
        return view

    # ------------------------------------------------------------ routes
    def do_GET(self):
        parts = self.path.split("?")[0].strip("/").split("/")
        if parts == [""]:
            return self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
        if parts == ["subscribe"]:                                 # demo checkout page: no card data is ever sent to the server
            return self._send(200, (HERE / "web" / "subscribe.html").read_bytes(), "text/html; charset=utf-8")
        if parts == ["api", "auth", "me"]:
            uid = self._owner()
            return self._json(200, {"email": STORE.email_of(uid) or "Guest (demo)"}) if uid else self._json(401, {"error": "Please sign in."})
        if parts == ["api", "history"]:
            uid = self._owner()
            if not uid:
                return self._json(401, {"error": "Please sign in."})
            return self._json(200, STORE.estimates(uid))
        if len(parts) == 2 and parts[0] == "static" and parts[1] in STATIC_FILES:      # whitelist, no path traversal
            return self._send(200, (HERE / "web" / STATIC_FILES[parts[1]]).read_bytes(), "text/javascript; charset=utf-8")
        if len(parts) == 3 and parts[:2] == ["static", "agents"] and parts[2] in AVATARS:   # registry whitelist
            ctype = "image/png" if parts[2].endswith(".png") else "image/svg+xml"
            return self._send(200, (HERE / "web" / "agents" / parts[2]).read_bytes(), ctype, csp=CSP_DOC)
        if parts == ["healthz"]:                                   # for the cloud host's health check
            return self._json(200, {"ok": True, "accounts_persist": STORE.key_configured})
        if parts == ["manifest.webmanifest"]:
            return self._send(200, (HERE / "web" / "manifest.webmanifest").read_bytes(), "application/manifest+json")
        if parts == ["icon.svg"]:
            return self._send(200, (HERE / "web" / "icon.svg").read_bytes(), "image/svg+xml", csp=CSP_DOC)
        if parts == ["api", "flowgraph"]:
            return self._json(200, flowgraph.build())
        if parts == ["api", "agents"]:
            return self._json(200, directory())
        if len(parts) >= 3 and parts[:2] == ["api", "jobs"]:
            job = self._job(parts[2])
            if not job:
                return
            if len(parts) == 3:
                return self._json(200, self._view(job))
            if parts[3] == "csv" and job.get("boq"):
                return self._send(200, to_csv(job["boq"]).encode("utf-8-sig"), "text/csv; charset=utf-8",
                                  {"Content-Disposition": 'attachment; filename="goldenbrick_boq.csv"'}, CSP_DOC)
            if parts[3] == "report" and job.get("boq"):
                return self._send(200, to_html(job["boq"], job.get("run"), job.get("drawing")).encode(),
                                  "text/html; charset=utf-8", csp=CSP_DOC)
            if parts[3] == "drawing.svg" and job.get("drawing"):
                return self._send(200, job["drawing"].encode(), "image/svg+xml; charset=utf-8", csp=CSP_DOC)
        self._json(404, {"error": "Not found."})

    def do_POST(self):
        self._read_body()
        if not self._same_origin():
            return self._json(403, {"error": "Cross-origin request refused."})
        parts = self.path.strip("/").split("/")
        if parts[:2] == ["api", "auth"] and len(parts) == 3:
            return self._auth(parts[2])
        if parts == ["api", "chat"]:
            return self._chat()
        if parts == ["api", "jobs"]:
            return self._create_job()
        if len(parts) == 4 and parts[:2] == ["api", "jobs"] and parts[3] == "rfq":
            return self._rfq(parts[2])
        self._json(404, {"error": "Not found."})

    def _rate_limited(self, table: dict | None = None, limit: int | None = None) -> bool:
        table = RATE if table is None else table
        limit = RATE_LIMIT if limit is None else limit
        ip, now = self.client_address[0], time.time()
        if os.environ.get("TRUST_PROXY") == "1":          # behind a cloud load balancer: use the real client address
            fwd = self.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
            ip = fwd or ip
        with LOCK:
            hits = [t for t in table.get(ip, []) if now - t < RATE_WINDOW]
            if len(hits) >= limit:
                table[ip] = hits
                return True
            table[ip] = hits + [now]
        return False

    def _chat(self):
        """Goldie, the assistant: signed-in users only, rate-limited, counted in the daily AI budget."""
        if not self._owner():
            return self._json(401, {"error": "Please sign in first."})
        if self._rate_limited(CHAT_RATE, CHAT_LIMIT):
            return self._json(429, {"error": "You're typing faster than I can think! Wait a few seconds."})
        with LOCK:
            over = MAX_DAILY_USD and _spent_today() >= MAX_DAILY_USD
        if over:
            return self._json(503, {"error": "Today's demo budget for AI has been used up. Please try again tomorrow."})
        body = self._body()
        if body is None:
            return
        history = body.get("messages") if isinstance(body.get("messages"), list) else []
        names = [str(f) for f in body.get("files", [])][:10] if isinstance(body.get("files"), list) else []
        try:
            answer, usage = chat.reply(make_client(), history, names)
        except Exception:
            log.exception("chat failed")
            return self._json(502, {"error": "I couldn't reach my brain just now. Please try again in a moment."})
        _record_spend(usage_cost(usage))
        return self._json(200, answer)

    def _auth(self, action: str):
        if action == "logout":
            STORE.logout(self._token())
            self._set_session(None)
            return self._json(200, {"ok": True})
        if action not in ("signup", "setup-verify", "login", "login-verify"):
            return self._json(404, {"error": "Not found."})
        if self._rate_limited(AUTH_RATE, AUTH_LIMIT):
            return self._json(429, {"error": "Too many attempts. Please wait a minute."})
        body = self._body()
        if body is None:
            return
        try:
            if action == "signup":
                return self._json(200, STORE.signup(body.get("email"), body.get("password"), self._account()))
            if action == "login":
                return self._json(200, {"login_id": STORE.login(body.get("email"), body.get("password"), self._account())})
            done = STORE.finish_setup if action == "setup-verify" else STORE.finish_login
            token, email = done(body.get("id"), body.get("code"))
            self._set_session(token, STORE.session_user(token))
            return self._json(200, {"email": email})
        except auth.AuthError as e:
            return self._json(400, {"error": str(e)})

    def _create_job(self):
        if self._rate_limited():
            return self._json(429, {"error": "Too many requests. Please wait a minute."})
        with LOCK:
            running = sum(1 for j in JOBS.values() if j["status"] == "running")
            over = MAX_DAILY_USD and _spent_today() >= MAX_DAILY_USD
        if over:
            return self._json(503, {"error": "Today's demo budget for AI analyses has been used up. Please try again tomorrow."})
        if running >= MAX_RUNNING:
            return self._json(503, {"error": "Several analyses are running right now. Please try again in a minute."})
        body = self._body()
        if body is None:
            return
        brief = str(body.get("brief") or "").strip()
        files = body.get("files") or []
        engine = "single" if body.get("engine") == "single" else "org"
        if not brief and not isinstance(files, list):
            return self._json(400, {"error": "Invalid request."})
        if not brief and not files:
            return self._json(400, {"error": "Describe the project or attach a drawing."})
        owner = self._owner()
        if not owner:
            return self._json(401, {"error": "Please sign in first."})
        tmp = Path(tempfile.mkdtemp(prefix="goldenbrick_"))
        paths = []
        for i, f in enumerate((files if isinstance(files, list) else [])[:20]):
            if not isinstance(f, dict):
                continue
            name = Path(str(f.get("name", ""))).name                       # strip any path components
            ext = Path(name).suffix.lower()
            stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(name).stem)[:60] or f"file{i}"
            try:
                data = base64.b64decode(str(f.get("data", "")), validate=True)
            except (binascii.Error, ValueError):
                shutil.rmtree(tmp, ignore_errors=True)
                return self._json(400, {"error": f"{name}: could not decode the upload."})
            p = tmp / f"{i:02d}_{stem}{ext}"       # input_guard re-checks type, bytes, size and content
            p.write_bytes(data)
            paths.append(p)
        _purge_jobs()
        job_id = secrets.token_urlsafe(16)                                  # 128 bits: not guessable
        brief = brief or "Analyse the attached project documents."
        job = {"status": "running", "events": [], "owner": owner, "created": time.time(), "engine": engine}
        if engine == "org":
            job["org_run"] = OrgRun(request=brief)
        JOBS[job_id] = job
        threading.Thread(target=_run_job, args=(job_id, brief, paths, tmp, engine), daemon=True).start()
        self._json(202, {"job_id": job_id})

    def _rfq(self, job_id: str):
        """The real lock: an RFQ only leaves after a human typed YES in the page."""
        job = self._job(job_id)
        if not job:
            return
        body = self._body()
        if body is None:
            return
        if job.get("status") != "done" or not job.get("project"):
            return self._json(409, {"error": "There is no finished estimate to send."})
        if body.get("confirm") != "YES":
            return self._json(403, {"error": "Type YES to confirm. Nothing was sent."})
        args = {k: str(body.get(k, "")).strip()[:500] for k in ("supplier_name", "supplier_contact", "message")}
        if not args["supplier_name"] or not args["supplier_contact"]:
            return self._json(400, {"error": "Supplier name and contact are required."})
        ctx = ToolContext(job["project"], approve=lambda s: True)   # approval = the typed YES above
        text, err = run_tool(ctx, "send_rfq_to_supplier", args)
        self._json(400 if err else 200, {"result": text})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    a = ap.parse_args()
    print(f"GoldenBrick Guild running at http://{'localhost' if a.host == '127.0.0.1' else a.host}:{a.port}  (Ctrl+C to stop)")
    print(f"Accepted uploads: {', '.join(sorted(ALLOWED))}")
    Server((a.host, a.port), Handler).serve_forever()


class Server(ThreadingHTTPServer):
    request_queue_size = 128      # the default (5) drops parallel browser requests (images, scripts) on Windows
    daemon_threads = True


if __name__ == "__main__":
    main()
