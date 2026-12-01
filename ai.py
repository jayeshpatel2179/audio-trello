"""GPT title generation (same prompt as the n8n flow)."""
from openai import OpenAI

import config

_client = OpenAI(api_key=config.OPENAI_API_KEY)

_PROMPT = (
    "You are an expert at naming titles from scripts, with 10+ years experience.\n\n"
    "Read the script and give one title of 5-7 words. Give only the title, nothing else.\n\n"
    "Script - {script}"
)


def make_title(script: str) -> str:
    resp = _client.chat.completions.create(
        model=config.OPENAI_MODEL,
        messages=[{"role": "user", "content": _PROMPT.format(script=script)}],
    )
    return (resp.choices[0].message.content or "").strip().strip('"').strip()
