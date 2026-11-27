"""Unit tests for whitelist validation rules (spec: name, email, roll, semester, password)."""
import pytest

from app import validators as v


@pytest.mark.parametrize("name", ["Asha", "Asha Verma", "Mary Jane Watson", "  Ravi   Kumar  "])
def test_valid_names(name):
    assert v.validate_name(name, {}) is not None


@pytest.mark.parametrize("name", ["", "Asha1", "O'Brien", "<script>", "Robert'); DROP TABLE users;--",
                                  "Asha_Verma", "A" * 61, "Élodie", "Ravi\tKumar\x00"])
def test_invalid_names(name):
    errors = {}
    assert v.validate_name(name, errors) is None
    assert "full_name" in errors


def test_name_whitespace_is_normalised():
    assert v.validate_name("  Ravi   Kumar ", {}) == "Ravi Kumar"


@pytest.mark.parametrize("email", ["a@b.co", "Student.One@College.EDU", "x+tag@uni.ac.in"])
def test_valid_emails(email):
    assert v.validate_email(email, {}) == email.lower()


@pytest.mark.parametrize("email", ["", "plain", "a@b", "a@@b.com", "' OR '1'='1", "a@b.com\nBcc:x@y.z",
                                   "<x>@y.com", "a" * 250 + "@b.com"])
def test_invalid_emails(email):
    errors = {}
    assert v.validate_email(email, errors) is None


@pytest.mark.parametrize("roll", ["21CSE00123", "ABCDEFGHIJ", "1234567890", "ABCDEF123456"])
def test_valid_roll_numbers(roll):
    assert v.validate_roll_number(roll, {}) == roll.upper()


@pytest.mark.parametrize("roll", ["", "123456789", "1234567890123", "21-CSE-0012", "21CSE 00123",
                                  "' OR 1=1 --", "21CSE0012;"])
def test_invalid_roll_numbers(roll):
    assert v.validate_roll_number(roll, {}) is None


@pytest.mark.parametrize("sem", ["1", "4", "8"])
def test_valid_semesters(sem):
    assert v.validate_semester(sem, {}) == int(sem)


@pytest.mark.parametrize("sem", ["0", "9", "-1", "01", "3.0", "+3", "abc", "", "1 OR 1=1", "1e0"])
def test_invalid_semesters(sem):
    errors = {}
    assert v.validate_semester(sem, errors) is None
    assert "semester" in errors


@pytest.mark.parametrize("branch", ["CSE", "AIML", "ME"])
def test_branch_whitelist_accepts(branch):
    assert v.validate_choice(branch, v.BRANCHES, {}, "branch", "branch") == branch


@pytest.mark.parametrize("branch", ["cse", "Computer", "CSE'--", "", "ADMIN"])
def test_branch_whitelist_rejects(branch):
    assert v.validate_choice(branch, v.BRANCHES, {}, "branch", "branch") is None


@pytest.mark.parametrize("gender", ["Male", "Female", "Other", "Prefer not to say"])
def test_gender_whitelist_accepts(gender):
    assert v.validate_choice(gender, v.GENDERS, {}, "gender", "gender") == gender


def test_gender_whitelist_rejects_unknown():
    assert v.validate_choice("Robot", v.GENDERS, {}, "gender", "gender") is None


@pytest.mark.parametrize("phone,ok", [("9876543210", True), ("", True), ("1234567890", False),
                                      ("98765", False), ("98765432101", False), ("+919876543210", False)])
def test_phone(phone, ok):
    errors = {}
    v.validate_phone(phone, errors)
    assert ("phone" not in errors) is ok


@pytest.mark.parametrize("pw", ["Str0ng!Passw0rd", "purple monkey dishwasher", "alllowercaselongpassphrase",
                                "a sentence with spaces is fine", "ಕನ್ನಡ unicode passphrase ok"])
def test_strong_passwords_accepted(pw):
    errors = {}
    assert v.validate_password(pw, pw, errors) == pw, errors


def test_no_composition_rules_nist():
    """NIST SP 800-63B-4: composition rules SHALL NOT be imposed - a long
    all-lowercase passphrase is acceptable."""
    errors = {}
    assert v.validate_password("correct mule battery hinge", "correct mule battery hinge", errors)


@pytest.mark.parametrize("pw,reason", [
    ("Aa1!short", "at least 15"),
    ("Sh0rt!Pass#1", "at least 15"),          # complex but too short
    ("A" * 129, "at most 128"),
    ("passwordpassword", "commonly used"),    # from the blocklist
    ("1234567890123456", "commonly used"),
])
def test_weak_passwords_rejected(pw, reason):
    errors = {}
    assert v.validate_password(pw, pw, errors) is None
    assert reason in errors["password"]


def test_password_must_not_contain_email_name():
    errors = {}
    v.validate_password("ashaverma-likes-tea", "ashaverma-likes-tea", errors, email="ashaverma@x.com")
    assert "name or email" in errors["password"]


def test_password_must_not_contain_full_name():
    errors = {}
    v.validate_password("i am Priyanka from cse", "i am Priyanka from cse", errors, name="Priyanka Rao")
    assert "name or email" in errors["password"]


def test_password_confirmation_mismatch():
    errors = {}
    v.validate_password("Str0ng!Passw0rd", "Str0ng!Passw0rd2", errors)
    assert "confirm_password" in errors


def test_breached_password_rejected_via_checker():
    errors = {}
    assert v.validate_password("some long passphrase", "some long passphrase", errors,
                               breach_check=lambda p: 4211) is None
    assert "4,211 known data breaches" in errors["password"]


def test_breach_service_outage_fails_open():
    errors = {}
    assert v.validate_password("some long passphrase", "some long passphrase", errors,
                               breach_check=lambda p: None)


def test_registration_returns_only_whitelisted_keys():
    form = {"full_name": "Asha Verma", "email": "a@b.co", "roll_number": "21CSE00123", "branch": "CSE",
            "semester": "5", "gender": "Female", "password": "Str0ng!Passw0rd",
            "confirm_password": "Str0ng!Passw0rd", "role": "admin", "is_admin": "1"}
    data, errors = v.validate_registration(form)
    assert not errors
    assert "role" not in data and "is_admin" not in data


@pytest.mark.parametrize("ident,expected", [
    ("21cse00123", "21CSE00123"), ("Asha@College.edu", "asha@college.edu"),
    ("' OR '1'='1", None), ("admin'--", None), ("", None), ("x" * 300, None),
])
def test_login_identifier(ident, expected):
    assert v.validate_login_identifier(ident) == expected
