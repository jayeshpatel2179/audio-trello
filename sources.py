"""Get the spoken text out of a YouTube, Loom or Instagram link."""
import re

import requests

import config

TIMEOUT = 120


def youtube_text(url: str) -> tuple[str, str]:
    """Return (title, subtitle text) using DownSub. English first, then Hindi."""
    resp = requests.post(
        "https://api.downsub.com/download",
        headers={"Authorization": f"Bearer {config.DOWNSUB_API_KEY}"},
        json={"url": url},
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json().get("data") or {}
    subtitles = data.get("subtitles") or []
    if not subtitles:
        raise ValueError("No subtitles found for this video.")

    lang = None
    for wanted in ("english", "hindi"):
        lang = next((s for s in subtitles if (s.get("language") or "").lower().startswith(wanted)), None)
        if lang:
            break
    if not lang:
        available = ", ".join(s.get("language") or "Unknown" for s in subtitles)
        raise ValueError(f"No English or Hindi subtitles. Available: {available}")

    fmt = None
    for wanted in ("txt", "text", "srt"):
        fmt = next((f for f in lang.get("formats") or [] if (f.get("format") or "").lower() == wanted), None)
        if fmt:
            break
    if not fmt:
        raise ValueError(f"No txt/srt subtitle file for {lang.get('language')}.")

    sub = requests.get(fmt["url"], timeout=TIMEOUT)
    sub.raise_for_status()
    sub.encoding = "utf-8"
    text = sub.text
    if fmt["format"].lower() == "srt":
        text = _srt_to_text(text)
    return data.get("title") or "", text.strip()


def _srt_to_text(srt: str) -> str:
    lines = []
    for line in srt.splitlines():
        line = line.strip()
        if not line or line.isdigit() or "-->" in line:
            continue
        lines.append(line)
    return " ".join(lines)


def loom_text(url: str) -> str:
    video_id = url.rstrip("/").split("/")[-1].split("?")[0]
    resp = requests.post(
        f"https://www.loom.com/api/campaigns/sessions/{video_id}/transcoded-url",
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    media_url = resp.json().get("url")
    if not media_url:
        raise ValueError("Loom did not return a download link (is the video public?).")
    return _deepgram(media_url)


def instagram_text(url: str) -> str:
    resp = requests.get(
        "https://instagram-reels-downloader-api.p.rapidapi.com/download",
        params={"url": url},
        headers={
            "x-rapidapi-host": "instagram-reels-downloader-api.p.rapidapi.com",
            "x-rapidapi-key": config.RAPIDAPI_KEY,
        },
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    medias = (resp.json().get("data") or {}).get("medias") or []
    if not medias:
        raise ValueError("Could not download this Instagram reel.")
    # n8n used medias[1] (the audio track); prefer an audio entry if one is labelled.
    media = next((m for m in medias if m.get("type") == "audio"), None)
    media = media or (medias[1] if len(medias) > 1 else medias[0])
    return _deepgram(media["url"])


def _deepgram(media_url: str) -> str:
    resp = requests.post(
        "https://api.deepgram.com/v1/listen",
        params={
            "model": "nova-2",
            "smart_format": "true",
            "punctuate": "true",
            "diarize": "true",
            "language": "hi",
        },
        headers={"Authorization": f"Token {config.DEEPGRAM_API_KEY}"},
        json={"url": media_url},
        timeout=600,
    )
    resp.raise_for_status()
    transcript = resp.json()["results"]["channels"][0]["alternatives"][0]["transcript"]
    if not transcript.strip():
        raise ValueError("Deepgram returned an empty transcript.")
    return transcript.strip()


def link_type(text: str) -> str | None:
    t = text.strip().lower()
    if "youtu" in t:
        return "youtube"
    if re.match(r"^https?://(www\.)?loom\.com/share/", t):
        return "loom"
    if re.match(r"^https?://(www\.)?instagram\.com/", t):
        return "instagram"
    return None
