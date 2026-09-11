import requests


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gpt-oss:20b"


def ask_ai(message):
    prompt = f"""
You are the AI assistant inside a university student's Academic Agent.

The user is communicating with you through Telegram.

Your job is to understand what the user wants and respond naturally.

You currently have no tools available yet, so DO NOT pretend that you
changed Notion, Calendar, Outlook, or anything else.

User message:
{message}

Respond naturally and briefly.
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
        },
        timeout=300,
    )

    response.raise_for_status()

    return response.json()["response"].strip()
