"""
Telegram bot: video link -> draft script in Google Doc -> `go <client> <priority>` -> Trello card.
No audio, no video rendering.

Run:  python bot.py
"""
import asyncio
import logging
from datetime import date

from telegram import Update
from telegram.ext import Application, ContextTypes, MessageHandler, filters

import ai
import config
import storage as g
import sources
import trello

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
log = logging.getLogger("bot")

HELP = (
    "Send me one of these:\n"
    "• A YouTube, Loom or Instagram link → I make a draft script in Google Docs\n"
    "• go <client> <priority> → I create the Trello card\n"
    f"   clients: {', '.join(config.CLIENTS)}\n"
    "   priority: medium, high or highest\n"
    "   example: go pedram high\n"
    "• abort → cancel the current draft"
)

ABORT_MSG = (
    "PROCESS ABORTED ❌\n\n"
    "This draft has been terminated and will not be produced.\n\n"
    "🚨 MANDATORY ACTION REQUIRED\n"
    "The document must be cleaned immediately. Here is the link of Doc - \n"
    f"{config.CLEANUP_DOC_LINK}\n\n"
    "The program is blocked and will not run until the document is cleared at this step."
)


# ---------------------------------------------------------------------------
# Flow 1: link -> draft
# ---------------------------------------------------------------------------
def make_draft(link: str, kind: str) -> str:
    if kind == "youtube":
        title, script = sources.youtube_text(link)
    elif kind == "loom":
        script = sources.loom_text(link)
        title = ai.make_title(script)
    else:  # instagram
        script = sources.instagram_text(link)
        title = ai.make_title(script)

    g.doc_append(config.DRAFT_DOC_ID, script)

    job = g.get_job()
    last_id = int(job.get("Last_ID") or 0) + 1
    g.update_job(
        Last_Doc_ID=config.DRAFT_DOC_ID,
        Last_Title=title,
        Status="DRAFT",
        youtube_link=link,
        Last_ID=last_id,
        script=script,
    )
    g.append_speed_row(Date=date.today().isoformat(), Name=title)

    where = (
        f"I uploaded your script to Google Docs ✅\n{config.DRAFT_DOC_LINK}"
        if config.USE_GOOGLE
        else "Saved locally (test mode) in custom-bot/data/draft.txt\n\n"
        f"Preview: {script[:300]}{'...' if len(script) > 300 else ''}"
    )
    return (
        f"✅ Draft Ready! {where}\n"
        f"📝 Title: {title}\n\n"
        "📌 Please review + edit it. When done, reply:\n"
        "go <client> <priority>   (e.g. go pedram high)\n\n"
        "Check the spelling before proceed ✔️✔️"
    )


# ---------------------------------------------------------------------------
# Flow 2: go <client> <priority> -> Trello card (no audio)
# ---------------------------------------------------------------------------
def parse_go(text: str) -> tuple[str | None, str]:
    words = text.lower().split()
    client = next((w for w in words if w in config.CLIENTS), None)
    priority = next((p for p in config.PRIORITIES if p in words), "")
    return client, priority


def make_card(text: str) -> str:
    client, priority = parse_go(text)
    if not client:
        return f"❓ Which client? Use one of: {', '.join(config.CLIENTS)}\nExample: go pedram high"

    settings = config.CLIENTS[client]
    lists = settings["lists"]
    list_id = lists.get(priority) or lists.get("default")
    if not list_id:
        return f"❓ {client} needs a priority: medium, high or highest.\nExample: go {client} high"

    job = g.get_job()
    if (job.get("Status") or "").upper() == "ABORTED":
        return ABORT_MSG

    g.update_job(Status="PRODUCING")

    g_id = f"G{(int(job.get('Last_ID') or 0) or 70) + 1}"
    new_script = g.doc_read(job.get("Last_Doc_ID") or config.DRAFT_DOC_ID)
    if not new_script:
        raise ValueError("The Google Doc is empty, nothing to put on the card.")
    old_script = job.get("script") or "No old script found"
    title = ai.make_title(new_script)

    label = settings["labels"].get(priority)
    card = trello.create_card(
        list_id=list_id,
        name=f"{g_id}_{title}",
        desc=f"Reference- {job.get('youtube_link', '')}",
        label_ids=[label] if label else [],
    )
    trello.attach_text(card["id"], "Old_Script_Original.txt", old_script)
    trello.attach_text(card["id"], "New_Script_Final.txt", new_script)

    return (
        "✅ Card created!\n"
        f"Client: {client}   Priority: {priority or '-'}\n"
        f"Card: {g_id}_{title}\n"
        f"{card.get('shortUrl') or card.get('url', '')}"
    )


def do_abort() -> str:
    g.update_job(Status="ABORTED")
    return ABORT_MSG


# ---------------------------------------------------------------------------
# Telegram routing
# ---------------------------------------------------------------------------
async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    if not msg or not msg.text:
        return
    if config.ALLOWED_CHAT_IDS and msg.chat_id not in config.ALLOWED_CHAT_IDS:
        return

    text = msg.text.strip()
    first = text.lower().split()[0]
    log.info("Received from chat %s: %r (route: %s)", msg.chat_id, text[:200],
             sources.link_type(text) or first)

    try:
        kind = sources.link_type(text)
        if kind:
            await msg.reply_text(f"{kind.capitalize()} script received! Extracting text and writing the draft now...")
            reply = await asyncio.to_thread(make_draft, text, kind)
        elif first in ("go", "golive"):
            await msg.reply_text("🎙️ Go started! Fetching your latest script and creating the card... ✅")
            reply = await asyncio.to_thread(make_card, text)
        elif first == "abort":
            reply = await asyncio.to_thread(do_abort)
        else:
            reply = HELP
    except Exception as exc:  # report every failure back to Telegram
        log.exception("Failed handling: %s", text)
        reply = f"❌ Something went wrong: {exc}"

    await msg.reply_text(reply, disable_web_page_preview=True)


def main() -> None:
    app = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT, on_message))
    log.info("Bot started. Waiting for Telegram messages...")
    app.run_polling()


if __name__ == "__main__":
    main()
