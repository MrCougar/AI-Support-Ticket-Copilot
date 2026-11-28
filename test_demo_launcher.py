"""Tests for demo_launcher.py (the portable demo) and build_demo.py's safety check.

Files go in pytest's tmp_path, so nothing here touches tickets.db, your saved launcher
settings, or the demo-data folder. Waitress and the browser are simulated, and nothing
calls Gemini or n8n. Run with:  python -m pytest
"""

import re
import sys

import pytest

if sys.platform != "win32":
    pytest.skip("The demo launcher reuses launcher.py, which is for Windows.", allow_module_level=True)

import build_demo
import database
import demo_launcher
from app import create_app


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    """Start every test without the app's settings. monkeypatch restores them afterwards,
    including the ones demo_launcher.main() writes into os.environ."""
    for name in ["GEMINI_API_KEY", "N8N_TRIAGE_WEBHOOK_URL", "DEMO_PASSWORD_HASH", "SECRET_KEY",
                 "LOCALHOST_HTTP", "DATABASE_PATH"]:
        monkeypatch.delenv(name, raising=False)


def sign_in_with_demo_password(app):
    """Sign in through the real form with the demo password; return the client, ready to send JSON."""
    client = app.test_client()
    page = client.get("/sign-in").get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    response = client.post("/sign-in", data={"password": demo_launcher.DEMO_PASSWORD, "csrf_token": token})
    assert response.status_code == 302  # redirected to the inbox
    inbox = client.get("/").get_data(as_text=True)
    client.environ_base["HTTP_X_CSRFTOKEN"] = re.search(r'name="csrf-token" content="([^"]+)"', inbox).group(1)
    return client


def start_demo(monkeypatch, data_folder):
    """Run demo_launcher.main() with Waitress and the browser simulated; return the app it served."""
    served = {}
    monkeypatch.setattr(demo_launcher.launcher, "portal_is_running", lambda url: False)
    monkeypatch.setattr(demo_launcher.launcher, "open_browser_when_ready", lambda url: None)
    monkeypatch.setattr(demo_launcher, "serve", lambda app, listen: served.update(app=app, listen=listen))
    assert demo_launcher.main([str(data_folder)]) == 0
    assert served["listen"] == "127.0.0.1:8765"
    return served["app"]


def test_a_new_demo_database_gets_one_labeled_sample_ticket_ready_to_approve(tmp_path):
    database_path = demo_launcher.prepare_demo_database(tmp_path / "demo-data")

    assert database_path == tmp_path / "demo-data" / "demo_tickets.db"
    [ticket] = database.list_tickets(database_path)
    assert ticket["subject"].startswith("[SAMPLE]")
    assert "refund" in ticket["message"].lower()
    assert ticket["category"] == "Billing"
    assert ticket["draft_reply"] == demo_launcher.SAMPLE_DRAFT
    assert ticket["priority_review"] is True
    assert ticket["status"] == "Open"
    assert ticket["approved_reply"] is None


def test_restarting_the_demo_keeps_the_tickets_instead_of_adding_the_sample_again(tmp_path):
    data_folder = tmp_path / "demo-data"
    database_path = demo_launcher.prepare_demo_database(data_folder)
    database.approve_reply(database_path, 1, "Edited reply")

    demo_launcher.prepare_demo_database(data_folder)  # the next launch

    [ticket] = database.list_tickets(database_path)
    assert ticket["status"] == "Approved"
    assert ticket["approved_reply"] == "Edited reply"


def test_the_demo_uses_its_own_database_and_password_and_an_approval_survives_a_restart(tmp_path, monkeypatch):
    # Your own app's database setting must be ignored by the demo.
    your_database = tmp_path / "your" / "tickets.db"
    monkeypatch.setenv("DATABASE_PATH", str(your_database))
    data_folder = tmp_path / "demo-data"

    client = sign_in_with_demo_password(start_demo(monkeypatch, data_folder))
    [sample] = client.get("/api/tickets").get_json()
    edited = sample["draft_reply"] + "\n\nP.S. Edited by the reviewer."
    response = client.post(f"/api/tickets/{sample['id']}/approve", json={"approved_reply": edited})
    assert response.status_code == 200

    # Start again, like closing the window and double-clicking the .cmd once more.
    client = sign_in_with_demo_password(start_demo(monkeypatch, data_folder))
    [ticket] = client.get("/api/tickets").get_json()
    assert ticket["status"] == "Approved"
    assert ticket["approved_reply"] == edited
    assert ticket["priority_review"] is None  # approving cleared the flag
    assert not your_database.exists()


def test_the_demo_sign_in_page_shows_the_demo_password(tmp_path, monkeypatch):
    app = start_demo(monkeypatch, tmp_path / "demo-data")
    page = app.test_client().get("/sign-in").get_data(as_text=True)
    assert f"Demo password: {demo_launcher.DEMO_PASSWORD}" in page


def test_your_own_app_shows_no_password_hint(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-only-secret-key-" * 3)
    monkeypatch.setenv("DEMO_PASSWORD_HASH", "pbkdf2:sha256:1000$salt$" + "0" * 64)
    page = create_app(tmp_path / "test.db").test_client().get("/sign-in").get_data(as_text=True)
    assert "sign-in-hint" not in page


def test_the_build_check_passes_a_clean_package(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "app.py").write_text('print("hello")\n', encoding="utf-8")
    build_demo.check_package(tmp_path)  # doesn't stop the build


@pytest.mark.parametrize("name, content", [
    ("tickets.db", b"SQLite format 3"),
    ("settings.dat", b"encrypted"),
    (".env", b"GEMINI_API_KEY=x"),
    ("notes.txt", b"key: AIza" + b"A" * 35),
    ("notes.txt", b"hash: scrypt:32768:8:1$abcdefgh$" + b"0123456789abcdef" * 4),
])
def test_the_build_check_stops_for_local_data_or_credentials(tmp_path, name, content):
    (tmp_path / name).write_bytes(content)
    with pytest.raises(SystemExit, match="must not contain"):
        build_demo.check_package(tmp_path)


def test_the_build_check_stops_for_a_value_from_your_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("N8N_TRIAGE_WEBHOOK_URL", "https://my-private-n8n.example/webhook/abc")
    (tmp_path / "copied.txt").write_text("url = https://my-private-n8n.example/webhook/abc", encoding="utf-8")
    with pytest.raises(SystemExit, match="must not contain"):
        build_demo.check_package(tmp_path)
