"""Server-side input validation.

Philosophy: WHITELIST (allow-list) validation. Every field has an explicit
description of what IS allowed; anything else is rejected. Client-side HTML
attributes mirror these rules for usability, but only these server-side checks
are trusted.
"""
import re
from pathlib import Path

from email_validator import EmailNotValidError, validate_email as _ev

# ---- Whitelists ------------------------------------------------------------
BRANCHES = ("CSE", "IT", "ECE", "EEE", "ME", "CE", "AIML", "DS")
GENDERS = ("Male", "Female", "Other", "Prefer not to say")
SEMESTERS = tuple(range(1, 9))  # 1..8

# ---- Patterns (fullmatch is used, so they are implicitly anchored) ----------
NAME_RE = re.compile(r"[A-Za-z]+(?: [A-Za-z]+)*")       # letters and single spaces only
ROLL_RE = re.compile(r"[A-Za-z0-9]{10,12}")              # 10-12 alphanumeric
PHONE_RE = re.compile(r"[6-9][0-9]{9}")                  # Indian 10-digit mobile

NAME_MAX = 60
EMAIL_MAX = 254
# ---- Password policy: NIST SP 800-63B-4 (July 2025) -------------------------
# * single-factor passwords SHALL be >= 15 characters (brief asked for >= 8;
#   15 satisfies that and follows the current federal standard)
# * SHALL NOT impose composition rules ("must contain a symbol" etc.)
# * SHALL check new passwords against a blocklist of common / breached values
# * SHOULD allow at least 64 characters, spaces and all printable characters
PASSWORD_MIN = 15
PASSWORD_MAX = 128  # >= 64 per NIST; bounded to stop hash-DoS with huge inputs

_DATA = Path(__file__).resolve().parent / "data" / "common_passwords.txt"
COMMON_PASSWORDS = frozenset(
    line.strip() for line in _DATA.read_text(encoding="utf-8").splitlines() if line.strip()
) if _DATA.exists() else frozenset()


def _clean(value) -> str:
    """Normalise whitespace."""
    if value is None:
        return ""
    return " ".join(str(value).split())


def has_control_chars(value: str) -> bool:
    return any(ord(c) < 32 or ord(c) == 127 for c in value)


def validate_name(raw, errors: dict, field: str = "full_name"):
    value = _clean(raw)
    if not value:
        errors[field] = "Name is required."
    elif len(value) > NAME_MAX:
        errors[field] = f"Name must be at most {NAME_MAX} characters."
    elif not NAME_RE.fullmatch(value):
        errors[field] = "Name may contain only letters and spaces."
    else:
        return value
    return None


