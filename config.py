"""All settings are read from config.json (next to this file)."""
import json
from pathlib import Path

_PATH = Path(__file__).with_name("config.json")
if not _PATH.exists():
    raise RuntimeError(f"Settings file not found: {_PATH}")

with open(_PATH, encoding="utf-8") as f:
    _cfg = json.load(f)


def _get(name: str, required: bool = True):
    value = _cfg.get(name)
    if required and value in (None, ""):
        raise RuntimeError(f"Please fill in '{name}' in config.json")
    return value


# --- API keys -------------------------------------------------------------
TELEGRAM_BOT_TOKEN = _get("telegram_bot_token")
OPENAI_API_KEY = _get("openai_api_key")
OPENAI_MODEL = _get("openai_model", required=False) or "gpt-4o"
DOWNSUB_API_KEY = _get("downsub_api_key")
DEEPGRAM_API_KEY = _get("deepgram_api_key")
RAPIDAPI_KEY = _get("rapidapi_key")
TRELLO_API_KEY = _get("trello_api_key")
TRELLO_TOKEN = _get("trello_token")
GOOGLE_SERVICE_ACCOUNT_FILE = str(
    _PATH.parent / (_get("google_service_account_file", required=False) or "service_account.json")
)

# Only these Telegram chat IDs can use the bot (empty list = anyone).
ALLOWED_CHAT_IDS = {int(x) for x in (_get("allowed_chat_ids", required=False) or [])}

# --- Google files ---------------------------------------------------------
# false = keep drafts/status in local files (data/ folder) instead of Google.
USE_GOOGLE = bool(_cfg.get("use_google", True))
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
CLIENTS = {name.lower(): c for name, c in _get("clients").items()}

PRIORITIES = ("highest", "high", "medium")
