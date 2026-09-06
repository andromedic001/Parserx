from __future__ import annotations

import json
import os
import tempfile

from parserx.paths import SYNC_STATE_FILE


def load_sync_state():
    if not SYNC_STATE_FILE.exists():
        return None

    try:
        with SYNC_STATE_FILE.open("r", encoding="utf-8") as file:
            state = json.load(file)
    except (OSError, json.JSONDecodeError):
        print("Could not read sync_state.json.")
        return None

    if not isinstance(state, dict) or not state.get("account_email") or not state.get("history_id"):
        return None

    return state


def save_sync_state(account_email: str, history_id: str) -> bool:
    state = {
        "account_email": account_email,
        "history_id": str(history_id),
    }

    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=SYNC_STATE_FILE.parent,
            prefix=".sync-", suffix=".tmp", delete=False,
        ) as file:
            temporary = file.name
            json.dump(state, file, indent=4, ensure_ascii=False)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, SYNC_STATE_FILE)
    except OSError as error:
        print(f"Could not save sync_state.json: {error}")
        return False
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
    return True
