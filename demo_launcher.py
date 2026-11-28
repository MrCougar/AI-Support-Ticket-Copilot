"""Start the portable Ticket Copilot demo, for reviewers.

The portable ZIP (made by build_demo.py) runs this file from "Start Ticket Copilot Demo.cmd"
with its own bundled Python, so the reviewer needs no Python, Git, or Docker. It:

1. Uses its own database, demo_tickets.db in the demo-data folder, never your tickets.db.
   The first time, it adds one sample refund ticket with a saved draft and a priority flag.
2. Uses a fixed demo password (shown on the sign-in page) and a new SECRET_KEY each time,
   so it never asks for or saves any credentials.
3. Starts Waitress on http://127.0.0.1:8765 (not 8080, so it never clashes with your own
   launcher) and opens the default browser.

Live Gemini drafts and n8n priority checks work only for people who set GEMINI_API_KEY and
N8N_TRIAGE_WEBHOOK_URL themselves before starting it (see README.md). Without them, the
sample ticket can still be edited and approved.

From the project folder you can run it with:  .venv\\Scripts\\python.exe demo_launcher.py
"""

import os
import secrets
import sys
import threading
from pathlib import Path

from waitress import serve
from werkzeug.security import generate_password_hash

import database
import launcher
from app import create_app

HOST = "127.0.0.1"
PORT = 8765
DEMO_URL = f"http://{HOST}:{PORT}/"
DEMO_PASSWORD = "copilot-demo"
# Used when no folder is given: demo-data next to this file (Git ignores it).
# The ZIP's .cmd passes the demo-data folder next to itself instead.
DEFAULT_DATA_FOLDER = Path(__file__).parent / "demo-data"

SAMPLE_SUBJECT = "[SAMPLE] Refund for a double charge"
SAMPLE_MESSAGE = (
    "Hi, I was charged twice for my March subscription. Please refund the extra charge. Thanks, Sam\n\n"
    "(Sample ticket included with the demo. Sam isn't a real customer.)"
)
SAMPLE_CATEGORY = "Billing"
# Written in advance for the demo, following the same rules as the Gemini prompt in ai_drafts.py.
SAMPLE_DRAFT = (
    "Hi Sam,\n\n"
    "Thanks for letting us know, and sorry for the trouble with your March subscription. "
    "So we can look into the two charges, please reply with the date and amount of each one, "
    "and the email address on your account. Once we have those details, we can check the "
    "payments and explain the next steps.\n\n"
    "Best regards,\n"
    "The Support Team"
)


def add_sample_ticket(database_path):
    """Save the sample refund ticket with its draft and a Priority review flag, and return it.

    It uses the same database functions as the app, so the ticket is exactly what the app would
    have saved after Gemini wrote the draft and n8n flagged it.
    """
    ticket = database.create_ticket(database_path, SAMPLE_SUBJECT, SAMPLE_MESSAGE)
    database.save_draft(database_path, ticket["id"], SAMPLE_CATEGORY, SAMPLE_DRAFT)
    database.save_priority_review(database_path, ticket["id"], SAMPLE_CATEGORY, True)
    return database.get_ticket(database_path, ticket["id"])


def prepare_demo_database(data_folder):
    """Create the demo database if needed, add the sample ticket to an empty one, and return its path.

    Later launches find the tickets already there, so edits and approvals are kept.
    """
    data_folder.mkdir(parents=True, exist_ok=True)
    database_path = data_folder / "demo_tickets.db"
    database.init_db(database_path)
    if not database.list_tickets(database_path):  # the app can't delete tickets, so only a new database is empty
        add_sample_ticket(database_path)
        print("Added the sample refund ticket to the demo inbox.")
    return database_path


def describe_live_services(environment):
    """Say whether Gemini and n8n are set up, so a reviewer knows what to expect from those buttons."""
    if environment.get("GEMINI_API_KEY", "").strip():
        print("Gemini: GEMINI_API_KEY is set, so Generate draft calls Gemini.")
    else:
        print("Gemini: not set up, so Generate draft shows a message instead (see README.md to set it up).")
    if environment.get("N8N_TRIAGE_WEBHOOK_URL", "").strip():
        print("n8n: N8N_TRIAGE_WEBHOOK_URL is set, so drafts and Check priority ask your n8n workflow.")
    else:
        print("n8n: not set up, so Check priority shows a message instead (see README.md to set it up).")


def main(arguments):
    data_folder = Path(arguments[0]).resolve() if arguments else DEFAULT_DATA_FOLDER

    if launcher.portal_is_running(DEMO_URL):
        print("The demo is already running. Opening it in your browser.")
        launcher.open_in_browser(DEMO_URL)
        return 0

    database_path = prepare_demo_database(data_folder)

    # The app reads its sign-in settings from the environment. These are demo-only values,
    # set just for this process: the password is public, and SECRET_KEY is new on every start.
    os.environ["DEMO_PASSWORD_HASH"] = generate_password_hash(DEMO_PASSWORD)
    os.environ["SECRET_KEY"] = secrets.token_hex(32)
    os.environ["LOCALHOST_HTTP"] = "1"  # plain http is fine on 127.0.0.1 (see README.md)
    app = create_app(database_path, sign_in_hint=f"Demo password: {DEMO_PASSWORD}")

    print(f"\nDemo database: {database_path}")
    describe_live_services(os.environ)
    print(f"\nStarting the AI Support Ticket Copilot demo at {DEMO_URL}")
    print(f"Sign in with the demo password: {DEMO_PASSWORD}")
    print("Leave this window open while you use the demo. Close it (or press Ctrl+C) to stop.\n")
    threading.Thread(target=launcher.open_browser_when_ready, args=(DEMO_URL,), daemon=True).start()
    try:
        serve(app, listen=f"{HOST}:{PORT}")  # runs until Ctrl+C or the window closes
    except OSError as error:
        print(f"Couldn't start on port {PORT}. Another program may be using it. ({error})")
        return 1
    print("Demo stopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
