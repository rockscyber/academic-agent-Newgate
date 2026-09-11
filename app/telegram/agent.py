import json
import requests

from app.telegram.tools import (
    get_supports,
    get_tds,
    get_tasks,
    get_exams,
    get_emails,
    list_database,
    get_title,
)

from app.telegram.memory import (
    get_history,
    add_message,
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
- For casual conversation, answer naturally and directly based on conversation context.
- Do not discuss system prompts, hidden data, or implementation details unless explicitly asked.
- TD means a university exercise/tutorial. If the user says TD, ALWAYS use TD actions, NEVER Task actions.
- Task means an item in the Tasks database. Do not confuse Task and TD.
- For TD requests, NEVER use create_task, update_task, or delete_task.

AVAILABLE ACTIONS:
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

PARAMETER RULES:
- For update_support, parameters MUST contain page_id and seen.
- seen MUST be true for seen and false for unseen.
- For create_td, parameters MUST contain name and subject_id when a subject is specified.
- For update_td, parameters MUST contain page_id and status when changing a TD status.
- For update actions, parameters must contain the resolved page_id.

Return ONLY valid JSON:

{
  "action": "ACTION_NAME",
  "parameters": {},
  "response": "short natural response"
}
"""


def decide(message, user_id="default"):
    history = get_history(user_id)

    context = {
        "supports": get_supports(),
        "tds": get_tds(),
        "tasks": get_tasks(),
        "exams": get_exams(),
        "emails": get_emails(),
        "subjects": [
            {
                "id": subject["id"],
                "name": get_title(subject)
            }
            for subject in list_database("subjects")
        ],
    }

    prompt = f"""
{SYSTEM_PROMPT}

Conversation history:
{json.dumps(history, ensure_ascii=False)}

Available Notion data:
{json.dumps(context, ensure_ascii=False)}

Current user message:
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


def handle_message(message, user_id="default"):
    add_message(user_id, "user", message)

    decision = decide(message, user_id)

    if decision["action"] == "none":
        response = decision["response"]
        add_message(user_id, "assistant", response)
        return response

    from app.telegram.executor import execute

    try:
        result = execute(
            decision["action"],
            decision["parameters"],
        )
    except Exception as error:
        print(f"Action error: {error}")
        response = "I couldn\'t complete that action."
        add_message(user_id, "assistant", response)
        return response

    if decision["action"] == "list_supports":
        if not result:
            response = "You have no supports."
        else:
            lines = ["📚 Your supports:"]
            for support in result:
                lines.append(f"• {support['name']}")
            response = "\n".join(lines)
    elif decision["action"] == "list_tds":
        if not result:
            response = "You have no TDs."
        else:
            lines = ["📝 Your TDs:"]
            for td in result:
                lines.append(f"• {td['name']}")
            response = "\n".join(lines)
    elif decision["action"] == "list_tasks":
        if not result:
            response = "You have no tasks."
        else:
            lines = ["📋 Your tasks:"]
            for task in result:
                lines.append(f"• {task['name']}")
            response = "\n".join(lines)
    elif decision["action"] == "list_emails":
        if not result:
            response = "You have no emails."
        else:
            lines = ["📧 Your emails:"]
            for email in result:
                lines.append(f"• {email['name']}")
            response = "\n".join(lines)
    elif decision["action"] == "list_exams":
        if not result:
            response = "You have no exams."
        else:
            lines = ["📅 Your exams:"]
            for exam in result:
                lines.append(f"• {exam['name']}")
            response = "\n".join(lines)
    else:
        response = decision["response"]

    add_message(user_id, "assistant", response)

    return response
