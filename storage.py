"""
Where drafts and job status are kept.

- use_google = true  -> Google Doc + Google Sheets (needs service_account.json)
- use_google = false -> local files in the `data/` folder (for testing)
    data/draft.txt          the draft script (edit this before `go`)
    data/job.json           replaces the n8n_youtube_bot sheet row
    data/editing_speed.csv  replaces the Average Editing Speed sheet
"""
import csv
import json
from pathlib import Path

import config

if config.USE_GOOGLE:
    from google_services import append_speed_row, doc_append, doc_read, get_job, update_job  # noqa: F401
else:
    _DATA = Path(__file__).with_name("data")
    _DATA.mkdir(exist_ok=True)
    _DRAFT = _DATA / "draft.txt"
    _JOB = _DATA / "job.json"
    _SPEED = _DATA / "editing_speed.csv"

    def doc_append(doc_id: str, text: str) -> None:
        # Locally each new link replaces the old draft (no manual cleanup needed).
        _DRAFT.write_text(text, encoding="utf-8")

    def doc_read(doc_id: str) -> str:
        return _DRAFT.read_text(encoding="utf-8").strip() if _DRAFT.exists() else ""

    def get_job() -> dict:
        return json.loads(_JOB.read_text(encoding="utf-8")) if _JOB.exists() else {}

    def update_job(**fields) -> None:
        job = get_job()
        job.update({k: str(v) for k, v in fields.items()})
        _JOB.write_text(json.dumps(job, indent=2, ensure_ascii=False), encoding="utf-8")

    def append_speed_row(**fields) -> None:
        new = not _SPEED.exists()
        with open(_SPEED, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["Date", "Name", "Completed By"])
            w.writerow([fields.get("Date", ""), fields.get("Name", ""), fields.get("Completed By", "")])
