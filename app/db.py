"""SQLite access layer.

Every query in this project goes through this module and uses `?` placeholders
(parameterised queries). User input is NEVER concatenated or f-string-formatted
into SQL, so input such as  ' OR '1'='1  is treated purely as data.
"""
import sqlite3
from datetime import datetime, timezone

import click
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name        TEXT    NOT NULL,
    email            TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    roll_number      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    branch           TEXT    NOT NULL,
    semester         INTEGER NOT NULL CHECK (semester BETWEEN 1 AND 8),
    gender           TEXT    NOT NULL,
    phone            TEXT,
    password_hash    TEXT    NOT NULL,
    role             TEXT    NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'admin')),
    failed_attempts  INTEGER NOT NULL DEFAULT 0,
    locked_until     TEXT,
    session_version  INTEGER NOT NULL DEFAULT 1,
    created_at       TEXT    NOT NULL,
    updated_at       TEXT    NOT NULL,
    last_login_at    TEXT
);

CREATE TABLE IF NOT EXISTS security_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT    NOT NULL,
    event_type  TEXT    NOT NULL,
    user_id     INTEGER REFERENCES users(id) ON DELETE SET NULL,
    identifier  TEXT,
    ip          TEXT,
    user_agent  TEXT,
    detail      TEXT
);

CREATE INDEX IF NOT EXISTS idx_events_type_ts ON security_events(event_type, ts);

-- Server-side session registry. The signed cookie only carries a random
-- session id; logging out deletes the row, so a copied/stolen cookie cannot
-- be replayed after logout, timeout or password change.
CREATE TABLE IF NOT EXISTS user_sessions (
    sid         TEXT    PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TEXT    NOT NULL,
    ip          TEXT,
    user_agent  TEXT
);
"""


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE"], detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_exc=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db() -> None:
    db = get_db()
    db.executescript(SCHEMA)
    db.commit()


# ---------------------------------------------------------------------------
# User queries (all parameterised)
# ---------------------------------------------------------------------------

def find_user_by_identifier(identifier: str):
    """Look up a user by email OR roll number."""
    return get_db().execute(
        "SELECT * FROM users WHERE email = ? OR roll_number = ?",
        (identifier, identifier),
    ).fetchone()


def find_user_by_id(user_id: int):
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def email_or_roll_exists(email: str, roll_number: str) -> bool:
    row = get_db().execute(
        "SELECT 1 FROM users WHERE email = ? OR roll_number = ?",
        (email, roll_number),
    ).fetchone()
    return row is not None


def create_user(data: dict, password_hash: str, role: str = "student") -> int:
    now = utcnow()
    cur = get_db().execute(
        """INSERT INTO users (full_name, email, roll_number, branch, semester, gender,
                              phone, password_hash, role, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (data["full_name"], data["email"], data["roll_number"], data["branch"],
         data["semester"], data["gender"], data.get("phone") or None,
         password_hash, role, now, now),
    )
    get_db().commit()
    return cur.lastrowid


# Only these columns may ever be changed from the profile-edit form.
# This blocks mass-assignment (e.g. a tampered request adding role=admin).
EDITABLE_PROFILE_FIELDS = ("full_name", "phone", "semester", "branch")


def update_profile(user_id: int, changes: dict) -> None:
    # A fully static statement: the editable columns are fixed in the SQL text
    # itself, so no request data can ever influence which columns are written.
    get_db().execute(
        "UPDATE users SET full_name = ?, phone = ?, semester = ?, branch = ?, updated_at = ? WHERE id = ?",
        (changes["full_name"], changes.get("phone") or None, changes["semester"], changes["branch"],
         utcnow(), user_id),
    )
    get_db().commit()


def update_password(user_id: int, password_hash: str) -> None:
    # Bumping session_version AND deleting session records invalidates every
    # logged-in session for this account.
    get_db().execute(
        "UPDATE users SET password_hash = ?, session_version = session_version + 1, updated_at = ? WHERE id = ?",
        (password_hash, utcnow(), user_id),
    )
    get_db().commit()
    delete_all_sessions_for_user(user_id)


def rehash_password(user_id: int, password_hash: str) -> None:
    get_db().execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))
    get_db().commit()


def record_failed_login(user_id: int, failed_attempts: int, locked_until) -> None:
    get_db().execute(
        "UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?",
        (failed_attempts, locked_until, user_id),
    )
    get_db().commit()


def record_successful_login(user_id: int) -> None:
    get_db().execute(
        "UPDATE users SET failed_attempts = 0, locked_until = NULL, last_login_at = ? WHERE id = ?",
        (utcnow(), user_id),
    )
    get_db().commit()


def create_session_record(sid: str, user_id: int, ip: str, user_agent: str) -> None:
    get_db().execute(
        "INSERT INTO user_sessions (sid, user_id, created_at, ip, user_agent) VALUES (?, ?, ?, ?, ?)",
        (sid, user_id, utcnow(), ip, (user_agent or "")[:200]),
    )
    get_db().commit()


def session_record_valid(sid: str, user_id: int) -> bool:
    return get_db().execute(
        "SELECT 1 FROM user_sessions WHERE sid = ? AND user_id = ?", (sid, user_id)
    ).fetchone() is not None


def delete_session_record(sid: str) -> None:
    get_db().execute("DELETE FROM user_sessions WHERE sid = ?", (sid,))
    get_db().commit()


def delete_all_sessions_for_user(user_id: int) -> None:
    get_db().execute("DELETE FROM user_sessions WHERE user_id = ?", (user_id,))
    get_db().commit()


