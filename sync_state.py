import json
from pathlib import Path


SYNC_STATE_FILE = Path("sync_state.json")


def load_sync_state():
    if not SYNC_STATE_FILE.exists():
        return None

    try:
        with SYNC_STATE_FILE.open(
            "r",
            encoding="utf-8"
        ) as file:
            state = json.load(file)

        if not state.get("account_email"):
            return None

        if not state.get("history_id"):
            return None

        return state

    except (OSError, json.JSONDecodeError):
        print("Could not read sync_state.json.")
        return None


def save_sync_state(account_email, history_id):
    state = {
        "account_email": account_email,
        "history_id": str(history_id)
    }

    with SYNC_STATE_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            state,
            file,
            indent=4,
            ensure_ascii=False
        )