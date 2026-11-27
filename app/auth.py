"""Registration, login and logout."""
import logging
from datetime import datetime, timezone

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from . import db, limiter
from .security import (audit, breach_checker, burn_dummy_verify, end_session, hash_password, is_safe_redirect,
                       needs_rehash, start_session, verify_password)
from .validators import BRANCHES, GENDERS, SEMESTERS, validate_login_identifier, validate_registration

bp = Blueprint("auth", __name__)

# One message for every login failure: wrong password, unknown user, malformed
# input or locked account. Attackers learn nothing about which accounts exist.
GENERIC_LOGIN_ERROR = ("Invalid login details. Note: accounts are temporarily locked "
                       "after repeated failed attempts.")


def _choices():
    return {"branches": BRANCHES, "genders": GENDERS, "semesters": SEMESTERS}


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit(lambda: current_app.config["REGISTER_RATE_LIMIT"], methods=["POST"])
def register():
    if g.user:
        return redirect(url_for("profile.view"))
    form = {}
    errors = {}
    if request.method == "POST":
        form = request.form
        data, errors = validate_registration(form, breach_check=breach_checker())
        if not errors and db.email_or_roll_exists(data["email"], data["roll_number"]):
            errors["form"] = "An account with this email or roll number already exists."
            audit("REGISTER_DUPLICATE", identifier=data["email"])
        if not errors:
            user_id = db.create_user(data, hash_password(form.get("password")))
            audit("REGISTER_SUCCESS", user_id=user_id, identifier=data["email"])
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("auth.login"))
        audit("REGISTER_REJECTED", identifier=(form.get("email") or "")[:80],
              detail="invalid fields: " + ",".join(sorted(errors)))
    # Password fields are never echoed back into the form.
    safe_form = {k: v for k, v in form.items() if "password" not in k and k != "csrf_token"}
    return render_template("register.html", form=safe_form, errors=errors, **_choices()), (400 if errors else 200)


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit(lambda: current_app.config["LOGIN_RATE_LIMIT"], methods=["POST"])
def login():
    if g.user:
        return redirect(url_for("profile.view"))
    next_url = request.values.get("next", "")
    if not is_safe_redirect(next_url):  # never reflect an unsafe value back into the page
        next_url = ""
    if request.method == "GET":
        return render_template("login.html", identifier="", next_url=next_url)

    raw_identifier = request.form.get("identifier", "")
    password = request.form.get("password", "")
    identifier = validate_login_identifier(raw_identifier)

    def fail(event, user_id=None, detail=None):
        audit(event, user_id=user_id, identifier=raw_identifier, detail=detail, level=logging.WARNING)
        flash(GENERIC_LOGIN_ERROR, "danger")
        return render_template("login.html", identifier=identifier or "", next_url=next_url), 401

    if identifier is None or not password or len(password) > 128:
        burn_dummy_verify(password[:128])
        return fail("LOGIN_FAILED", detail="malformed input")

    user = db.find_user_by_identifier(identifier)
    if user is None:
        burn_dummy_verify(password)  # equalise timing with the real path
        return fail("LOGIN_FAILED", detail="unknown account")

    now = datetime.now(timezone.utc)
    if user["locked_until"] and datetime.fromisoformat(user["locked_until"]) > now:
        burn_dummy_verify(password)
        return fail("LOGIN_BLOCKED_LOCKED", user_id=user["id"], detail="account locked")

    if not verify_password(user["password_hash"], password):
        attempts = user["failed_attempts"] + 1
        locked_until = None
        if attempts >= current_app.config["MAX_FAILED_LOGINS"]:
            locked_until = (now + current_app.config["LOCKOUT_DURATION"]).isoformat(timespec="seconds")
            attempts = 0
            audit("ACCOUNT_LOCKED", user_id=user["id"], identifier=identifier,
                  detail=f"locked until {locked_until}", level=logging.WARNING)
        db.record_failed_login(user["id"], attempts, locked_until)
        return fail("LOGIN_FAILED", user_id=user["id"], detail="wrong password")

    # Success
    if needs_rehash(user["password_hash"]):
        db.rehash_password(user["id"], hash_password(password))
    db.record_successful_login(user["id"])
    start_session(user)
    audit("LOGIN_SUCCESS", user_id=user["id"], identifier=identifier)
    flash(f"Welcome back, {user['full_name']}.", "success")
    if is_safe_redirect(next_url):
        return redirect(next_url)
    return redirect(url_for("profile.view"))


@bp.route("/logout", methods=["POST"])  # POST + CSRF token: cannot be triggered by <img src=...>
def logout():
    if g.user:
        audit("LOGOUT", user_id=g.user["id"])
    end_session()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
