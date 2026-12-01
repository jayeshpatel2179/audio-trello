"""
Settings come from (highest priority first):
  1. environment variables (e.g. set on Railway / a server)
  2. a .env file next to this file (KEY=value lines)
  3. config.json next to this file
"""
import json
import os
from pathlib import Path

_DIR = Path(__file__).parent

# --- 2. load .env (no extra library needed) --------------------------------
_ENV_FILE = _DIR / ".env"
if _ENV_FILE.exists():
    for line in _ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        os.environ.setdefault(key.strip(), value)

# --- 3. load config.json (optional) ----------------------------------------
_JSON = _DIR / "config.json"
_cfg = json.loads(_JSON.read_text(encoding="utf-8")) if _JSON.exists() else {}


def _get(name: str, required: bool = True):
    """Env var NAME (upper-case) wins over config.json 'name'."""
    value = os.environ.get(name.upper())
    if value is None:
        value = _cfg.get(name)
    if required and value in (None, ""):
        raise RuntimeError(f"Missing setting '{name}' (env {name.upper()} or config.json)")
    return value


def _bool(value) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on")


# --- API keys -------------------------------------------------------------
TELEGRAM_BOT_TOKEN = _get("telegram_bot_token")
OPENAI_API_KEY = _get("openai_api_key")
OPENAI_MODEL = _get("openai_model", required=False) or "gpt-4o"
DOWNSUB_API_KEY = _get("downsub_api_key")
DEEPGRAM_API_KEY = _get("deepgram_api_key")
RAPIDAPI_KEY = _get("rapidapi_key")
TRELLO_API_KEY = _get("trello_api_key")
TRELLO_TOKEN = _get("trello_token")

# Google login: either the JSON text itself (GOOGLE_SERVICE_ACCOUNT_JSON, handy on servers)
# or a path to the key file.
GOOGLE_SERVICE_ACCOUNT_JSON = _get("google_service_account_json", required=False) or ""
GOOGLE_SERVICE_ACCOUNT_FILE = str(
    _DIR / (_get("google_service_account_file", required=False) or "service_account.json")
)

# Only these Telegram chat IDs can use the bot (empty = anyone).
_chats = _get("allowed_chat_ids", required=False) or []
if isinstance(_chats, str):
    _chats = [x for x in _chats.split(",") if x.strip()]
ALLOWED_CHAT_IDS = {int(x) for x in _chats}

# --- Google files ---------------------------------------------------------
# false = keep drafts/status in local files (data/ folder) instead of Google.
_use_google = _get("use_google", required=False)
USE_GOOGLE = True if _use_google in (None, "") else _bool(_use_google)
DRAFT_DOC_ID = _get("draft_doc_id")
BOT_SHEET_ID = _get("bot_sheet_id")  # n8n_youtube_bot
BOT_SHEET_TAB = _get("bot_sheet_tab", required=False) or "Sheet1"
BOT_SHEET_ROW = int(_get("bot_sheet_row", required=False) or 2)  # the "current job" row
SPEED_SHEET_ID = _get("speed_sheet_id")  # Average Editing Speed
SPEED_SHEET_TAB = _get("speed_sheet_tab", required=False) or "Sheet1"

# Links shown in Telegram messages
DRAFT_DOC_LINK = _get("draft_doc_link", required=False) or ""
CLEANUP_DOC_LINK = _get("cleanup_doc_link", required=False) or ""

# --- Trello clients -------------------------------------------------------
# Each client: "lists" = list ID per priority (or "default"), "labels" = label ID per priority.
# As an env var, CLIENTS is the same JSON on one line.
_clients = _get("clients")
if isinstance(_clients, str):
    _clients = json.loads(_clients)
CLIENTS = {name.lower(): c for name, c in _clients.items()}

PRIORITIES = ("highest", "high", "medium")
