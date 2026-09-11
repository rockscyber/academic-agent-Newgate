from collections import defaultdict

conversation_history = defaultdict(list)

MAX_MESSAGES = 10


def get_history(user_id):
    return conversation_history[user_id]


def add_message(user_id, role, content):
    conversation_history[user_id].append({
        "role": role,
        "content": content,
    })

    conversation_history[user_id] = conversation_history[user_id][-MAX_MESSAGES:]
