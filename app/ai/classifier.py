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


def classify_email(subject, body, attachment_names=None):
    attachment_names = attachment_names or []

    prompt = f"""
You are an email classifier for a university student.

Classify this email into EXACTLY ONE of these categories:

{json.dumps(CATEGORIES, ensure_ascii=False)}

Email subject:
{subject}

Email body:
{body}

Attachment filenames (metadata only):
{json.dumps(attachment_names, ensure_ascii=False)}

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



def extract_email_info(subject, body, category, attachment_names=None):
    attachment_names = attachment_names or []

    prompt = f"""
You extract structured academic information from a university email.

Category: {category}

Email subject:
{subject}

Email body:
{body}

Attachment filenames (metadata only):
{json.dumps(attachment_names, ensure_ascii=False)}

Extract only information explicitly present in the email.

Return ONLY valid JSON:
{{
  "subject": null,
  "deadline": null,
  "exam_date": null,
  "type": null
}}

Rules:
- subject = academic subject/course name mentioned in the email, otherwise null.
- deadline = assignment/TD/TP deadline in YYYY-MM-DD format, otherwise null.
- exam_date = exam/control date in YYYY-MM-DD format, otherwise null.
- type = one of: Course, Chapter, TD, TP, Exam, Control, Other, or null.
- Attachment filenames are evidence only. Use them only when they clearly support a value; otherwise return null.
- Never invent information.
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

    raw = response.json()["response"].strip()

    json_start = raw.find("{")
    json_end = raw.rfind("}")

    if json_start == -1 or json_end == -1 or json_end <= json_start:
        print("RAW EXTRACTION RESPONSE:")
        print(raw)
        raise ValueError("No valid JSON object found in extraction response")

    raw = raw[json_start:json_end + 1]

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        print("RAW EXTRACTION RESPONSE:")
        print(raw)
        raise

    return result