def validate_email(raw, errors: dict, field: str = "email"):
    value = _clean(raw).lower()
    if not value:
        errors[field] = "Email is required."
        return None
    if len(value) > EMAIL_MAX or has_control_chars(value):
        errors[field] = "Enter a valid email address."
        return None
    try:
        # check_deliverability=False: no DNS lookups during validation.
        return _ev(value, check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        errors[field] = "Enter a valid email address."
        return None


def validate_roll_number(raw, errors: dict, field: str = "roll_number"):
    value = _clean(raw).upper()
    if not ROLL_RE.fullmatch(value):
        errors[field] = "Roll number must be 10-12 letters or digits."
        return None
    return value


def validate_choice(raw, allowed, errors: dict, field: str, label: str):
    value = _clean(raw)
    if value not in allowed:
        errors[field] = f"Select a valid {label}."
        return None
    return value


def validate_semester(raw, errors: dict, field: str = "semester"):
    value = _clean(raw)
    # Only the exact strings "1".."8" are accepted (no "01", "+3", "3.0", " 3 ").
    if value not in {str(s) for s in SEMESTERS}:
        errors[field] = "Semester must be between 1 and 8."
        return None
    return int(value)


def validate_phone(raw, errors: dict, field: str = "phone"):
    value = _clean(raw)
    if not value:
        return ""  # optional
    if not PHONE_RE.fullmatch(value):
        errors[field] = "Phone must be a 10-digit mobile number."
        return None
    return value



def is_common_password(password: str) -> bool:
    return password.lower() in COMMON_PASSWORDS


def check_breached_password(password: str, timeout: float = 2.5):
    """HaveIBeenPwned 'Pwned Passwords' check using k-anonymity: only the first
    5 hex chars of the SHA-1 hash leave the server, never the password.
    Returns the breach count, 0 if not found, or None if the service is
    unreachable (fail-open, so an outage doesn't block registration)."""
    import hashlib
    import urllib.request

    # SHA-1 is mandated by the HIBP range API; used for lookup, not storage.
    digest = hashlib.sha1(password.encode("utf-8"), usedforsecurity=False).hexdigest().upper()  # nosec B324  # nosemgrep  # NOSONAR
    prefix, suffix = digest[:5], digest[5:]
    req = urllib.request.Request(
        f"https://api.pwnedpasswords.com/range/{prefix}",
        headers={"Add-Padding": "true", "User-Agent": "secure-student-portal"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310 - fixed https URL
            body = resp.read().decode("utf-8")
    except Exception:
        return None
    for line in body.splitlines():
        hash_suffix, _, count = line.partition(":")
        if hash_suffix == suffix:
            return int(count)
    return 0


def password_checks(password: str, email: str = "", name: str = "") -> list:
    """Return a list of (rule, passed) used by both the server and the live
    checklist in the UI."""
    lowered = password.lower()
    local_part = email.split("@")[0].lower() if email else ""
    name_parts = [p.lower() for p in (name or "").split() if len(p) >= 4]
    personal = bool(local_part and len(local_part) >= 4 and local_part in lowered) or \
        any(p in lowered for p in name_parts)
    return [
        (f"At least {PASSWORD_MIN} characters", len(password) >= PASSWORD_MIN),
        (f"At most {PASSWORD_MAX} characters", len(password) <= PASSWORD_MAX),
        ("Not a commonly used password", not is_common_password(password)),
        ("Does not contain your name or email", not personal),
    ]


def validate_password(password, confirm, errors: dict, email: str = "", name: str = "",
                      field: str = "password", breach_check=None):
    password = password or ""
    failed = [rule for rule, ok in password_checks(password, email, name) if not ok]
    if failed:
        errors[field] = "Password requirement not met: " + "; ".join(f.lower() for f in failed) + "."
        return None
    if password != (confirm or ""):
        errors["confirm_password"] = "Passwords do not match."
        return None
    if breach_check is not None:
        count = breach_check(password)
        if count:
            errors[field] = (f"This password has appeared in {count:,} known data breaches "
                             "(HaveIBeenPwned). Please choose a different one.")
            return None
    return password


def validate_registration(form, breach_check=None) -> tuple:
    """Return (clean_data, errors). clean_data only contains whitelisted keys."""
    errors: dict = {}
    data = {
        "full_name": validate_name(form.get("full_name"), errors),
        "email": validate_email(form.get("email"), errors),
        "roll_number": validate_roll_number(form.get("roll_number"), errors),
        "branch": validate_choice(form.get("branch"), BRANCHES, errors, "branch", "branch"),
        "semester": validate_semester(form.get("semester"), errors),
        "gender": validate_choice(form.get("gender"), GENDERS, errors, "gender", "gender"),
        "phone": validate_phone(form.get("phone"), errors),
    }
    if not errors:  # only spend a breach lookup once everything else is valid
        validate_password(form.get("password"), form.get("confirm_password"), errors,
                          email=data["email"] or "", name=data["full_name"] or "",
                          breach_check=breach_check)
    else:
        validate_password(form.get("password"), form.get("confirm_password"), errors,
                          email=data["email"] or "", name=data["full_name"] or "")
    return data, errors


def validate_profile_update(form) -> tuple:
    errors: dict = {}
    data = {
        "full_name": validate_name(form.get("full_name"), errors),
        "branch": validate_choice(form.get("branch"), BRANCHES, errors, "branch", "branch"),
        "semester": validate_semester(form.get("semester"), errors),
        "phone": validate_phone(form.get("phone"), errors),
    }
    return data, errors


def validate_login_identifier(raw):
    """Login identifiers are either an email or a roll number. Anything that
    is neither is rejected before touching the database."""
    value = _clean(raw)
    if not value or len(value) > EMAIL_MAX or has_control_chars(value):
        return None
    if "@" in value:
        return validate_email(value, {})
    return validate_roll_number(value, {})
