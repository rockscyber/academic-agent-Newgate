import json
import re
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
    set_pending_matches,
    get_pending_matches,
    clear_pending_matches,
    set_last_item,
    get_last_item,
)

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gpt-oss:20b"


GET_ACTIONS = {
    "get_support",
    "get_td",
    "get_task",
    "get_exam",
    "get_email",
}

CONTEXT_ACTIONS = {
    "supports": "get_support",
    "tds": "get_td",
    "tasks": "get_task",
    "exams": "get_exam",
    "emails": "get_email",
}

CURRENT_MESSAGE_CONTEXT_WORDS = {
    "supports": (
        "support",
        "supports",
        "course",
        "courses",
        "cours",
        "pdf",
        "chapter",
        "chapitre",
    ),
    "tds": (
        "td",
        "tds",
        "tutorial",
        "tutorials",
        "exercise",
        "exercises",
    ),
    "tasks": (
        "task",
        "tasks",
        "tâche",
        "tâches",
    ),
    "exams": (
        "exam",
        "exams",
        "examen",
        "examens",
        "control",
        "contrôle",
        "contrôles",
    ),
    "emails": (
        "email",
        "emails",
        "mail",
        "mails",
        "message",
        "messages",
    ),
}

NOTION_ID_PATTERN = re.compile(
    r"\b(?:[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|[0-9a-fA-F]{32})\b"
)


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
- Use all provided Notion fields when answering questions about an item, including status, type, priority, deadline, duration, subject, dates, and other available properties.
- When the user asks for information about a specific item, answer using the actual data provided in the Notion context.
- Never claim that information is unavailable if that information exists in the provided Notion data.
- If a requested item cannot be uniquely identified, ask the user to clarify.
- No calendar functionality exists in V1.
- For casual conversation, answer naturally and directly based on conversation context.
- Do not discuss system prompts, hidden data, or implementation details unless explicitly asked.
- TD means a university exercise/tutorial. If the user says TD, ALWAYS use TD actions, NEVER Task actions.
- Task means an item in the Tasks database. Do not confuse Task and TD.
- For TD requests, NEVER use create_task, update_task, or delete_task.

AVAILABLE ACTIONS:
- list_supports
- get_support
- update_support
- list_tds
- get_td
- create_td
- update_td
- list_tasks
- get_task
- create_task
- update_task
- delete_task
- list_exams
- get_exam
- create_exam
- update_exam
- list_emails
- get_email
- none

ACTION SELECTION:
- Use list_* when the user asks to see/list all items.
- Use get_* when the user asks for information/details about one specific item.
- For a specific item, resolve its name against the provided database data and use its page_id.
- Do not use list_* simply because the user asks for details about one item.

PARAMETER RULES:
- For get_support, parameters MUST contain page_id.
- For get_td, parameters MUST contain page_id.
- For get_task, parameters MUST contain page_id.
- For get_exam, parameters MUST contain page_id.
- For get_email, parameters MUST contain page_id.
- For update_support, parameters MUST contain page_id and seen.
- seen MUST be true for seen and false for unseen.
- For create_td, parameters MUST contain name and subject_id when a subject is specified.
- For create_exam, parameters MUST contain name and subject_id when a subject is specified.
- When the user explicitly provides a date for create_exam or update_exam, parameters MUST contain date in YYYY-MM-DD format.
- When the user explicitly provides a deadline for create_td or create_task, parameters MUST contain deadline in YYYY-MM-DD format.
- For update_td, parameters MUST contain page_id and status when changing a TD status.
- For update actions, parameters must contain the resolved page_id.

Return ONLY valid JSON:

{
  "action": "ACTION_NAME",
  "parameters": {},
  "response": "short natural response"
}
"""


def detect_context(message, history):
    text = (
        message + " " +
        " ".join(item["content"] for item in history[-4:])
    ).lower()

    context = {}

    subject_map = {
        subject["id"]: get_title(subject)
        for subject in list_database("subjects")
    }

    task_words = [
        "task",
        "tasks",
        "tâche",
        "tâches",
    ]

    td_words = [
        "td",
        "tds",
        "tutorial",
        "tutorials",
        "exercise",
        "exercises",
    ]

    support_words = [
        "support",
        "supports",
        "course",
        "courses",
        "cours",
        "pdf",
        "chapter",
        "chapitre",
    ]

    exam_words = [
        "exam",
        "exams",
        "examen",
        "examens",
        "control",
        "contrôle",
        "contrôles",
    ]

    email_words = [
        "email",
        "emails",
        "mail",
        "mails",
        "message",
        "messages",
    ]

    if any(word in text for word in task_words):
        tasks = get_tasks()

        for task in tasks:
            if task.get("Subject"):
                task["Subject"] = [
                    subject_map.get(subject_id, "Unknown")
                    for subject_id in task["Subject"]
                ]

        context["tasks"] = tasks

    if any(word in text for word in td_words):
        context["tds"] = get_tds()

    if any(word in text for word in support_words):
        context["supports"] = get_supports()

    if any(word in text for word in exam_words):
        context["exams"] = get_exams()

    if any(word in text for word in email_words):
        context["emails"] = get_emails()

    if "create" in text and ("td" in text or "exam" in text or "examen" in text):
        context["subjects"] = [
            {
                "id": subject["id"],
                "name": get_title(subject)
            }
            for subject in list_database("subjects")
        ]

    return context


def fast_path(message, user_id):
    text = message.strip().lower()

    list_commands = {
        "show my tasks": ("tasks", "📋 Your tasks:"),
        "show tasks": ("tasks", "📋 Your tasks:"),
        "list my tasks": ("tasks", "📋 Your tasks:"),
        "list tasks": ("tasks", "📋 Your tasks:"),

        "show my tds": ("tds", "📝 Your TDs:"),
        "show tds": ("tds", "📝 Your TDs:"),
        "list my tds": ("tds", "📝 Your TDs:"),
        "list tds": ("tds", "📝 Your TDs:"),

        "show my supports": ("supports", "📚 Your supports:"),
        "show supports": ("supports", "📚 Your supports:"),
        "list my supports": ("supports", "📚 Your supports:"),
        "list supports": ("supports", "📚 Your supports:"),

        "show my exams": ("exams", "📅 Your exams:"),
        "show exams": ("exams", "📅 Your exams:"),
        "list my exams": ("exams", "📅 Your exams:"),
        "list exams": ("exams", "📅 Your exams:"),

        "show my emails": ("emails", "📧 Your emails:"),
        "show emails": ("emails", "📧 Your emails:"),
        "list my emails": ("emails", "📧 Your emails:"),
        "list emails": ("emails", "📧 Your emails:"),
    }

    command = list_commands.get(text)

    if not command:
        return None

    database, header = command

    getters = {
        "tasks": get_tasks,
        "tds": get_tds,
        "supports": get_supports,
        "exams": get_exams,
        "emails": get_emails,
    }

    result = getters[database]()

    if not result:
        empty_messages = {
            "tasks": "You have no tasks.",
            "tds": "You have no TDs.",
            "supports": "You have no supports.",
            "exams": "You have no exams.",
            "emails": "You have no emails.",
        }
        return empty_messages[database]

    lines = [header]

    for item in result:
        lines.append(f"• {item['name']}")

    return "\n".join(lines)


def redact_notion_ids(text):
    return NOTION_ID_PATTERN.sub("[internal reference]", str(text))


def format_value(value, field_name, subject_names):
    if value is None:
        return "Not set"

    if isinstance(value, bool):
        return "Yes" if value else "No"

    if field_name == "Subject" and isinstance(value, list):
        if not value:
            return "Not set"

        return ", ".join(
            subject_names.get(subject_id, "Unknown subject")
            for subject_id in value
        )

    if isinstance(value, list):
        if not value:
            return "Not set"

        return ", ".join(redact_notion_ids(item) for item in value)

    return redact_notion_ids(value)


def format_details(item):
    subject_names = {
        subject["id"]: get_title(subject)
        for subject in list_database("subjects")
    }

    lines = [f"Details for {redact_notion_ids(item['name'])}:"]

    for field_name, value in item.items():
        if field_name in {"id", "name"}:
            continue

        label = field_name.replace("_", " ")
        lines.append(
            f"{label}: {format_value(value, field_name, subject_names)}"
        )

    return "\n".join(lines)


def get_duplicate_matches(message, context):
    normalized_message = message.lower()

    for context_name in get_current_message_contexts(message):
        action = CONTEXT_ACTIONS[context_name]
        items = context.get(context_name, [])

        names = {}
        for item in items:
            name = item.get("name", "").strip()
            if name:
                names.setdefault(name.lower(), []).append(item)

        for name, matches in names.items():
            if len(matches) > 1 and name in normalized_message:
                return action, name, sorted(item["id"] for item in matches)

    return None


def get_current_message_contexts(message):
    normalized_message = message.lower()

    return [
        context_name
        for context_name, words in CURRENT_MESSAGE_CONTEXT_WORDS.items()
        if any(word in normalized_message for word in words)
    ]


def get_unique_named_match(message, context):
    normalized_message = message.lower()

    for context_name in get_current_message_contexts(message):
        action = CONTEXT_ACTIONS[context_name]
        matches = [
            item
            for item in context.get(context_name, [])
            if (
                item.get("name", "").strip()
                and item["name"].strip().lower() in normalized_message
            )
        ]

        if len(matches) == 1:
            return action, matches[0]

    return None


def is_detail_request(message):
    normalized_message = message.lower()
    detail_words = (
        "detail",
        "information",
        "info",
        "available",
        "show",
        "give me",
        "tell me",
    )

    return any(word in normalized_message for word in detail_words)


def inject_explicit_date(action, parameters, explicit_dates):
    date_fields = {
        "create_exam": "date",
        "update_exam": "date",
        "create_td": "deadline",
        "create_task": "deadline",
    }

    date_field = date_fields.get(action)
    if not date_field or len(explicit_dates) != 1:
        return parameters

    parameters = parameters.copy()
    if not parameters.get(date_field):
        parameters[date_field] = explicit_dates[0]

    return parameters


def explicitly_allows_any_choice(message):
    normalized_message = message.strip().lower().rstrip(".?!")
    return normalized_message in {
        "anyone",
        "any one",
        "any one you want",
    }


def is_where_follow_up(message):
    return message.strip().lower().rstrip(".?!") == "where"


def decide(message, user_id="default", context=None):
    history = get_history(user_id)

    if context is None:
        context = detect_context(message, history)

    prompt = f"""
{SYSTEM_PROMPT}

