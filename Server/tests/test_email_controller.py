import sys
import pathlib
import os
import pytest

# Ensure Server root is importable when running tests from Server/tests
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controllers import email_controller


def test_missing_env_raises(monkeypatch):
    # Ensure sender vars are not present
    monkeypatch.delenv("SENDER_EMAIL", raising=False)
    monkeypatch.delenv("SENDER_PASSWORD", raising=False)

    with pytest.raises(RuntimeError):
        email_controller.send_simple_email("to@example.com", "s", "b")


def test_send_uses_starttls_and_login(monkeypatch):
    # Prepare env
    monkeypatch.setenv("SENDER_EMAIL", "from@example.com")
    monkeypatch.setenv("SENDER_PASSWORD", "secret")
    monkeypatch.setenv("SMTP_HOST", "smtp.test")
    monkeypatch.setenv("SMTP_PORT", "587")

    instances = []

    class DummySMTP:
        def __init__(self, host, port):
            self.host = host
            self.port = port
            self.ehlo_called = False
            self.tls_started = False
            self.logged = None
            self.sent = None

        def __enter__(self):
            instances.append(self)
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def ehlo(self):
            self.ehlo_called = True

        def starttls(self):
            self.tls_started = True

        def login(self, user, pwd):
            self.logged = (user, pwd)

        def send_message(self, msg):
            self.sent = msg

    # Patch smtplib.SMTP used in the module
    monkeypatch.setattr("controllers.email_controller.smtplib.SMTP", DummySMTP)

    email_controller.send_simple_email("to@example.com", "subj", "body")

    assert len(instances) == 1
    inst = instances[0]
    assert inst.host == "smtp.test"
    assert inst.port == 587
    assert inst.tls_started is True
    assert inst.logged == ("from@example.com", "secret")
    assert inst.sent is not None


def test_send_without_starttls(monkeypatch):
    # When SMTP_PORT is not in (587,25) no starttls should be called
    monkeypatch.setenv("SENDER_EMAIL", "from@example.com")
    monkeypatch.setenv("SENDER_PASSWORD", "secret")
    monkeypatch.setenv("SMTP_HOST", "smtp.test")
    monkeypatch.setenv("SMTP_PORT", "1025")

    instances = []

    class DummySMTP2:
        def __init__(self, host, port):
            self.port = port
            self.tls_started = False
            self.logged = None
            self.sent = None

        def __enter__(self):
            instances.append(self)
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def ehlo(self):
            pass

        def starttls(self):
            self.tls_started = True

        def login(self, user, pwd):
            self.logged = (user, pwd)

        def send_message(self, msg):
            self.sent = msg

    monkeypatch.setattr("controllers.email_controller.smtplib.SMTP", DummySMTP2)

    email_controller.send_simple_email("to@example.com", "s", "b")

    inst = instances[0]
    assert getattr(inst, "tls_started", False) is False
    assert inst.logged == ("from@example.com", "secret")
    assert inst.sent is not None
