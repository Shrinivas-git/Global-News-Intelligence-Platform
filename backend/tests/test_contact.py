from fastapi.testclient import TestClient

from app import mailer, main

client = TestClient(main.app)
GOOD = {"name": "Asha", "email": "asha@example.com", "message": "We want to advertise."}


def setup(monkeypatch):
    sent = []
    main._requests.clear()
    monkeypatch.setattr(mailer, "is_configured", lambda: True)
    monkeypatch.setattr(mailer, "send", lambda *a, **k: sent.append((a, k)))
    monkeypatch.setenv("CONTACT_EMAIL", "owner@example.com")
    return sent


def test_enquiry_goes_to_the_owner(monkeypatch):
    sent = setup(monkeypatch)
    assert client.post("/api/contact", json=GOOD).status_code == 200
    args, extra = sent[0]
    assert args[0] == "owner@example.com" and "Asha" in args[2]
    assert extra["reply_to"] == "asha@example.com"


def test_spam_and_bad_input_send_nothing(monkeypatch):
    sent = setup(monkeypatch)
    assert client.post("/api/contact", json={**GOOD, "website": "x"}).status_code == 200
    bad = {**GOOD, "email": "a@b.com\nBcc: x@y.com"}
    assert client.post("/api/contact", json=bad).status_code == 422
    assert sent == []


def test_too_many_messages(monkeypatch):
    setup(monkeypatch)
    codes = [client.post("/api/contact", json=GOOD).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]
