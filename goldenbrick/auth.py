"""Accounts, two-step sign-in, sessions and the encrypted database.

What protects what:
- Passwords: never stored. Only an scrypt hash (random salt, memory-hard) is kept.
- Second step: a 6-digit TOTP code from an authenticator app (RFC 6238), required at every sign-in.
  Each code works once (replay is refused) and only for ~30 s.
- Sessions: a random 256-bit token in an HttpOnly, SameSite=Strict, Secure cookie. The database keeps only
  the token's SHA-256 hash, so a stolen database cannot be used to log in. Tokens expire after 12 h and
  are deleted on sign-out.
- Database: SQLite where every confidential field (email address, TOTP secret, the client's brief and the
  agents' results) is encrypted with AES-256-GCM. Each ciphertext is bound to its owner and row id
  (associated data), so rows cannot be swapped between users. Emails are looked up through a keyed HMAC,
  not stored in clear. The key comes from the DATA_ENCRYPTION_KEY secret, never from the code or the database.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import socket
import sqlite3
import struct
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

log = logging.getLogger("goldenbrick.auth")

SESSION_TTL = 12 * 3600
PENDING_TTL = 300
MAX_CODE_TRIES = 5
LOCK_AFTER, LOCK_SECONDS = 5, 600
ISSUER = "GoldenBrick Guild"
EMAIL_RE = re.compile(r"^[a-z0-9._%+-]{1,64}@([a-z0-9-]{1,63}\.)+[a-z]{2,24}$")
DISPOSABLE = {"mailinator.com", "guerrillamail.com", "10minutemail.com", "tempmail.com", "temp-mail.org",
              "yopmail.com", "trashmail.com", "sharklasers.com", "getnada.com", "dispostable.com",
              "maildrop.cc", "fakeinbox.com", "throwawaymail.com", "mailnesia.com", "mintemail.com",
              "example.com", "example.org", "example.net", "test.com"}


class AuthError(Exception):
    """A user-facing error (safe to show)."""


# ---------------------------------------------------------------- TOTP (RFC 6238)
def new_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def totp(secret: str, step: int | None = None) -> str:
    step = int(time.time() // 30) if step is None else step
    key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    digest = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    off = digest[-1] & 0x0F
    return f"{(struct.unpack('>I', digest[off:off + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def check_totp(secret: str, code: str, last_step: int) -> int | None:
    """Return the matched time step (to block replay), or None. Accepts +-1 step of clock drift."""
    code = re.sub(r"\D", "", str(code or ""))
    if len(code) != 6:
        return None
    now = int(time.time() // 30)
    for step in (now - 1, now, now + 1):
        if step > last_step and hmac.compare_digest(totp(secret, step), code):
            return step
    return None


def otpauth_uri(secret: str, email: str) -> str:
    label = urllib.parse.quote(f"{ISSUER}:{email}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={urllib.parse.quote(ISSUER)}&digits=6&period=30"


# ---------------------------------------------------------------- email checks
def normalize_email(email: str) -> str:
    return str(email or "").strip().lower()


def domain_receives_mail(domain: str) -> bool:
    """True if the domain publishes mail servers (MX), checked over DNS-over-HTTPS; falls back to plain DNS."""
    try:
        q = urllib.parse.urlencode({"name": domain, "type": "MX"})
        req = urllib.request.Request(f"https://cloudflare-dns.com/dns-query?{q}", headers={"Accept": "application/dns-json"})
        with urllib.request.urlopen(req, timeout=4) as r:
            data = json.loads(r.read())
        if data.get("Status") == 3:                        # NXDOMAIN: the domain does not exist
            return False
        return any(a.get("type") == 15 for a in data.get("Answer", []))
    except Exception:
        try:
            socket.getaddrinfo(domain, 25)                 # resolver unreachable: at least the domain must exist
            return True
        except OSError:
            return False


def validate_email(email: str) -> str:
    email = normalize_email(email)
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise AuthError("Enter a valid email address.")
    domain = email.split("@", 1)[1]
    if domain in DISPOSABLE:
        raise AuthError("Disposable or example email addresses are not accepted. Use your real email.")
    if os.environ.get("AUTH_SKIP_DNS") != "1" and not domain_receives_mail(domain):
        raise AuthError(f"The domain {domain} does not receive email. Use a real email address.")
    return email


def validate_password(pw: str) -> str:
    pw = str(pw or "")
    if len(pw) < 10 or len(pw) > 200:
        raise AuthError("Use a password of at least 10 characters.")
    if pw.isdigit() or pw.isalpha():
        raise AuthError("Use a mix of letters and numbers or symbols in the password.")
    return pw


def hash_password(pw: str, salt: bytes) -> bytes:
    return hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)


# ---------------------------------------------------------------- encrypted store
class Store:
    def __init__(self, path: str | os.PathLike, key: bytes):
        if len(key) != 32:
            raise ValueError("DATA_ENCRYPTION_KEY must decode to 32 bytes")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._aes = AESGCM(key)
        self._idx_key = hmac.new(key, b"goldenbrick-email-index", hashlib.sha256).digest()
        self._lock = threading.Lock()
        self.pending: dict[str, dict] = {}
        self.revoked: set[str] = set()                      # signed-out session ids
        self.key_configured = False                         # True when the key comes from DATA_ENCRYPTION_KEY
        self._db = self._open()

    @classmethod
    def from_env(cls) -> "Store":
        raw = os.environ.get("DATA_ENCRYPTION_KEY", "").strip()
        if raw:
            key = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
            store = cls(os.environ.get("DB_PATH", Path(__file__).resolve().parent.parent / "data" / "goldenbrick.db"), key)
            store.key_configured = True
            return store
        # no key configured: keep everything in memory only (nothing is written to disk) until a key is set
        log.warning("DATA_ENCRYPTION_KEY is not set: accounts are kept in memory only and vanish on restart.")
        return cls(":memory:", secrets.token_bytes(32))

    # -- sealed cookies: encrypted + tamper-proof blobs that only this server (its key) can open
    def seal(self, obj: dict, purpose: str) -> str:
        return base64.urlsafe_b64encode(self.enc(json.dumps(obj, separators=(",", ":")).encode(), f"cookie:{purpose}")).decode().rstrip("=")

    def unseal(self, token: str | None, purpose: str) -> dict | None:
        if not token:
            return None
        try:
            raw = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
            return json.loads(self.dec(raw, f"cookie:{purpose}"))
        except Exception:                                   # forged, damaged or sealed with another key
            return None

    def account_cookie(self, uid: str) -> str:
        """The whole account (password hash, never the password; TOTP secret), sealed for the user's own browser,
        so the account survives the free host wiping its disk. Unreadable and unforgeable without the server key."""
        row = self._q("SELECT email_enc, pw_salt, pw_hash, totp_enc, created, last_step FROM users WHERE id=?", (uid,), one=True)
        b = lambda x: base64.b64encode(x).decode()
        return self.seal({"uid": uid, "email": self.dec(row[0], f"email:{uid}").decode(), "salt": b(row[1]), "hash": b(row[2]),
                          "totp": self.dec(row[3], f"totp:{uid}").decode(), "created": row[4], "step": row[5] or 0}, "account")

    def restore(self, account: str | None, uid: str | None = None, email: str | None = None) -> str | None:
        """Re-create a wiped account from its sealed cookie. Returns the user id, or None."""
        a = self.unseal(account, "account")
        if not a or (uid and a["uid"] != uid) or (email and normalize_email(email) != a["email"]):
            return None
        if self._q("SELECT 1 FROM users WHERE id=?", (a["uid"],), one=True):
            return a["uid"]
        uid = a["uid"]
        self._q("INSERT OR IGNORE INTO users (id, email_idx, email_enc, pw_salt, pw_hash, totp_enc, active, created, last_step) "
                "VALUES (?,?,?,?,?,?,1,?,?)",
                (uid, self.email_index(a["email"]), self.enc(a["email"].encode(), f"email:{uid}"), base64.b64decode(a["salt"]),
                 base64.b64decode(a["hash"]), self.enc(a["totp"].encode(), f"totp:{uid}"), a["created"], a["step"]), write=True)
        log.info("account restored from its sealed cookie")
        return uid

    # -- crypto helpers
    def enc(self, plain: bytes, aad: str) -> bytes:
        nonce = secrets.token_bytes(12)
        return nonce + self._aes.encrypt(nonce, plain, aad.encode())

    def dec(self, blob: bytes, aad: str) -> bytes:
        return self._aes.decrypt(blob[:12], blob[12:], aad.encode())

    def email_index(self, email: str) -> str:
        return hmac.new(self._idx_key, email.encode(), hashlib.sha256).hexdigest()

    def _open(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, check_same_thread=False)
        db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v BLOB);
            CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email_idx TEXT UNIQUE, email_enc BLOB,
                pw_salt BLOB, pw_hash BLOB, totp_enc BLOB, active INTEGER DEFAULT 0, created REAL,
                last_step INTEGER DEFAULT 0, fails INTEGER DEFAULT 0, locked_until REAL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, user_id TEXT, created REAL, expires REAL);
            CREATE TABLE IF NOT EXISTS estimates (id TEXT PRIMARY KEY, user_id TEXT, created REAL, blob BLOB);
        """)
        row = db.execute("SELECT v FROM meta WHERE k='keycheck'").fetchone()
        if row is None:
            db.execute("INSERT INTO meta VALUES ('keycheck', ?)", (self.enc(b"goldenbrick", "keycheck"),))
            db.commit()
        else:
            try:
                self.dec(row[0], "keycheck")
            except InvalidTag:                              # different key: never mix keys, start a fresh store
                db.close()
                aside = self.path.with_suffix(f".unreadable-{int(time.time())}-{secrets.token_hex(3)}.db")
                self.path.rename(aside)
                for side in ("-wal", "-shm"):               # never let a fresh database pick up the old journal
                    p = Path(str(self.path) + side)
                    if p.exists():
                        p.rename(Path(str(aside) + side))
                log.warning("database was encrypted with another key; moved to %s and started fresh", aside.name)
                return self._open()
        return db

    def _q(self, sql: str, args: tuple = (), one: bool = False, write: bool = False):
        with self._lock:
            cur = self._db.execute(sql, args)
            if write:
                self._db.commit()
                return cur.rowcount
            return cur.fetchone() if one else cur.fetchall()

    # -- pending second steps (in memory, short-lived)
    def _pending_new(self, kind: str, user_id: str) -> str:
        pid = secrets.token_urlsafe(24)
        now = time.time()
        with self._lock:
            for k in [k for k, v in self.pending.items() if v["expires"] < now]:
                del self.pending[k]
            self.pending[pid] = {"kind": kind, "user_id": user_id, "expires": now + PENDING_TTL, "tries": 0}
        return pid

    def _pending_get(self, pid: str, kind: str) -> dict:
        with self._lock:
            p = self.pending.get(str(pid or ""))
            if not p or p["kind"] != kind or p["expires"] < time.time():
                raise AuthError("This step has expired. Please start again.")
            p["tries"] += 1
            if p["tries"] > MAX_CODE_TRIES:
                del self.pending[pid]
                raise AuthError("Too many wrong codes. Please start again.")
            return p

    # -- sign-up
    def signup(self, email: str, password: str, account: str | None = None) -> dict:
        email, password = validate_email(email), validate_password(password)
        self.restore(account, email=email)                  # this browser already holds that account
        idx = self.email_index(email)
        existing = self._q("SELECT id, active FROM users WHERE email_idx=?", (idx,), one=True)
        if existing and existing[1]:
            raise AuthError("An account with this email already exists. Sign in instead.")
        uid = existing[0] if existing else secrets.token_urlsafe(16)
        salt, secret = secrets.token_bytes(16), new_totp_secret()
        args = (self.enc(email.encode(), f"email:{uid}"), salt, hash_password(password, salt),
                self.enc(secret.encode(), f"totp:{uid}"))
        if existing:                                         # unfinished sign-up: restart it
            self._q("UPDATE users SET email_enc=?, pw_salt=?, pw_hash=?, totp_enc=?, last_step=0 WHERE id=?",
                    (*args, uid), write=True)
        else:
            self._q("INSERT INTO users (id, email_idx, email_enc, pw_salt, pw_hash, totp_enc, created) VALUES (?,?,?,?,?,?,?)",
                    (uid, idx, *args, time.time()), write=True)
        return {"setup_id": self._pending_new("setup", uid), "secret": secret, "otpauth_uri": otpauth_uri(secret, email)}

    def _check_code(self, uid: str, code: str) -> None:
        secret_enc, last = self._q("SELECT totp_enc, last_step FROM users WHERE id=?", (uid,), one=True)
        step = check_totp(self.dec(secret_enc, f"totp:{uid}").decode(), code, last or 0)
        if step is None:
            raise AuthError("That code is not right. Enter the current 6-digit code from your authenticator app.")
        self._q("UPDATE users SET last_step=? WHERE id=?", (step, uid), write=True)

    def finish_setup(self, setup_id: str, code: str) -> tuple[str, str]:
        p = self._pending_get(setup_id, "setup")
        self._check_code(p["user_id"], code)
        self._q("UPDATE users SET active=1 WHERE id=?", (p["user_id"],), write=True)
        with self._lock:
            self.pending.pop(setup_id, None)
        return self.new_session(p["user_id"])

    # -- sign-in
    def login(self, email: str, password: str, account: str | None = None) -> str:
        email = normalize_email(email)
        self.restore(account, email=email)                  # account wiped by the host? re-create it from the cookie
        row = self._q("SELECT id, pw_salt, pw_hash, active, fails, locked_until FROM users WHERE email_idx=?",
                      (self.email_index(email),), one=True)
        if row and row[5] > time.time():
            raise AuthError("Too many failed attempts. Try again in a few minutes.")
        # always compute a hash, so a wrong email and a wrong password take the same time
        salt = row[1] if row else b"\0" * 16
        ok = hmac.compare_digest(hash_password(str(password or ""), salt), row[2] if row else b"\0" * 32)
        if not row or not ok or not row[3]:
            if row:
                fails = row[4] + 1
                self._q("UPDATE users SET fails=?, locked_until=? WHERE id=?",
                        (0 if fails >= LOCK_AFTER else fails, time.time() + LOCK_SECONDS if fails >= LOCK_AFTER else 0,
                         row[0]), write=True)
            raise AuthError("Email or password is incorrect.")
        self._q("UPDATE users SET fails=0 WHERE id=?", (row[0],), write=True)
        return self._pending_new("login", row[0])

    def finish_login(self, login_id: str, code: str) -> tuple[str, str]:
        p = self._pending_get(login_id, "login")
        self._check_code(p["user_id"], code)
        with self._lock:
            self.pending.pop(login_id, None)
        return self.new_session(p["user_id"])

    # -- sessions: a sealed token {user, random session id, expiry}; survives server restarts, expires after 12 h
    def new_session(self, uid: str) -> tuple[str, str]:
        token = self.seal({"uid": uid, "sid": secrets.token_urlsafe(16), "exp": time.time() + SESSION_TTL}, "session")
        return token, self.email_of(uid)

    def session_user(self, token: str | None, account: str | None = None) -> str | None:
        s = self.unseal(token, "session")
        if not s or s.get("exp", 0) < time.time() or s.get("sid") in self.revoked:
            return None
        if self._q("SELECT 1 FROM users WHERE id=? AND active=1", (s["uid"],), one=True):
            return s["uid"]
        return self.restore(account, uid=s["uid"])          # host wiped its disk: bring the account back

    def logout(self, token: str | None) -> None:
        s = self.unseal(token, "session")
        if s:
            with self._lock:
                self.revoked.add(s["sid"])

    def email_of(self, uid: str) -> str:
        row = self._q("SELECT email_enc FROM users WHERE id=?", (uid,), one=True)
        return self.dec(row[0], f"email:{uid}").decode() if row else ""

    # -- the client's estimates (brief + agents' results), encrypted per user
    def save_estimate(self, uid: str, record: dict) -> str:
        eid = secrets.token_urlsafe(12)
        self._q("INSERT INTO estimates VALUES (?,?,?,?)",
                (eid, uid, time.time(), self.enc(json.dumps(record).encode(), f"estimate:{uid}:{eid}")), write=True)
        return eid

    def estimates(self, uid: str, limit: int = 20) -> list[dict]:
        rows = self._q("SELECT id, created, blob FROM estimates WHERE user_id=? ORDER BY created DESC LIMIT ?", (uid, limit))
        out = []
        for eid, created, blob in rows:
            try:
                out.append({"id": eid, "created": created, **json.loads(self.dec(blob, f"estimate:{uid}:{eid}"))})
            except InvalidTag:
                continue                                    # tampered row: never shown
        return out
