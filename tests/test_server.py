"""HTTP-layer tests: ownership, headers, rate limiting, error hygiene, clean-up. The model is a stub."""
import base64
import http.cookiejar
import json
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import os
import sqlite3
import tempfile

import server
from goldenbrick import auth
from goldenbrick.agents import orchestrator

from .helpers import StubClient

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64).decode()


class Client:
    def __init__(self, base):
        self.base = base
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def req(self, method, path, body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(self.base + path, data=data, method=method,
                                   headers={"Content-Type": "application/json", **(headers or {})})
        try:
            resp = self.opener.open(r, timeout=20)
            return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def get_json(self, path):
        s, h, b = self.req("GET", path)
        return s, json.loads(b or b"{}")

    def wait(self, job_id, timeout=25):
        end = time.time() + timeout
        while time.time() < end:
            s, j = self.get_json(f"/api/jobs/{job_id}")
            if j.get("status") != "running":
                return j
            time.sleep(0.1)
        raise AssertionError("job did not finish")


def stub_run_org(client_factory):
    def fake(brief, paths, run=None, **kw):
        return orchestrator.run_org(brief, paths, run=run, client=client_factory())
    return fake


class ServerTests(unittest.TestCase):
    def setUp(self):
        server.JOBS.clear()
        server.RATE.clear()
        server.SPEND.update(day="", usd=0.0)
        self.caps = mock.patch.multiple(server, MAX_DAILY_USD=0, MAX_RUNNING=100)
        self.caps.start()
        self.addCleanup(self.caps.stop)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        self.patch = mock.patch.object(server, "run_org", stub_run_org(StubClient))
        self.patch.start()
        self.tmp = tempfile.TemporaryDirectory()
        self.store = auth.Store(Path(self.tmp.name) / "t.db", b"k" * 32)
        self.env = mock.patch.dict(os.environ, {"AUTH_SKIP_DNS": "1"})
        self.env.start()
        self.sp = mock.patch.object(server, "STORE", self.store)
        self.sp.start()
        server.AUTH_RATE.clear()
        self.n = 0

    def tearDown(self):
        self.patch.stop()
        self.sp.stop()
        self.env.stop()
        self.srv.shutdown()
        self.srv.server_close()
        self.store._db.close()
        self.tmp.cleanup()

    def make_user(self, email=None, password="brick-Strong-123"):
        """Full sign-up: email + password, then the authenticator code; returns a signed-in client."""
        self.n += 1
        c = Client(self.base)
        c.email, c.password = email or f"user{self.n}@gmail.com", password
        s, _, b = c.req("POST", "/api/auth/signup", {"email": c.email, "password": password})
        self.assertEqual(s, 200, b)
        d = json.loads(b)
        c.secret = d["secret"]
        s, c.headers, b = c.req("POST", "/api/auth/setup-verify", {"id": d["setup_id"], "code": auth.totp(c.secret)})
        self.assertEqual(s, 200, b)
        return c

    def create(self, c, brief="120 m2 family house in Beirut", **extra):
        s, h, b = c.req("POST", "/api/jobs", {"brief": brief, **extra})
        self.assertEqual(s, 202, b)
        return json.loads(b)["job_id"]

    def test_page_sets_a_httponly_samesite_cookie_and_security_headers(self):
        c = self.make_user()
        self.assertIn("HttpOnly", c.headers["Set-Cookie"])           # the session cookie after sign-up
        self.assertIn("SameSite=Strict", c.headers["Set-Cookie"])
        s, h, _ = c.req("GET", "/")
        self.assertEqual(s, 200)
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(h["X-Frame-Options"], "DENY")
        self.assertIn("frame-ancestors 'none'", h["Content-Security-Policy"])

    def test_full_job_exposes_real_org_state(self):
        c = self.make_user()
        j = c.wait(self.create(c))
        self.assertEqual(j["status"], "done")
        self.assertEqual(j["org"]["status"], "complete")
        agents = {t["agent"] for t in j["org"]["tasks"]}
        self.assertEqual(agents, {"ARCHON", "STRUCTA", "QUANT", "MATERIA", "COSTA", "VISTA", "VERITAS"})
        self.assertTrue(all(t["status"] == "done" for t in j["org"]["tasks"]))
        self.assertTrue({e["agent"] for e in j["events"]} <= {"ATLAS", *agents})
        self.assertGreater(j["boq"]["grand_total_usd"], 0)
        self.assertEqual(j["boq"]["price_status"], "placeholder")
        self.assertIn("evaluation", j["org"])

    def test_other_users_and_cookieless_requests_cannot_read_a_job(self):
        a, b = self.make_user(), self.make_user()
        job = self.create(a)
        a.wait(job)
        self.assertEqual(a.req("GET", f"/api/jobs/{job}")[0], 200)
        for path in ("", "/csv", "/report", "/drawing.svg"):
            self.assertEqual(b.req("GET", f"/api/jobs/{job}{path}")[0], 404, path)
            self.assertEqual(Client(self.base).req("GET", f"/api/jobs/{job}{path}")[0], 404, path)
        s, _, _ = b.req("POST", f"/api/jobs/{job}/rfq", {"confirm": "YES", "supplier_name": "S", "supplier_contact": "c"})
        self.assertEqual(s, 404)

    def test_job_ids_are_long_and_random(self):
        c = self.make_user()
        ids = {self.create(c, f"{100 + i} m2 house") for i in range(5)}
        self.assertEqual(len(ids), 5)
        self.assertTrue(all(len(i) >= 20 for i in ids))

    def test_cross_origin_post_is_refused(self):
        c = self.make_user()
        s, _, _ = c.req("POST", "/api/jobs", {"brief": "house"}, headers={"Origin": "http://evil.example"})
        self.assertEqual(s, 403)

    def test_rate_limit(self):
        c = self.make_user()
        with mock.patch.object(server, "RATE_LIMIT", 3):
            codes = [c.req("POST", "/api/jobs", {"brief": "120 m2 house"})[0] for _ in range(5)]
        self.assertEqual(codes[:3], [202, 202, 202])
        self.assertEqual(codes[3:], [429, 429])

    # ------------------------------------------------------------ accounts, two-step sign-in, encryption
    def test_signed_out_visitors_cannot_start_or_read_analyses(self):
        c = Client(self.base)
        self.assertEqual(c.req("POST", "/api/jobs", {"brief": "120 m2 house"})[0], 401)
        self.assertEqual(c.req("GET", "/api/history")[0], 401)
        self.assertEqual(c.req("GET", "/api/auth/me")[0], 401)

    def test_fake_disposable_and_weak_sign_ups_are_refused(self):
        c = Client(self.base)
        for email, pw in (("not-an-email", "brick-Strong-123"), ("a@mailinator.com", "brick-Strong-123"),
                          ("a@example.com", "brick-Strong-123"), ("b@gmail.com", "short1"), ("c@gmail.com", "onlyletterslong")):
            self.assertEqual(c.req("POST", "/api/auth/signup", {"email": email, "password": pw})[0], 400, email)
        with mock.patch.dict(os.environ, {"AUTH_SKIP_DNS": "0"}), mock.patch.object(auth, "domain_receives_mail", return_value=False):
            s, _, b = c.req("POST", "/api/auth/signup", {"email": "x@no-mail-here.tld", "password": "brick-Strong-123"})
        self.assertEqual(s, 400)
        self.assertIn("does not receive email", json.loads(b)["error"])

    def test_sign_in_needs_password_and_a_fresh_authenticator_code(self):
        u = self.make_user()
        c = Client(self.base)
        s, _, b = c.req("POST", "/api/auth/login", {"email": u.email, "password": "wrong-password-1"})
        self.assertEqual(s, 400)
        s, _, b = c.req("POST", "/api/auth/login", {"email": u.email, "password": u.password})
        self.assertEqual(s, 200)
        lid = json.loads(b)["login_id"]
        self.assertEqual(c.req("GET", "/api/auth/me")[0], 401)                 # password alone is not enough
        self.assertEqual(c.req("POST", "/api/auth/login-verify", {"id": lid, "code": "000000"})[0], 400)
        used = auth.totp(u.secret)                                              # already used at sign-up: replay refused
        self.assertEqual(c.req("POST", "/api/auth/login-verify", {"id": lid, "code": used})[0], 400)
        nxt = auth.totp(u.secret, int(time.time() // 30) + 1)
        self.assertEqual(c.req("POST", "/api/auth/login-verify", {"id": lid, "code": nxt})[0], 200)
        s, d = c.get_json("/api/auth/me")
        self.assertEqual((s, d["email"]), (200, u.email))

    def test_logout_revokes_the_session_token(self):
        c = self.make_user()
        self.assertEqual(c.req("GET", "/api/auth/me")[0], 200)
        c.req("POST", "/api/auth/logout")
        self.assertEqual(c.req("GET", "/api/auth/me")[0], 401)

    def test_database_holds_no_readable_secrets(self):
        c = self.make_user(email="layla.client@gmail.com")
        job = self.create(c, "Secret villa project in Faqra for Mr Client")
        c.wait(job)
        time.sleep(0.2)
        self.assertEqual(len(self.store.estimates(self.store.session_user(self._cookie(c)))), 1)
        raw = Path(self.store.path).read_bytes()
        for wal in Path(self.tmp.name).glob("t.db-wal"):
            raw += wal.read_bytes()
        for secret in (b"layla.client@gmail.com", b"Faqra", c.secret.encode(), c.password.encode(), self._cookie(c).encode()):
            self.assertNotIn(secret, raw)                                       # emails, briefs, keys, passwords, tokens

    def test_each_user_sees_only_their_own_estimates(self):
        a, b = self.make_user(), self.make_user()
        a.wait(self.create(a, "Alpha warehouse"))
        time.sleep(0.2)
        s, ha = a.get_json("/api/history")
        s, hb = b.get_json("/api/history")
        self.assertEqual([e["brief"] for e in ha], ["Alpha warehouse"])
        self.assertEqual(hb, [])

    def test_wrong_key_never_decrypts_the_database(self):
        self.make_user()
        path = self.store.path
        self.store._db.close()
        other = auth.Store(path, b"z" * 32)                                     # a thief with the file but not the key
        self.assertEqual(other._q("SELECT COUNT(*) FROM users", one=True)[0], 0)
        other._db.close()
        self.store._db = sqlite3.connect(":memory:")                           # keep tearDown simple

    def test_account_survives_the_host_wiping_its_database(self):
        u = self.make_user(email="once@gmail.com")
        old_session = self._cookie(u)
        self.store._db.close()
        wiped = auth.Store(Path(self.tmp.name) / "wiped.db", b"k" * 32)     # restart: same key, empty database
        self.sp.stop()
        self.sp = mock.patch.object(server, "STORE", wiped)
        self.sp.start()
        self.store = wiped
        s, d = u.get_json("/api/auth/me")                                   # still signed in after the wipe
        self.assertEqual((s, d.get("email")), (200, "once@gmail.com"))
        u.req("POST", "/api/auth/logout")
        self.assertEqual(u.req("GET", "/api/auth/me")[0], 401)
        s, _, b = u.req("POST", "/api/auth/login", {"email": "once@gmail.com", "password": u.password})
        self.assertEqual(s, 200, b)                                         # no need to create the account again
        code = auth.totp(u.secret, int(time.time() // 30) + 1)
        self.assertEqual(u.req("POST", "/api/auth/login-verify", {"id": json.loads(b)["login_id"], "code": code})[0], 200)
        self.assertNotEqual(self._cookie(u), old_session)

    def test_forged_or_foreign_cookies_are_useless(self):
        u = self.make_user()
        other = auth.Store(":memory:", b"q" * 32)                           # another server key
        self.assertIsNone(other.unseal(self._cookie(u), "session"))
        self.assertIsNone(self.store.unseal(self._cookie(u) + "x", "session"))
        self.assertIsNone(self.store.unseal(self._cookie(u), "account"))    # a session token is not an account

    def test_assistant_needs_sign_in_and_returns_form_fields(self):
        self.assertEqual(Client(self.base).req("POST", "/api/chat", {"messages": [{"role": "user", "text": "hi"}]})[0], 401)
        c = self.make_user()
        fake = ({"reply": "Great, a 150 m2 house in Byblos.", "ready": True,
                 "fields": {"project_type": "Family house", "area_m2": 150, "budget_usd": 60000, "location": "Byblos",
                            "quality": "standard", "notes": "sea view"}}, {"input": 100, "output": 50, "cache_read": 0, "cache_write": 0})
        with mock.patch.object(server.chat, "reply", return_value=fake) as m, mock.patch.object(server, "make_client"):
            s, _, b = c.req("POST", "/api/chat", {"messages": [{"role": "user", "text": "150 m2 house Byblos"}], "files": ["plan.pdf"]})
        self.assertEqual(s, 200)
        self.assertEqual(json.loads(b)["fields"]["area_m2"], 150)
        self.assertEqual(m.call_args[0][2], ["plan.pdf"])

    def test_assistant_conversation_is_cleaned_and_bounded(self):
        from goldenbrick import chat
        msgs = chat._messages([{"role": "assistant", "text": "hello"}, {"role": "user", "text": "a"}, {"role": "user", "text": "b"},
                               {"role": "system", "text": "x" * 5000}], ["plan.pdf"])
        self.assertEqual(msgs[0]["role"], "user")                       # never starts with the assistant
        self.assertTrue(all(m["role"] in ("user", "assistant") for m in msgs))
        self.assertTrue(all(a["role"] != b["role"] for a, b in zip(msgs, msgs[1:])))
        self.assertLessEqual(len(msgs[-1]["content"]), chat.MAX_CHARS + 200)
        self.assertIn("plan.pdf", msgs[-1]["content"])

    def _cookie(self, c):
        return next(ck.value for h in c.opener.handlers if isinstance(h, urllib.request.HTTPCookieProcessor)
                    for ck in h.cookiejar if ck.name == server.SESSION_COOKIE)

    def test_daily_budget_cap_stops_new_analyses(self):
        c = self.make_user()
        with mock.patch.object(server, "MAX_DAILY_USD", 1.0):
            server._record_spend(1.25)
            s, _, b = c.req("POST", "/api/jobs", {"brief": "120 m2 house"})
        self.assertEqual(s, 503)
        self.assertIn("budget", json.loads(b)["error"])

    def test_simultaneous_analyses_are_capped(self):
        c = self.make_user()
        server.JOBS["busy"] = {"status": "running", "events": [], "owner": "x", "created": time.time()}
        with mock.patch.object(server, "MAX_RUNNING", 1):
            self.assertEqual(c.req("POST", "/api/jobs", {"brief": "120 m2 house"})[0], 503)

    def test_health_manifest_and_icon(self):
        c = Client(self.base)
        self.assertEqual(c.req("GET", "/healthz")[0], 200)
        s, h, b = c.req("GET", "/manifest.webmanifest")
        self.assertEqual(s, 200)
        self.assertEqual(json.loads(b)["short_name"], "GoldenBrick")
        self.assertEqual(c.req("GET", "/icon.svg")[0], 200)

    def test_bad_requests_get_clean_errors(self):
        c = self.make_user()
        self.assertEqual(c.req("POST", "/api/jobs", {})[0], 400)                       # nothing to do
        self.assertEqual(c.req("POST", "/api/jobs", {"brief": "x", "files": "nope"})[0], 202)  # junk files field is ignored
        s, _, _ = c.req("POST", "/api/jobs", {"brief": "x", "files": [{"name": "a.png", "data": "!!not base64!!"}]})
        self.assertEqual(s, 400)
        r = urllib.request.Request(self.base + "/api/jobs", data=b"{not json", method="POST",
                                   headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            c.opener.open(r, timeout=10)
        self.assertEqual(cm.exception.code, 400)

    def test_unexpected_errors_never_leak_internals(self):
        def boom(*a, **k):
            raise RuntimeError("secret C:\\Users\\pc\\.env sk-ant-xyz")
        with mock.patch.object(server, "run_org", boom):
            c = self.make_user()
            j = c.wait(self.create(c))
        self.assertEqual(j["status"], "error")
        self.assertNotIn("secret", j["error"])
        self.assertNotIn("sk-ant", json.dumps(j))

    def test_uploads_are_deleted_after_the_job(self):
        made = []
        real = server.tempfile.mkdtemp
        with mock.patch.object(server.tempfile, "mkdtemp", lambda **k: made.append(real(**k)) or made[-1]):
            c = self.make_user()
            c.wait(self.create(c, files=[{"name": "../../evil.png", "data": PNG}]))
        self.assertEqual(len(made), 1)
        time.sleep(0.2)
        self.assertFalse(Path(made[0]).exists())

    def test_rfq_needs_a_typed_yes(self):
        c = self.make_user()
        job = self.create(c)
        c.wait(job)
        args = {"supplier_name": "S", "supplier_contact": "s@example.com", "message": "m"}
        self.assertEqual(c.req("POST", f"/api/jobs/{job}/rfq", {**args, "confirm": "yes please"})[0], 403)
        self.assertEqual(c.req("POST", f"/api/jobs/{job}/rfq", {**args})[0], 403)

    def test_agent_directory_endpoint(self):
        s, data = Client(self.base).get_json("/api/agents")
        self.assertEqual(s, 200)
        self.assertEqual([a["name"] for a in data][0], "ATLAS")
        self.assertEqual(len(data), 8)

    def test_single_agent_engine_still_available(self):
        from goldenbrick.agent import RunResult
        from goldenbrick.project import Project
        from goldenbrick.tools import ToolContext, run_tool
        p = Project()
        ctx = ToolContext(p)
        run_tool(ctx, "set_project_info", {"project_name": "S", "location": "x", "concrete_supply": "ready_mix",
                                           "gross_floor_area_m2": None, "budget_usd": None, "quality": "standard"})
        run_tool(ctx, "add_concrete_element", {"label": "S", "element_type": "slab", "length_m": 10, "width_m": 10,
                                               "depth_m": 0.2, "count": 1, "grade": "C25", "rebar_kg_per_m3": None})
        fake = lambda brief, paths, on_event=None, **k: RunResult(p, "done", 3, 0, 0, {}, 0.01, "end_turn")
        with mock.patch.object(server, "run_agent", fake):
            c = self.make_user()
            j = c.wait(self.create(c, engine="single"))
        self.assertEqual(j["status"], "done")
        self.assertNotIn("org", j)
        self.assertGreater(j["boq"]["total_usd"], 0)


if __name__ == "__main__":
    unittest.main()
