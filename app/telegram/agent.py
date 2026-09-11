import json
import requests

from app.telegram.tools import (
    get_supports,
    get_tds,
    get_tasks,
    get_exams,
    get_emails,
)

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gpt-oss:20b"

SYSTEM_PROMPT = """
You are the action-only AI agent for a university student's Academic Agent.

RULES:
- Do ONLY what the user explicitly asks.
- Never give unsolicited suggestions.
- Never offer extra help.
- Never solve exercises or academic problems.
- Never invent important information.
- Never ask the user for a Notion page ID.
- Use the provided database items to resolve names to IDs.
- If a requested item cannot be uniquely identified, ask the user to clarify.
- No calendar functionality exists in V1.
- Return ONLY valid JSON.

Available actions:
- list_supports
- update_support
- list_tds
- create_td
- update_td
- list_tasks
- create_task
- update_task
- delete_task
- list_exams
- create_exam
- update_exam
- list_emails
- none

For update_support, parameters MUST contain both page_id and seen.
seen MUST be true for seen and false for unseen.

For update actions, parameters must contain the resolved page_id.

JSON format:
{
  "action": "ACTION_NAME",
  "parameters": {},
  "response": "short response"
}
"""


def decide(message):
    context = {
        "supports": get_supports(),
        "tds": get_tds(),
        "tasks": get_tasks(),
        "exams": get_exams(),
        "emails": get_emails(),
    }

    prompt = f"""
{SYSTEM_PROMPT}

Available Notion data:
{json.dumps(context, ensure_ascii=False)}

User message:
{message}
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

    return json.loads(response.json()["response"].strip())


def handle_message(message):
    decision = decide(message)

    if decision["action"] == "none":
        return decision["response"]

    from app.telegram.executor import execute

    result = execute(
        decision["action"],
        decision["parameters"],
    )

    if decision["action"] == "list_supports":
        if not result:
            return "You have no supports."

        lines = ["📚 Your supports:"]
        for support in result:
            lines.append(f"• {support['name']}")

        return "\n".join(lines)

    return decision["response"]
