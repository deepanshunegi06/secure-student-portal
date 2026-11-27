"""Admin-only security monitoring dashboard (role-based access control).

OWASP A09:2025 Security Logging & Alerting: events are not only logged but
surfaced to a human, who can respond (revoke sessions, unlock accounts).
"""
import csv
import io
import logging
from datetime import datetime, timedelta, timezone

from flask import Blueprint, Response, flash, g, redirect, render_template, request, url_for

from . import db
from .charts import BLOCKED_TYPES, event_type_bars, hourly_activity_chart
from .security import admin_required, audit

bp = Blueprint("admin", __name__, url_prefix="/admin")

EVENT_FILTERS = ("LOGIN_FAILED", "ACCOUNT_LOCKED", "LOGIN_BLOCKED_LOCKED", "LOGIN_SUCCESS",
                 "REGISTER_SUCCESS", "REGISTER_REJECTED", "TAMPERING_DETECTED", "ACCESS_DENIED",
                 "SESSION_TIMEOUT", "PASSWORD_CHANGED", "PASSWORD_CHANGE_FAILED", "RATE_LIMITED",
                 "CSRF_REJECTED", "LOGOUT", "PROFILE_UPDATED", "SESSIONS_REVOKED",
                 "ADMIN_SESSION_REVOKED", "ADMIN_ACCOUNT_UNLOCKED")


@bp.route("/security")
@admin_required
def security_dashboard():
    selected = request.args.get("type", "")
    if selected not in EVENT_FILTERS:   # whitelist the filter value
        selected = ""
    since = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat(timespec="seconds")
    c24 = db.event_counts_since(since)
    kpis = {
        "users": db.user_count(),
        "logins_ok": c24.get("LOGIN_SUCCESS", 0),
        "logins_failed": c24.get("LOGIN_FAILED", 0) + c24.get("LOGIN_BLOCKED_LOCKED", 0),
        "blocked": sum(n for t, n in c24.items() if t in BLOCKED_TYPES),
        "locked": len(db.locked_accounts()),
        "sessions": len(db.all_active_sessions(500)),
    }
    return render_template(
        "admin_security.html",
        kpis=kpis,
        hourly_chart=hourly_activity_chart(db.hourly_event_counts(since)),
        type_chart=event_type_bars(db.event_counts()),
        top_ips=db.top_attacking_ips(),
        locked=db.locked_accounts(),
        sessions=db.all_active_sessions(),
        events=db.recent_events(150, selected or None),
        filters=EVENT_FILTERS,
        selected=selected,
    )


@bp.route("/sessions/<sid>/revoke", methods=["POST"])
@admin_required
def revoke_session(sid):
    row = db.session_by_sid(sid)
    if row is None:
        flash("Session not found or already ended.", "warning")
    else:
        db.delete_session_record(sid)
        audit("ADMIN_SESSION_REVOKED", user_id=g.user["id"],
              detail=f"revoked a session of user #{row['user_id']}", level=logging.WARNING)
        flash("Session revoked. That device is signed out on its next request.", "success")
    return redirect(url_for("admin.security_dashboard"))


@bp.route("/users/<int:user_id>/unlock", methods=["POST"])
@admin_required
def unlock(user_id):
    db.unlock_account(user_id)
    audit("ADMIN_ACCOUNT_UNLOCKED", user_id=g.user["id"], detail=f"unlocked user #{user_id}")
    flash("Account unlocked.", "success")
    return redirect(url_for("admin.security_dashboard"))


def _csv_safe(value) -> str:
    """Neutralise CSV/formula injection (OWASP): a cell starting with = + - @
    (or tab/CR) would be executed as a formula when opened in Excel."""
    s = "" if value is None else str(value)
    if s[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


@bp.route("/security/export.csv")
@admin_required
def export_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["timestamp_utc", "event_type", "user_id", "identifier", "ip", "user_agent", "detail"])
    for r in db.all_events_for_export():
        w.writerow([_csv_safe(r[k]) for k in ("ts", "event_type", "user_id", "identifier", "ip",
                                               "user_agent", "detail")])
    audit("ADMIN_EXPORT", user_id=g.user["id"], detail="security events CSV export")
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=security-events.csv"})
