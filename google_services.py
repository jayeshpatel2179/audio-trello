"""Google Docs + Google Sheets helpers (service-account login)."""
import json

from google.oauth2 import service_account
from googleapiclient.discovery import build

import config

_SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/spreadsheets",
]
if config.GOOGLE_SERVICE_ACCOUNT_JSON:
    _creds = service_account.Credentials.from_service_account_info(
        json.loads(config.GOOGLE_SERVICE_ACCOUNT_JSON), scopes=_SCOPES
    )
else:
    _creds = service_account.Credentials.from_service_account_file(
        config.GOOGLE_SERVICE_ACCOUNT_FILE, scopes=_SCOPES
    )

# Retries for dropped connections (e.g. BrokenPipeError) and Google 5xx/429 errors.
RETRIES = 3


def _docs():
    # A fresh client per call: a long-lived connection goes stale on servers
    # (Google closes idle sockets -> BrokenPipeError), and httplib2 clients are
    # not safe to share between the bot's worker threads.
    return build("docs", "v1", credentials=_creds, cache_discovery=False)


def _sheets():
    return build("sheets", "v4", credentials=_creds, cache_discovery=False).spreadsheets()


# --- Docs -----------------------------------------------------------------
def doc_append(doc_id: str, text: str) -> None:
    """Add text at the end of the document (same as n8n's 'insert')."""
    doc = _docs().documents().get(documentId=doc_id).execute(num_retries=RETRIES)
    end_index = doc["body"]["content"][-1]["endIndex"] - 1
    _docs().documents().batchUpdate(
        documentId=doc_id,
        body={"requests": [{"insertText": {"location": {"index": end_index}, "text": text}}]},
    ).execute(num_retries=RETRIES)


def doc_read(doc_id: str) -> str:
    doc = _docs().documents().get(documentId=doc_id).execute(num_retries=RETRIES)
    parts = []
    for block in doc["body"].get("content", []):
        for el in (block.get("paragraph") or {}).get("elements", []):
            parts.append((el.get("textRun") or {}).get("content", ""))
    return "".join(parts).strip()


# --- Sheets ---------------------------------------------------------------
def _headers(sheet_id: str, tab: str) -> list[str]:
    res = _sheets().values().get(spreadsheetId=sheet_id, range=f"'{tab}'!1:1").execute(num_retries=RETRIES)
    return (res.get("values") or [[]])[0]


def _col_letter(n: int) -> str:
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def get_job() -> dict:
    """Read the 'current job' row of n8n_youtube_bot as {column: value}."""
    headers = _headers(config.BOT_SHEET_ID, config.BOT_SHEET_TAB)
    row = config.BOT_SHEET_ROW
    res = _sheets().values().get(
        spreadsheetId=config.BOT_SHEET_ID, range=f"'{config.BOT_SHEET_TAB}'!{row}:{row}"
    ).execute(num_retries=RETRIES)
    values = (res.get("values") or [[]])[0]
    return {h: (values[i] if i < len(values) else "") for i, h in enumerate(headers)}


def update_job(**fields) -> None:
    """Write only the given columns of the 'current job' row."""
    headers = _headers(config.BOT_SHEET_ID, config.BOT_SHEET_TAB)
    data = []
    for name, value in fields.items():
        if name not in headers:
            raise KeyError(f"Column '{name}' not found in the bot sheet.")
        cell = f"'{config.BOT_SHEET_TAB}'!{_col_letter(headers.index(name))}{config.BOT_SHEET_ROW}"
        data.append({"range": cell, "values": [[str(value)]]})
    _sheets().values().batchUpdate(
        spreadsheetId=config.BOT_SHEET_ID,
        body={"valueInputOption": "RAW", "data": data},
    ).execute(num_retries=RETRIES)


def append_speed_row(**fields) -> None:
    """Add a row to 'Average Editing Speed', matching columns by header name."""
    headers = _headers(config.SPEED_SHEET_ID, config.SPEED_SHEET_TAB)
    row = [str(fields.get(h, "")) for h in headers]
    _sheets().values().append(
        spreadsheetId=config.SPEED_SHEET_ID,
        range=f"'{config.SPEED_SHEET_TAB}'!A1",
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={"values": [row]},
    ).execute(num_retries=RETRIES)
