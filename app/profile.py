"""Profile viewing / limited editing / password change.

There is deliberately NO user id in any URL: every view operates on g.user,
the account bound to the server-validated session. That design removes the
whole class of IDOR bugs (e.g. /profile?id=2 to read someone else's data).
"""
import logging

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from . import db
from .security import audit, breach_checker, end_session, hash_password, login_required, verify_password
from .validators import BRANCHES, SEMESTERS, validate_password, validate_profile_update

bp = Blueprint("profile", __name__, url_prefix="/profile")


@bp.route("/")
@login_required
def view():
    since = db.previous_login_ts(g.user["id"])
    return render_template(
        "profile.html", user=g.user,
        sessions=db.sessions_for_user(g.user["id"]),
        current_sid=session.get("sid"),
        activity=db.user_activity(g.user["id"]),
        failed_since_login=db.failed_logins_since(g.user["id"], since),
    )


@bp.route("/sessions/revoke-others", methods=["POST"])
@login_required
def sign_out_others():
    n = db.delete_other_sessions(g.user["id"], session.get("sid", ""))
    audit("SESSIONS_REVOKED", user_id=g.user["id"], detail=f"{n} other session(s) signed out")
    flash(f"Signed out {n} other device(s).", "success")
    return redirect(url_for("profile.view"))


@bp.route("/edit", methods=["GET", "POST"])
@login_required
def edit():
    errors = {}
    form = dict(g.user)
    if request.method == "POST":
        # Any field not in the whitelist (role, email, roll_number, ...) is ignored.
        unexpected = set(request.form) - {"full_name", "branch", "semester", "phone", "csrf_token"}
        if unexpected:
            audit("TAMPERING_DETECTED", user_id=g.user["id"],
                  detail="unexpected fields: " + ",".join(sorted(unexpected))[:150],
                  level=logging.WARNING)
        data, errors = validate_profile_update(request.form)
        if not errors:
            db.update_profile(g.user["id"], data)
            audit("PROFILE_UPDATED", user_id=g.user["id"],
                  detail="fields: " + ",".join(k for k in data if data[k] != g.user[k]))
            flash("Profile updated.", "success")
            return redirect(url_for("profile.view"))
        form.update({k: request.form.get(k, "") for k in ("full_name", "branch", "semester", "phone")})
    return render_template("edit_profile.html", form=form, errors=errors,
                           branches=BRANCHES, semesters=SEMESTERS), (400 if errors else 200)


@bp.route("/password", methods=["GET", "POST"])
@login_required
def change_password():
    errors = {}
    if request.method == "POST":
        current = request.form.get("current_password", "")
        if not verify_password(g.user["password_hash"], current):
            errors["current_password"] = "Current password is incorrect."
            audit("PASSWORD_CHANGE_FAILED", user_id=g.user["id"], level=logging.WARNING)
        else:
            new = validate_password(request.form.get("new_password"), request.form.get("confirm_password"),
                                    errors, email=g.user["email"], name=g.user["full_name"],
                                    field="new_password", breach_check=breach_checker())
            if new and verify_password(g.user["password_hash"], new):
                errors["new_password"] = "New password must differ from the current one."
            elif new:
                db.update_password(g.user["id"], hash_password(new))
                audit("PASSWORD_CHANGED", user_id=g.user["id"])
                # All sessions (including this one) are invalidated; log in again.
                end_session()
                flash("Password changed. Please log in with your new password.", "success")
                return redirect(url_for("auth.login"))
    return render_template("change_password.html", errors=errors), (400 if errors else 200)
