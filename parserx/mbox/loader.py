from __future__ import annotations

import mailbox
import time
from email.header import decode_header, make_header
from email.utils import parseaddr
from pathlib import Path
from typing import Any

from parserx.ui.console import display_loading_progress


def decode_mime_header(value: str | None) -> str:
    if not value:
        return ""

    try:
        return str(make_header(decode_header(value)))
    except (LookupError, UnicodeDecodeError):
        return value


def load_emails_from_mbox(
    file_path: str | Path,
    limit: int | None = None,
) -> list[dict[str, Any]] | None:
    path = Path(file_path).expanduser()

    if not path.is_file():
        print(f"MBOX file not found: {path}")
        return None

    if limit is not None and limit <= 0:
        print("MBOX limit must be greater than zero.")
        return None

    loaded_emails: list[dict[str, Any]] = []

    mbox = None
    try:
        mbox = mailbox.mbox(str(path), create=False)
        total_messages = len(mbox)
        total_to_load = (
            total_messages
            if limit is None
            else min(total_messages, limit)
        )

        for index, message in enumerate(mbox):
            if limit is not None and index >= limit:
                break

            raw_sender = decode_mime_header(message.get("from", ""))
            sender_name, sender_email = parseaddr(raw_sender)
            subject = decode_mime_header(message.get("subject", ""))
            date = message.get("date", "")
            message_id = message.get("message-id")

            if not message_id:
                message_id = f"{sender_email}|{subject}|{date}"

            loaded_emails.append({
                "message_id": message_id,
                "email": sender_email,
                "sender": sender_name or raw_sender,
                "subject": subject,
                "date": date,
            })

            loaded_count = index + 1
            if (
                loaded_count % 100 == 0
                or loaded_count == total_to_load
            ):
                display_loading_progress(
                    "MBOX messages",
                    loaded_count,
                    total_to_load,
                )

        if total_to_load:
            print()

        print(f"Loaded emails from MBOX: {len(loaded_emails)}")
        return loaded_emails

    except (OSError, mailbox.Error) as error:
        print(f"Could not open MBOX file: {error}")
        return None

    finally:
        if mbox is not None:
            mbox.close()


def search_mbox_emails(
    emails,
    search_text: str,
    search_mode: str,
):
    start_time = time.time()
    search_results = []
    keywords = search_text.casefold().split()

    for email_item in emails:
        sender = email_item.get("sender", "")
        email_address = email_item.get("email", "")
        subject = email_item.get("subject", "")
        date = email_item.get("date", "")

        if search_mode == "sender":
            searchable_text = f"{sender} {email_address}"
        elif search_mode == "subject":
            searchable_text = subject
        elif search_mode == "date":
            searchable_text = date
        else:
            searchable_text = f"{sender} {email_address} {subject}"

        searchable_text = searchable_text.casefold()

        if all(keyword in searchable_text for keyword in keywords):
            search_results.append(email_item)

    return search_results, time.time() - start_time