def log_event(event_type, user_id=None, identifier=None, ip=None, user_agent=None, detail=None) -> None:
    get_db().execute(
        """INSERT INTO security_events (ts, event_type, user_id, identifier, ip, user_agent, detail)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (utcnow(), event_type, user_id, identifier, ip, (user_agent or "")[:200], detail),
    )
    get_db().commit()


def recent_events(limit: int = 100, event_type=None):
    if event_type:
        return get_db().execute(
            "SELECT * FROM security_events WHERE event_type = ? ORDER BY id DESC LIMIT ?",
            (event_type, limit),
        ).fetchall()
    return get_db().execute(
        "SELECT * FROM security_events ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()


def event_counts():
    return get_db().execute(
        "SELECT event_type, COUNT(*) AS n FROM security_events GROUP BY event_type ORDER BY n DESC"
    ).fetchall()


def user_count() -> int:
    return get_db().execute("SELECT COUNT(*) FROM users").fetchone()[0]


def register_cli(app) -> None:
    @app.cli.command("init-db")
    def init_db_command():
        """Create the database tables."""
        init_db()
        click.echo("Database initialised.")

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--name", prompt="Full name")
    @click.password_option()
    def create_admin_command(email, name, password):
        """Create an administrator account (CLI only - never via the web)."""
        from .security import hash_password
        from .validators import validate_password, validate_email, validate_name

        errors = {}
        email = validate_email(email, errors)
        name = validate_name(name, errors)
        validate_password(password, password, errors, email=email or "")
        if errors:
            for msg in errors.values():
                click.echo(f"Error: {msg}")
            raise SystemExit(1)
        init_db()
        import secrets
        roll = "ADMIN" + secrets.token_hex(3).upper()  # 11 chars, satisfies roll rule
        create_user(
            {"full_name": name, "email": email, "roll_number": roll, "branch": "CSE",
             "semester": 1, "gender": "Prefer not to say"},
            hash_password(password), role="admin",
        )
        click.echo(f"Admin {email} created.")


# ---------------------------------------------------------------------------
# Profile & monitoring queries (all parameterised)
# ---------------------------------------------------------------------------

def sessions_for_user(user_id: int):
    return get_db().execute(
        "SELECT sid, ip, user_agent, created_at FROM user_sessions WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    ).fetchall()


def delete_other_sessions(user_id: int, keep_sid: str) -> int:
    cur = get_db().execute("DELETE FROM user_sessions WHERE user_id = ? AND sid != ?", (user_id, keep_sid))
    get_db().commit()
    return cur.rowcount


def user_activity(user_id: int, limit: int = 8):
    return get_db().execute(
        "SELECT ts, event_type, ip FROM security_events WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()


def failed_logins_since(user_id: int, since_ts) -> int:
    if not since_ts:
        return 0
    return get_db().execute(
        "SELECT COUNT(*) FROM security_events WHERE user_id = ? AND event_type IN "
        "('LOGIN_FAILED','LOGIN_BLOCKED_LOCKED') AND ts > ?",
        (user_id, since_ts),
    ).fetchone()[0]


def previous_login_ts(user_id: int):
    """Timestamp of the login before the current one (for 'failed since last login')."""
    rows = get_db().execute(
        "SELECT ts FROM security_events WHERE user_id = ? AND event_type = 'LOGIN_SUCCESS' ORDER BY id DESC LIMIT 2",
        (user_id,),
    ).fetchall()
    return rows[1]["ts"] if len(rows) > 1 else None


def event_counts_since(since_ts) -> dict:
    rows = get_db().execute(
        "SELECT event_type, COUNT(*) AS n FROM security_events WHERE ts >= ? GROUP BY event_type",
        (since_ts,),
    ).fetchall()
    return {r["event_type"]: r["n"] for r in rows}


def hourly_event_counts(since_ts):
    """Rows of (hour 'YYYY-MM-DDTHH', event_type, n) since a timestamp."""
    return get_db().execute(
        "SELECT substr(ts, 1, 13) AS hour, event_type, COUNT(*) AS n FROM security_events "
        "WHERE ts >= ? GROUP BY hour, event_type",
        (since_ts,),
    ).fetchall()


def top_attacking_ips(limit: int = 6):
    return get_db().execute(
        "SELECT ip, COUNT(*) AS n, MAX(ts) AS last_seen FROM security_events "
        "WHERE event_type IN ('LOGIN_FAILED','LOGIN_BLOCKED_LOCKED','CSRF_REJECTED','RATE_LIMITED',"
        "'TAMPERING_DETECTED','ACCESS_DENIED') GROUP BY ip ORDER BY n DESC LIMIT ?",
        (limit,),
    ).fetchall()


def locked_accounts():
    return get_db().execute(
        "SELECT id, full_name, email, locked_until FROM users WHERE locked_until IS NOT NULL AND locked_until > ? "
        "ORDER BY locked_until DESC",
        (utcnow(),),
    ).fetchall()


def unlock_account(user_id: int) -> None:
    get_db().execute("UPDATE users SET locked_until = NULL, failed_attempts = 0 WHERE id = ?", (user_id,))
    get_db().commit()


def all_active_sessions(limit: int = 50):
    return get_db().execute(
        "SELECT s.sid, s.ip, s.user_agent, s.created_at, u.id AS user_id, u.full_name, u.email, u.role "
        "FROM user_sessions s JOIN users u ON u.id = s.user_id ORDER BY s.created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()


def session_by_sid(sid: str):
    return get_db().execute("SELECT * FROM user_sessions WHERE sid = ?", (sid,)).fetchone()


def all_events_for_export(limit: int = 5000):
    return get_db().execute(
        "SELECT ts, event_type, user_id, identifier, ip, user_agent, detail FROM security_events "
        "ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
