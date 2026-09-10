import json
import requests


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gpt-oss:20b"

CATEGORIES = [
    "Support de cours",
    "TD",
    "TP",
    "Information scolaire",
    "Attestation",
    "Examen / contrôle",
    "Emploi du temps",
    "Administration",
    "Other",
]


def classify_email(subject, body):
    prompt = f"""
You are an email classifier for a university student.

Classify this email into EXACTLY ONE of these categories:

{json.dumps(CATEGORIES, ensure_ascii=False)}

Email subject:
{subject}

Email body:
{body}

Return ONLY valid JSON:
{{"category": "CATEGORY"}}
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

    text = response.json()["response"].strip()
    result = json.loads(text)

    category = result.get("category", "").strip()

    for valid_category in CATEGORIES:
        if category.lower() == valid_category.lower():
            return valid_category

    return "Other"
