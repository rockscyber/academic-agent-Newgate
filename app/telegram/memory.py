from collections import defaultdict

conversation_history = defaultdict(list)
conversation_state = defaultdict(dict)

MAX_MESSAGES = 10


def get_history(user_id):
    return conversation_history[user_id]


def add_message(user_id, role, content):
    conversation_history[user_id].append({
        "role": role,
        "content": content,
    })

    conversation_history[user_id] = conversation_history[user_id][-MAX_MESSAGES:]


def set_pending_matches(user_id, action, page_ids):
    conversation_state[user_id]["pending_matches"] = {
        "action": action,
        "page_ids": list(page_ids),
    }


def get_pending_matches(user_id):
    return conversation_state[user_id].get("pending_matches")


def clear_pending_matches(user_id):
    conversation_state[user_id].pop("pending_matches", None)


def set_last_item(user_id, action, page_id):
    conversation_state[user_id]["last_item"] = {
        "action": action,
        "page_id": page_id,
    }


def get_last_item(user_id):
    return conversation_state[user_id].get("last_item")
