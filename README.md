# AI Support Ticket Copilot

A small support inbox built with Python, Flask, SQLite, and vanilla JavaScript. Google Gemini drafts the replies, an n8n workflow flags tickets that need priority review, and a person reviews and approves the replies.

## Two ways to try it

### 1. Try the Windows demo

Nothing to install: the download includes everything it needs. You need 64-bit Windows 10 or 11.

1. Download **[Ticket-Copilot-Demo-Windows.zip](https://github.com/MrCougar/AI-Support-Ticket-Copilot/releases/latest/download/Ticket-Copilot-Demo-Windows.zip)** from the [latest release](https://github.com/MrCougar/AI-Support-Ticket-Copilot/releases/latest).
2. Right-click the ZIP, choose **Extract All**, then click **Extract**.
3. In the extracted **Ticket Copilot Demo** folder, double-click **`Start Ticket Copilot Demo.cmd`**.
4. Your browser opens the demo. Sign in with the password **`copilot-demo`**.

The inbox already has a sample refund ticket with a saved draft reply and a **Priority review** flag. Edit the reply and click **Approve reply**, or create your own ticket under **New ticket**. You don't need Gemini or n8n for any of this.

Leave the black window open while you use the demo, and close it to stop. Your changes are still there the next time you start it.

**AI drafts for your own tickets:** close the black window. In the **Ticket Copilot Demo** folder, right-click an empty space and choose **Open in Terminal** (on Windows 10: Shift + right-click, **Open PowerShell window here**). Then run these two lines. The first asks for your own [Gemini API key](https://aistudio.google.com/apikey) without showing it. At the hidden prompt, **right-click to paste** (Ctrl+V can type an invisible character instead):

```powershell
$env:GEMINI_API_KEY = [Net.NetworkCredential]::new("", (Read-Host "Gemini API key" -AsSecureString)).Password
& ".\Start Ticket Copilot Demo.cmd"
```

Sign in again and click **Generate draft** on your ticket. Priority flags for new tickets also need n8n (see option 2).

### 2. Run with Gemini and n8n

Run the app from the source code with your own Gemini API key and n8n workflow. Follow [Setup](#setup-windows-powershell), then [Start the demo on Windows](#start-the-demo-on-windows). The [Gemini API key](#gemini-api-key) and [n8n priority check](#n8n-priority-check) sections explain each service.

A fresh source setup starts with an empty inbox, without the sample ticket. Submit a ticket, then click **Generate draft**: Gemini writes its category and draft reply. n8n then flags unapproved Billing tickets for priority review. Finally, a person edits the reply and approves it. Nothing is ever sent to the customer.

![The Windows demo: the New ticket form, and the sample refund ticket with its Priority review flag, Billing category, and editable draft reply](docs/images/windows-demo-inbox.png)

## What it does

![Wrong Pant Size refund ticket showing the Billing category, Priority review flag, and editable AI draft ready for approval](docs/images/wrong-pant-size.png)

- **Milestone 1:** submit a customer ticket in the browser, see it in the inbox (newest first), and still see it after restarting the app.
- **Milestone 2:** click **Generate draft** on a ticket to get a category (Billing, Technical, Account, or Other) and a draft reply from Gemini. Both are saved under the ticket as **Draft for review**. Nothing is ever sent to the customer.
- **Milestone 3:** edit the draft right in the inbox, then click **Approve reply**. The text is saved exactly as typed and the ticket is marked **Approved**. Gemini's original draft is kept separately for comparison. An approved reply is read-only, and the server refuses new drafts for that ticket. Approving only updates the app's database: it doesn't call Gemini or send anything to the customer.
- **Milestone 4:** after a draft is saved, Flask asks your n8n workflow whether the ticket needs priority review. Flagged tickets that aren't approved yet show a **Priority review** label. Approving the reply clears the flag. **Check priority** asks n8n again about a saved draft, without generating a new one.
- **Private demo sign-in:** the inbox and every ticket API route need a sign-in with a single demo password. **Sign out** ends the session.

To build the demo ZIP yourself, see [Build the portable demo](#build-the-portable-demo).

## Setup (Windows PowerShell)

You need Python 3 (tested with Python 3.14) and Git. Get the code:

```powershell
git clone https://github.com/MrCougar/AI-Support-Ticket-Copilot.git
cd AI-Support-Ticket-Copilot
```

Then run these once, from the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If `python` isn't recognized, use `py` for the first command. If PowerShell says *running scripts is disabled on this system*, allow local scripts for your user account, then run the `Activate.ps1` line again:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Updating an existing copy? Activate the venv and run the `pip install` line again to add new packages (the Gemini package from milestone 2, Waitress for serving the app, and Flask-WTF for the sign-in's CSRF protection).

## Start the demo on Windows

After the setup above, double-click **`Start Ticket Copilot.cmd`** in the project folder in File Explorer. You don't need VS Code or a terminal. A window opens and starts the app with Waitress at <http://127.0.0.1:8080>, using `tickets.db` in the project folder. Your default browser opens on the sign-in page as soon as the app is ready.

### First launch

The first time, the window asks for the settings it doesn't have yet, then saves them, so later launches start straight away:

1. **Gemini API key.** Copy the key (for example with AI Studio's copy button), then press Enter in the window. The launcher reads it from the clipboard, so there's nothing to paste, and it shows only the key's length, never the key.
2. **n8n webhook.** Press Enter to use `http://localhost:18080/webhook/ticket-triage`, the included workflow on your local n8n, or type a different Production URL (see [n8n priority check](#n8n-priority-check)).
3. **Demo password.** Choose one of at least 12 characters and type it twice. Only its hash is saved, never the password.
4. The session secret (`SECRET_KEY`) is generated for you.

Starting from a PowerShell window that still has these settings as `$env:` variables, for example with `& ".\Start Ticket Copilot.cmd"`? The launcher saves those values instead of asking for them, including your current demo password's hash.

The settings are saved in `%LOCALAPPDATA%\AI Support Ticket Copilot\settings.dat`, outside the project folder and Git. The file is encrypted with Windows' data protection (DPAPI), so only your Windows account on this computer can read it. To change a setting, such as a new Gemini key or demo password, delete the file and start again. The launcher then asks for everything once more:

```powershell
Remove-Item "$env:LOCALAPPDATA\AI Support Ticket Copilot\settings.dat"
```

### Start and stop

- **Start:** double-click `Start Ticket Copilot.cmd`, then sign in with the demo password. Start n8n (on port 18080) too, before or after. If n8n isn't answering, the window says so. Everything else still works, and **Check priority** can try again later.
- **Already running?** Double-clicking again just opens the browser.
- **Stop:** close the launcher window, or press Ctrl+C in it. If the window then asks *Terminate batch job (Y/N)?*, press Y.
- If the window says port 8080 is in use, another program is using it, such as a `waitress-serve` you started in a terminal. Stop that one first.

### Demo walkthrough

1. Sign in with the demo password.
2. Under **New ticket**, enter a fictional refund request and click **Submit ticket**. For example:
   - **Subject:** `Refund for a double charge`
   - **Customer message:** `Hi, I was charged twice for my March subscription. Please refund the extra charge. Thanks, Sam`
3. On the new ticket in the **Inbox**, click **Generate draft**. Gemini chooses a category and writes a reply, shown under **Draft for review** with **Category: Billing**.
4. Flask sends the ticket's category to n8n, and the ticket shows the **Priority review** label before anyone approves it. Billing tickets that aren't approved yet are flagged. If Gemini chose another category, click **Regenerate draft**. If n8n wasn't running, start it and click **Check priority**.
5. Edit the reply in the text box if you like, then click **Approve reply**. The ticket is marked **Approved** and the priority label goes away. The reply is only saved in the app: nothing is sent to the customer.
6. Click **Sign out** when you're done.

The sections below explain each setting, and how to run the app from a terminal or on a host instead.

## Gemini API key

Drafts need a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey). The app reads it on the server from the `GEMINI_API_KEY` environment variable, so it never reaches the browser.

Set it in the terminal you'll start the app from. This asks for the key without showing it, and keeps it only for that terminal window:

```powershell
$env:GEMINI_API_KEY = [Net.NetworkCredential]::new("", (Read-Host "Gemini API key" -AsSecureString)).Password
```

At the hidden prompt, **right-click to paste**. Ctrl+V can type an invisible character instead of pasting. To check the key without showing it (AI Studio keys are usually 39 characters and start with `AIza`):

```powershell
$k = $env:GEMINI_API_KEY; "length: $($k.Length), starts with AIza: $($k.StartsWith('AIza')), only normal characters: $($k -cmatch '^[!-~]+$')"
```

Never put the key in a project file or commit it. Without a key, everything else still works and **Generate draft** explains what's missing. The model (`gemini-3.1-flash-lite`) is set by `MODEL` in `ai_drafts.py`, and the Gemini API version (`v1beta`) by `API_VERSION`.

## n8n priority check

Flask sends each saved draft's ticket to an n8n webhook. The workflow is included as `workflows/Support Ticket Triage.json`. It flags `Billing` tickets that aren't approved yet, and answers `false` for everything else.

To use it:
1. In n8n, import the file (**Import from File** in the workflow editor's menu).
2. Make sure the workflow is active.
3. Copy the **Production URL** from its Webhook node.

Set that address in the terminal you'll start the app from. On Windows, with n8n running locally on port 18080, it is:

```powershell
$env:N8N_TRIAGE_WEBHOOK_URL = "http://localhost:18080/webhook/ticket-triage"
```

Use your own n8n address and port if they differ. The path `ticket-triage` comes from the included workflow's Webhook node.

If the webhook has no authentication, anyone with the URL can run the workflow, so keep it out of project files. The app never sends it to the browser or writes it to the logs.

Flask sends a `POST` with only these three fields, never the customer's message or the reply:

```json
{"ticket_id": 7, "category": "Billing", "approved": false}
```

`approved` is always `false`, because only tickets that aren't approved yet get checked. n8n must answer with JSON like this:

```json
{"ticket_id": 7, "priority_review": true}
```

The answer is checked before it's saved:
- `ticket_id` must be the same number that was sent. `"7"` (text) doesn't match.
- `priority_review` must be `true` or `false`. `"true"` (text) doesn't count.

Anything else is shown as an error and nothing is saved. In n8n, make sure that:
- the Webhook node accepts `POST`;
- the workflow is active, because the Production URL only answers then;
- the Webhook node answers with that JSON, either when the last node finishes or through a **Respond to Webhook** node. If it responds **Immediately**, n8n sends "Workflow was started" instead.

Flask waits up to 5 seconds for an answer (`TIMEOUT_SECONDS` in `n8n_triage.py`). If n8n is stopped, slow, or answers with an error, the draft is still saved, the inbox shows why, and the agent can click **Check priority** to try again or simply approve the reply. Without `N8N_TRIAGE_WEBHOOK_URL`, everything else still works and the priority check explains what's missing.

## Sign-in settings

The app is a private demo: the inbox and every ticket API route need a sign-in with one shared demo password. It reads two settings from the environment, and refuses to start without them:

| Variable | What it holds |
| --- | --- |
| `DEMO_PASSWORD_HASH` | A Werkzeug hash of the demo password, never the password itself |
| `SECRET_KEY` | A long random value that signs the session cookie, so it can't be forged |

Make both in the terminal you'll start the app from, with the venv active. Neither command shows the password or saves anything to a file.

**1. Choose the password privately.** This asks for it twice without showing it, then keeps only its hash:

```powershell
$env:DEMO_PASSWORD_HASH = python -c "import getpass, sys; from werkzeug.security import generate_password_hash; first = getpass.getpass('Choose the demo password: '); second = getpass.getpass('Type it again: '); first == second or sys.exit('The two passwords were different. Run the command again.'); len(first) >= 12 or sys.exit('Use at least 12 characters. Run the command again.'); print(generate_password_hash(first))"
```

Type the password, or right-click to paste it (Ctrl+V can type an invisible character instead). Use at least 12 characters: anyone who can reach a hosted copy can try passwords.

**2. Generate the session secret locally:**

```powershell
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
```

**3. Only when testing on this computer over plain `http://`,** allow the session cookie without HTTPS:

```powershell
$env:LOCALHOST_HTTP = "1"
```

By default the session cookie is only sent over HTTPS, which is right for a hosted copy. Never set `LOCALHOST_HTTP` on a host.

To use the same values on a host, copy each into the host's environment settings, one at a time, without showing it:

```powershell
$env:DEMO_PASSWORD_HASH | Set-Clipboard
$env:SECRET_KEY | Set-Clipboard
```

The hash contains `$` signs, so if you ever type it into PowerShell yourself, put it in single quotes. Changing `SECRET_KEY` signs everyone out.

The settings last only for that terminal window. Run the commands again in a new one, choosing the same password if you want to keep it.

A sign-in lasts up to 12 hours. Every change the page sends carries a CSRF token, which proves the request came from the page itself, so other websites can't act on your behalf.

## Run the app

In the terminal you'll run the app from, set `DEMO_PASSWORD_HASH`, `SECRET_KEY`, and `LOCALHOST_HTTP` (see [Sign-in settings](#sign-in-settings)), and `GEMINI_API_KEY` and `N8N_TRIAGE_WEBHOOK_URL`, first. Environment variables are read when the app starts, so restart the app after changing one.

```powershell
.\.venv\Scripts\Activate.ps1   # needed in each new terminal
python app.py                  # Flask's development server, with debugging on
```

Open <http://127.0.0.1:5000> and sign in with the demo password. Press `Ctrl+C` in the terminal to stop the server. This development server is only for your own computer. To serve the app, use Waitress (see [Serve with Waitress](#serve-with-waitress)).

Tickets, drafts, approvals, and n8n's answers are saved in `tickets.db` in the project folder, next to `app.py`, whichever folder you start the app from. `DATABASE_PATH` can choose another file (see [Database location](#database-location)). The database is created the first time the app runs, and Git ignores it. A database from an earlier milestone is upgraded automatically when the app starts. The new columns are added, and every ticket, draft, and approval is kept. Saved drafts open ready for review, and **Check priority** works on them straight away. To start over with an empty inbox, stop the app and run `Remove-Item tickets.db`.

## Serve with Waitress

[Waitress](https://docs.pylonsproject.org/projects/waitress/) is a production web server for Python apps, installed with the other requirements. It builds the app by calling `create_app()` in `app.py`, and it never turns on Flask's debugger.

Run `waitress-serve` from the project folder, because it looks for `app.py` in the current folder. Set the environment variables first, in the same terminal or in your host's settings. Without `DEMO_PASSWORD_HASH` and `SECRET_KEY`, both commands below stop with an error that names the missing setting.

**Test it on this computer (Windows PowerShell),** after making the sign-in settings, including `LOCALHOST_HTTP`:

```powershell
.\.venv\Scripts\Activate.ps1
waitress-serve --listen=127.0.0.1:8080 --call app:create_app
```

Open <http://127.0.0.1:8080> and sign in. Press `Ctrl+C` to stop it.

**On a host** that serves the app over HTTPS and gives it its port in the `PORT` environment variable, use this start command:

```bash
waitress-serve --host=0.0.0.0 --port=$PORT --call app:create_app
```

In PowerShell, write `--port=$env:PORT` instead.

Set these in the host's environment settings, never in project files:

| Variable | Example | Purpose |
| --- | --- | --- |
| `DEMO_PASSWORD_HASH` | `scrypt:32768:8:1$...$...` | Required. The demo password's hash (see [Sign-in settings](#sign-in-settings)) |
| `SECRET_KEY` | `64 random hex characters` | Required. Signs the session cookie |
| `GEMINI_API_KEY` | `your-gemini-api-key` | Generates drafts |
| `N8N_TRIAGE_WEBHOOK_URL` | `https://n8n.example.com/webhook/ticket-triage` | The priority check. It must be an address the host can reach: `localhost` only works when n8n runs on the same machine as the app |
| `DATABASE_PATH` | `/var/data/tickets.db` | Where the SQLite file is kept (see below) |

### Database location

Without `DATABASE_PATH`, the app uses `tickets.db` next to `app.py`. To keep the database somewhere else, set `DATABASE_PATH` to the file's full path before starting the app:

```powershell
$env:DATABASE_PATH = "D:\ticket-data\tickets.db"
```

The folder must already exist. The file is created and upgraded on the first start, and the same path keeps the same tickets across restarts.

On a host, use a path on a persistent disk. Many hosts reset the app's own folder on every deploy, which would delete the tickets. Run a single copy of the app, because SQLite can't be shared between servers.

The sign-in is one shared password for a private demo, not separate user accounts. Choose a long password, and share it only with people who should see the tickets.

Wrong passwords are logged and rate limited. Each address may enter 5 wrong passwords within 15 minutes. After that, the sign-in page answers `429 Too Many Requests` with *Too many wrong passwords. Try again in N minutes.*, and it doesn't even check passwords from that address until then. A correct password resets the count. The counts are kept in memory, so restarting the app clears them. The limits are `MAX_FAILURES` and `WINDOW_SECONDS` in `sign_in_limits.py`.

On a host, the app sees each visitor's address only if Waitress trusts the host's proxy. Otherwise every visitor appears to come from the proxy, and 5 wrong passwords from anyone lock everyone out for 15 minutes. If your host puts a proxy in front of the app, add Waitress's proxy options to the start command, using the proxy address and header from your host's documentation. For example: `--trusted-proxy=10.0.0.1 --trusted-proxy-headers=x-forwarded-for`.

## Run the tests

```powershell
python -m pytest
```

The tests use a temporary database, a simulated Gemini, and a simulated n8n webhook. They never touch `tickets.db`, need no API key or n8n, and never call the real services. They use their own test password and secret key, so they don't need your sign-in settings. The launcher tests simulate the prompts, the browser, and Waitress, and never read your saved settings.

## Build the portable demo

From the project folder, with the `.venv` set up, run:

```powershell
.\.venv\Scripts\python.exe build_demo.py
```

It writes `dist\Ticket-Copilot-Demo-Windows.zip` and prints its SHA-256. It needs internet the first time, to download Python's official embeddable package from python.org (the same version as your `.venv`). It checks that `python.exe` is signed by the Python Software Foundation, then installs the packages from `requirements.txt` (without pytest) at the versions in your `.venv`.

Only the app files listed in `build_demo.py` are copied, plus `portable_demo\` (the `.cmd` and the reviewer's `README.txt`). Your `tickets.db`, `.env`, `.venv`, and saved launcher settings are never copied. Before zipping, the build checks every file and stops if it finds a database, a settings file, a Gemini key, a password hash, your settings' current values, or a path on your computer.

To try the demo from the project without building it, run `.\.venv\Scripts\python.exe demo_launcher.py`. It keeps its database in `demo-data\`, which Git ignores.

## API

Every route below needs a signed-in session. Without one, the server answers `401` with `{"error": "Sign in first."}` before it reads a ticket, changes anything, or calls Gemini or n8n.

Every `POST` must also send the page's CSRF token in an `X-CSRFToken` header. `static/app.js` reads it from the `csrf-token` `<meta>` tag in the inbox page.

| Request | Body | Success response |
| --- | --- | --- |
| `GET /api/tickets` | none | `200` with a list of tickets, newest first |
| `POST /api/tickets` | `{"subject": "...", "message": "..."}` | `201` with the saved ticket |
| `POST /api/tickets/<id>/draft` | none | `200` with the ticket, including its new draft and n8n's answer |
| `POST /api/tickets/<id>/priority` | none | `200` with the ticket, including n8n's new answer |
| `POST /api/tickets/<id>/approve` | `{"approved_reply": "..."}` | `200` with the ticket, now `Approved` |

A ticket looks like `{"id": 1, "subject": "...", "message": "...", "created_at": "2026-11-22T14:03:00+00:00", "category": "Billing", "draft_reply": "...", "status": "Open", "approved_reply": null, "priority_review": true}`.

- `category` and `draft_reply` are `null` until a draft is generated.
- `status` is `"Open"` until the reply is approved, then `"Approved"`.
- `approved_reply` holds the approved text, exactly as the agent saved it. `draft_reply` keeps Gemini's original draft.
- `priority_review` is `null` until n8n answers, then `true` or `false`. A new draft sets it back to `null` until n8n checks it, because the category may have changed. Approving the reply also sets it to `null`.

Errors come back as `{"error": "..."}`. A failed request changes nothing, so saved drafts, approvals, and n8n's earlier answers stay as they were.

The draft route is the one exception. If Gemini succeeds but the n8n check fails, the draft is still saved, and the `200` response adds `"priority_error": "..."` with the reason.

| Status | Meaning |
| --- | --- |
| `400` | A ticket field or the reply to approve is blank or whitespace-only, or the CSRF token is missing or out of date |
| `401` | Not signed in |
| `404` | No ticket has that id |
| `409` | The ticket is already approved (no new draft, no second approval, no priority check). Or it has no draft yet. Or it was approved or got a new draft while n8n was checking it, so n8n's late answer was dropped |
| `429` | The Gemini quota or rate limit was reached |
| `500` | The database couldn't save |
| `502` | Gemini or n8n failed, couldn't be reached, or gave an invalid answer |
| `503` | `GEMINI_API_KEY` or `N8N_TRIAGE_WEBHOOK_URL` isn't set or isn't valid |
| `504` | n8n didn't answer within 5 seconds |

## Project layout

| File | What it does |
| --- | --- |
| `templates/sign_in.html` | The sign-in page |
| `templates/index.html` | The page: ticket form, inbox, and Sign out button |
| `static/app.js` | Sends tickets, draft requests, priority checks, and approvals to the API (with the CSRF token), and draws the inbox |
| `static/style.css` | Page styles |
| `app.py` | Flask routes, sign-in, CSRF checks, and validation |
| `sign_in_limits.py` | Rate limiting for the sign-in page: counts wrong passwords per address |
| `database.py` | SQLite code: create and upgrade the table, save tickets, drafts, priority flags, and approvals, list tickets |
| `ai_drafts.py` | Gemini: the prompt, the model name, structured output, and checking the answer |
| `n8n_triage.py` | n8n: send the ticket to the webhook, wait up to 5 seconds, and check the answer |
| `test_app.py` | Tests for sign-in (including rate limiting), tickets, drafts, approvals, and priority checks (Gemini and n8n are simulated) |
| `Start Ticket Copilot.cmd` | Double-click to start the demo on Windows: runs `launcher.py` with the project's `.venv` |
| `launcher.py` | Asks once for missing settings, saves them encrypted outside the project, starts Waitress on 127.0.0.1:8080, and opens the browser |
| `test_launcher.py` | Tests for the launcher's saved settings, first-launch questions, and start-up (prompts, browser, and Waitress are simulated) |
| `demo_launcher.py` | The portable demo: its own database with the sample ticket, the public demo password, Waitress on 127.0.0.1:8765 |
| `build_demo.py` | Builds the portable demo ZIP with Python's embeddable package, and checks it for local data and credentials |
| `portable_demo/` | The demo's `Start Ticket Copilot Demo.cmd` and the reviewer's `README.txt`, copied into the ZIP |
| `test_demo_launcher.py` | Tests for the demo's sample ticket, separate database, restart, and the build's safety check |
| `.gitattributes` | Keeps Windows line endings in the `.cmd` file, which `cmd.exe` needs |
