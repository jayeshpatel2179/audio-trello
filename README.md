# Script → Trello bot (custom code version of the n8n flow)

## What it does
1. **Send a link** (YouTube / Loom / Instagram) to the Telegram bot.
   - YouTube: subtitles from DownSub (English, else Hindi)
   - Loom / Instagram: video → Deepgram transcript (Hindi)
   - Text is added to the draft Google Doc, GPT-4o writes a title,
     `n8n_youtube_bot` row 2 is set to `DRAFT`, a row is added to `Average Editing Speed`.
2. **Edit the Google Doc**, then send `go <client> <priority>`, e.g. `go pedram high`.
   - Reads the edited script, GPT-4o writes a title
   - Creates a Trello card `G<id>_<title>` in the client's list (by priority for pedram)
     with the priority label, and attaches the old + new script as .txt files
   - **No audio, no video.**
3. **`abort`** sets the status to `ABORTED`; `go` is then blocked until the sheet status is changed.

## Settings: `config.json`
Copy `config.example.json` to `config.json` and fill in all keys, Google file IDs
and clients (Trello list/label IDs). Set `"use_google": false` to test with local
files in `data/` instead of Google.
`config.json` and `service_account.json` contain secrets and are git-ignored —
never commit them.

### Or use environment variables (servers, e.g. Railway)
Every setting can also be an environment variable with the upper-case name
(`TELEGRAM_BOT_TOKEN`, `TRELLO_TOKEN`, ...), or a `.env` file next to `bot.py`.
Priority: environment > `.env` > `config.json`. On a server use:
- `CLIENTS` = the clients JSON on one line
- `GOOGLE_SERVICE_ACCOUNT_JSON` = the whole service-account key JSON on one line
- `ALLOWED_CHAT_IDS` = comma-separated chat IDs

## Setup
```
cd custom-bot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
Google: create a service account in Google Cloud, enable the Docs + Sheets APIs,
download its JSON key as `service_account.json` here, and share the Doc and both
Sheets with the service account email as Editor.

Stop the n8n workflow before running this (only one program can read the
same Telegram bot at a time), then:
```
python bot.py
```