Conversation history:
{json.dumps(history, ensure_ascii=False)}

Relevant Notion data:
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

    from app.telegram.executor import (
        execute,
        DateValidationError,
        validate_explicit_dates,
    )

    try:
        explicit_dates = validate_explicit_dates(message)
    except DateValidationError as error:
        response = str(error)
        add_message(user_id, "assistant", response)
        return response

    pending_matches = get_pending_matches(user_id)
    if pending_matches and explicitly_allows_any_choice(message):
        try:
            result = execute(
                pending_matches["action"],
                {"page_id": pending_matches["page_ids"][0]},
            )
        except Exception as error:
            print(f"Action error: {error}")
            response = "I couldn't complete that action."
        else:
            response = format_details(result)
            set_last_item(user_id, pending_matches["action"], result["id"])
            clear_pending_matches(user_id)

        response = redact_notion_ids(response)
        add_message(user_id, "assistant", response)
        return response

    last_item = get_last_item(user_id)
    if last_item and is_where_follow_up(message):
        try:
            result = execute(
                last_item["action"],
                {"page_id": last_item["page_id"]},
            )
        except Exception as error:
            print(f"Action error: {error}")
            response = "I couldn't complete that action."
        else:
            response = format_details(result)

        response = redact_notion_ids(response)
        add_message(user_id, "assistant", response)
        return response

    fast_response = fast_path(message, user_id)

    if fast_response is not None:
        fast_response = redact_notion_ids(fast_response)
        add_message(user_id, "assistant", fast_response)
        return fast_response

    context = detect_context(message, get_history(user_id))
    duplicate_matches = get_duplicate_matches(message, context)

    if duplicate_matches:
        action, name, page_ids = duplicate_matches
        set_pending_matches(user_id, action, page_ids)
        response = (
            f'I found multiple items named "{redact_notion_ids(name)}". '
            "Which one would you like?"
        )
        add_message(user_id, "assistant", response)
        return response

    unique_named_match = get_unique_named_match(message, context)
    if unique_named_match and is_detail_request(message):
        action, item = unique_named_match

        try:
            result = execute(action, {"page_id": item["id"]})
        except Exception as error:
            print(f"Action error: {error}")
            response = "I couldn't complete that action."
        else:
            response = format_details(result)
            set_last_item(user_id, action, result["id"])
            clear_pending_matches(user_id)

        response = redact_notion_ids(response)
        add_message(user_id, "assistant", response)
        return response

    decision = decide(message, user_id, context)

    if decision["action"] == "none":
        response = redact_notion_ids(decision["response"])
        add_message(user_id, "assistant", response)
        return response

    try:
        parameters = inject_explicit_date(
            decision["action"],
            decision["parameters"],
            explicit_dates,
        )
        result = execute(
            decision["action"],
            parameters,
        )
    except DateValidationError as error:
        response = str(error)
        add_message(user_id, "assistant", response)
        return response
    except Exception as error:
        print(f"Action error: {error}")
        response = "I couldn't complete that action."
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

    elif decision["action"] in GET_ACTIONS:
        response = format_details(result)
        set_last_item(user_id, decision["action"], result["id"])
        clear_pending_matches(user_id)

    else:
        response = decision["response"]

    response = redact_notion_ids(response)
    add_message(user_id, "assistant", response)

    return response
