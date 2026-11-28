AI Support Ticket Copilot - portable Windows demo
=================================================

Nothing to install: this folder has its own Python. It needs 64-bit Windows 10 or 11.

1. Extract the whole ZIP (right-click it, then Extract All).
2. In the extracted folder, double-click "Start Ticket Copilot Demo.cmd".
   If Windows warns about a file from the internet, choose Run (or More info, then Run anyway).
3. Your browser opens http://127.0.0.1:8765. Sign in with the demo password: copilot-demo
4. The inbox has one sample ticket, "[SAMPLE] Refund for a double charge", with a saved
   draft reply (Category: Billing) and a Priority review flag. Edit the reply if you like,
   then click Approve reply. Nothing is sent to anyone: the reply is only saved in the demo.

Leave the black window open while you use the demo. Close it to stop the demo.
Your tickets and approvals are kept in the demo-data folder, so they're still there the next
time you start the demo. To start over with only the sample ticket, stop the demo and delete
the demo-data folder.

The demo only listens on this computer (127.0.0.1): nobody else on the network can open it.

Optional: live Gemini drafts and n8n priority checks
----------------------------------------------------
Generate draft and Check priority need your own services. Without them those buttons show a
message, and everything else works. To use them, open PowerShell in this folder and run:

    $env:GEMINI_API_KEY = "your Gemini API key"
    $env:N8N_TRIAGE_WEBHOOK_URL = "your n8n workflow's Production webhook URL"
    & ".\Start Ticket Copilot Demo.cmd"

Set either one or both. They're only kept in that PowerShell window, never saved to a file.
The n8n workflow to import is app\workflows\Support Ticket Triage.json

The code is in the app folder, and app\README.md explains how it works.
