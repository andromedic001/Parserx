from __future__ import annotations

import csv
import os
import tempfile
from typing import Any

from parserx.paths import RESULTS_CSV_FILE

FIELDNAMES = ["message_id", "email", "sender", "subject", "date"]


def load_results_from_csv(results, saved_message_ids) -> None:
    try:
        with RESULTS_CSV_FILE.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)

            for row in reader:
                email = row.get("email", "")
                subject = row.get("subject", "")
                date = row.get("date", "")
                message_id = (
                    row.get("message_id")
                    or f"{email}|{subject}|{date}"
                )

                results.append({
                    "message_id": message_id,
                    "email": email,
                    "sender": row.get("sender", ""),
                    "subject": subject,
                    "date": date,
                })
                saved_message_ids.add(message_id)

        print(f"Saved results loaded: {len(results)}")

    except FileNotFoundError:
        print("results.csv not found. Starting fresh.")
    except (OSError, csv.Error) as error:
        print(f"Could not read results.csv: {error}")


def save_results_to_csv(results) -> bool:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", newline="", encoding="utf-8",
            dir=RESULTS_CSV_FILE.parent, prefix=".results-", suffix=".tmp", delete=False,
        ) as file:
            temporary = file.name
            writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
            writer.writeheader()
            writer.writerows(results)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, RESULTS_CSV_FILE)
    except (OSError, csv.Error, ValueError) as error:
        print(f"Could not save results.csv: {error}")
        return False
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
    print(f"Results saved to: {RESULTS_CSV_FILE}")
    return True


def merge_new_messages(messages, results, saved_message_ids):
    saved_count = 0
    duplicate_count = 0

    for message in messages:
        email = message.get("email", "")
        sender = message.get("sender", "")
        subject = message.get("subject", "")
        date = message.get("date", "")
        message_id = (
            message.get("message_id")
            or f"{email}|{subject}|{date}"
        )

        if message_id in saved_message_ids:
            duplicate_count += 1
            continue

        results.append({
            "message_id": message_id,
            "email": email,
            "sender": sender,
            "subject": subject,
            "date": date,
        })
        saved_message_ids.add(message_id)
        saved_count += 1

    return saved_count, duplicate_count


def clear_all_results(results, saved_message_ids) -> None:
    results.clear()
    saved_message_ids.clear()
    save_results_to_csv(results)


def remove_result_by_number(
    results,
    saved_message_ids,
    index_text: str,
) -> None:
    if not index_text.isdigit():
        print("Invalid number. Use: /remove 1")
        return

    index = int(index_text) - 1
    if index < 0 or index >= len(results):
        print("Invalid index. Use /list to see available numbers.")
        return

    item = results.pop(index)
    saved_message_ids.discard(item["message_id"])
    save_results_to_csv(results)
    print(f"Removed: {item.get('email', '')}")


def remove_results_from_number(
    results,
    saved_message_ids,
    index_text: str,
) -> None:
    if not index_text.isdigit():
        print("Invalid number. Use: /remove_all 1")
        return

    index = int(index_text) - 1
    if index < 0 or index >= len(results):
        print("Invalid index. Use /list to see available numbers.")
        return

    selected_sender = results[index].get("sender", "")
    before_count = len(results)

    results[:] = [
        item
        for item in results
        if item.get("sender", "") != selected_sender
    ]

    saved_message_ids.clear()
    saved_message_ids.update(
        item["message_id"]
        for item in results
    )

    removed_count = before_count - len(results)
    save_results_to_csv(results)

    print(f"Removed all records from sender: {selected_sender}")
    print(f"Removed records: {removed_count}")
