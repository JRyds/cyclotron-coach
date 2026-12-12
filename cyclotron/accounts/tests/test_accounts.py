"""Ports v1 tests/test_security.py (lock-out) and the password parts of tests/test_main.py."""

from datetime import UTC, datetime, timedelta

import pytest

from cyclotron.accounts import _passwords, api


@pytest.fixture(autouse=True)
def fast_scrypt(monkeypatch):
    monkeypatch.setattr(_passwords, "_SCRYPT", {"n": 2**8, "r": 8, "p": 1})


def test_five_wrong_passwords_lock_the_username():
    uid = api.create("jp", "password123")
    now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    for _ in range(5):
        assert api.verify("jp", "no", now).refused == "wrong"
    assert api.verify("jp", "password123", now).refused == "locked"  # right password, still locked
    ok = api.verify("jp", "password123", now + timedelta(minutes=16))
    assert ok.user_id == uid and ok.must_change_password


def test_one_time_password_must_be_changed_and_admin_flag():
    uid = api.create("sofia", "first-pass", is_admin=False)
    admin = api.create("jp", "first-pass", is_admin=True)
    assert api.is_admin(admin) and not api.is_admin(uid)
    assert not api.change_password(uid, "wrong", "new-password")
    assert api.change_password(uid, "first-pass", "new-password")
    assert not api.verify("sofia", "new-password").must_change_password
    with pytest.raises(ValueError):
        api.change_password(uid, "new-password", "short")


def test_reset_and_disable():
    uid = api.create("sofia", "first-pass")
    temp = api.reset(uid)
    assert api.verify("sofia", temp).must_change_password
    api.disable(uid)
    assert api.verify("sofia", temp).refused == "wrong"


def test_usernames_ignore_case():
    api.create("JP", "password123")
    with pytest.raises(ValueError):
        api.create("jp", "password123")


def test_hash_round_trip():
    stored = _passwords.hash_password("secret")
    assert stored.startswith("scrypt$") and _passwords.verify_password("secret", stored)
    assert not _passwords.verify_password("other", stored) and not _passwords.verify_password("x", "bad")
