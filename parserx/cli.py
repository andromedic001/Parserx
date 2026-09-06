from __future__ import annotations

import shlex
import time

from parserx.ui.console import (
    display_help,
    display_search_summary,
    display_startup_screen,
    display_storage_stats,
)
from parserx.export.excel import export_results_to_excel
from parserx.gmail.auth import get_gmail_service
from parserx.gmail.messages import build_gmail_query, load_emails_from_gmail
from parserx.gmail.sync import get_current_gmail_sync_state, sync_emails_from_gmail, sync_missing_emails_from_gmail
from parserx.mbox.loader import load_emails_from_mbox, search_mbox_emails
from parserx.ui.pagination import display_results_page
from parserx.storage.csv_store import (
    clear_all_results,
    load_results_from_csv,
    merge_new_messages,
    remove_result_by_number,
    remove_results_from_number,
    save_results_to_csv,
)
from parserx.storage.sync_state import load_sync_state, save_sync_state


def parse_command(command_text: str) -> list[str]:
    try:
        return shlex.split(command_text, posix=False)
    except ValueError as error:
        print(f"Invalid command: {error}")
        return []


def run() -> None:
    mbox_messages = None
    search_mode = "all"
    current_source = "gmail"

    active_results = []
    current_page = 0
    page_size = 20

    results = []
    saved_message_ids = set()
    load_results_from_csv(results, saved_message_ids)

    display_startup_screen()

    while True:
        try:
            search_text = input(
                f"\n[{current_source} | {search_mode}] Search: "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nProgram closed.")
            break

        if not search_text:
            continue

        if search_text.startswith("/"):
            parts = parse_command(search_text)
            if not parts:
                continue

            command = parts[0].lower()

            if command == "/exit":
                print("Program closed.")
                break

            if command == "/mode":
                if len(parts) != 2:
                    print("Usage: /mode all | sender | subject | date")
                elif parts[1].lower() not in {
                    "all", "sender", "subject", "date"
                }:
                    print("Unknown mode. Use: all, sender, subject, date")
                else:
                    search_mode = parts[1].lower()
                    print(f"Search mode changed to: {search_mode}")
                continue

            if command == "/source":
                if len(parts) != 2:
                    print("Usage: /source gmail | mbox")
                elif parts[1].lower() not in {"gmail", "mbox"}:
                    print("Unknown source. Use: gmail or mbox")
                else:
                    current_source = parts[1].lower()
                    print(f"Source changed to: {current_source}")
                continue

            if command == "/page":
                if len(parts) != 2 or not parts[1].isdigit():
                    print("Usage: /page <positive number>")
                    continue
                if not active_results:
                    print("No search results. Search something first.")
                    continue

                page = int(parts[1]) - 1
                if page < 0 or page * page_size >= len(active_results):
                    print("Page does not exist.")
                else:
                    current_page = page
                    display_results_page(
                        active_results,
                        current_page,
                        page_size,
                    )
                continue

            if command == "/list":
                active_results = results.copy()
                current_page = 0
                display_results_page(
                    active_results,
                    current_page,
                    page_size,
                )
                continue

            if command == "/next":
                if not active_results:
                    print("No search results. Search something first.")
                elif (current_page + 1) * page_size >= len(active_results):
                    print("You are already on the last page.")
                else:
                    current_page += 1
                    display_results_page(
                        active_results,
                        current_page,
                        page_size,
                    )
                continue

            if command == "/prev":
                if current_page <= 0:
                    print("You are already on the first page.")
                else:
                    current_page -= 1
                    display_results_page(
                        active_results,
                        current_page,
                        page_size,
                    )
                continue

            if command == "/export_excel":
                export_results_to_excel(results)
                continue

            if command == "/load_mbox":
                if len(parts) < 2:
                    print("Usage: /load_mbox <file_path>")
                    continue

                file_path = " ".join(parts[1:]).strip("\"'")
                loaded_mbox = load_emails_from_mbox(
                    file_path,
                    limit=None,
                )

                if loaded_mbox is not None:
                    mbox_messages = loaded_mbox
                    current_source = "mbox"
                    print("Source changed to: mbox")
                continue

            if command == "/remove_all":
                if len(parts) != 2:
                    print("Usage: /remove_all <number>")
                else:
                    remove_results_from_number(
                        results,
                        saved_message_ids,
                        parts[1],
                    )
                continue

            if command == "/remove":
                if len(parts) != 2:
                    print("Usage: /remove <number>")
                else:
                    remove_result_by_number(
                        results,
                        saved_message_ids,
                        parts[1],
                    )
                continue

            if command == "/clear":
                clear_all_results(results, saved_message_ids)
                active_results = []
                current_page = 0
                print("Saved results cleared.")
                continue

            if command == "/load_gmail":
                limit = 10
                if len(parts) >= 2:
                    if not parts[1].isdigit() or int(parts[1]) <= 0:
                        print("Usage: /load_gmail <positive number>")
                        continue
                    limit = int(parts[1])

                start_time = time.time()

                try:
                    gmail_messages = load_emails_from_gmail(limit=limit)
                    gmail_sync_state = get_current_gmail_sync_state()
                except Exception as error:
                    print(f"Gmail loading failed: {error}")
                    continue

                saved_count, duplicate_count = merge_new_messages(
                    gmail_messages,
                    results,
                    saved_message_ids,
                )
                save_results_to_csv(results)
                save_sync_state(
                    gmail_sync_state["account_email"],
                    gmail_sync_state["history_id"],
                )

                active_results = gmail_messages
                current_page = 0

                display_search_summary(
                    len(active_results),
                    saved_count,
                    duplicate_count,
                    time.time() - start_time,
                )
                display_results_page(
                    active_results,
                    current_page,
                    page_size,
                )
                continue

            if command == "/update_gmail":
                sync_state = load_sync_state()
                if sync_state is None:
                    print("Gmail update is not initialized.")
                    print("Run /load_gmail first.")
                    continue

                start_time = time.time()

                try:
                    sync_result = sync_emails_from_gmail(
                        start_history_id=sync_state["history_id"],
                        saved_message_ids=saved_message_ids,
                    )
                except Exception as error:
                    print(f"Gmail update failed: {error}")
                    continue

                if (
                    sync_result["account_email"]
                    != sync_state["account_email"]
                ):
                    print("The connected Gmail account has changed.")
                    print("Run /load_gmail for this account first.")
                    continue

                gmail_messages = sync_result["messages"]
                saved_count, duplicate_count = merge_new_messages(
                    gmail_messages,
                    results,
                    saved_message_ids,
                )

                save_results_to_csv(results)
                save_sync_state(
                    sync_result["account_email"],
                    sync_result["history_id"],
                )

                active_results = gmail_messages
                current_page = 0
                processing_time = time.time() - start_time

                print("\nGmail update completed.")
                print(
                    "History events processed: "
                    f"{sync_result['changed_count']}"
                )
                print(
                    "Messages downloaded: "
                    f"{sync_result['new_count']}"
                )

                display_search_summary(
                    len(active_results),
                    saved_count,
                    duplicate_count,
                    processing_time,
                )

                if active_results:
                    display_results_page(
                        active_results,
                        current_page,
                        page_size,
                    )
                else:
                    print("No new Gmail messages.")
                continue

            if command == "/sync_gmail":
                limit = 10_000
                if len(parts) >= 2:
                    if not parts[1].isdigit() or int(parts[1]) <= 0:
                        print("Usage: /sync_gmail <positive number>")
                        continue
                    limit = int(parts[1])

                start_time = time.time()

                try:
                    sync_result = sync_missing_emails_from_gmail(
                        saved_message_ids=saved_message_ids,
                        limit=limit,
                    )
                except Exception as error:
                    print(f"Gmail synchronization failed: {error}")
                    continue

                gmail_messages = sync_result["messages"]
                saved_count, duplicate_count = merge_new_messages(
                    gmail_messages,
                    results,
                    saved_message_ids,
                )
                save_results_to_csv(results)

                active_results = gmail_messages
                current_page = 0
                processing_time = time.time() - start_time

                print("\nGmail synchronization completed.")
                print(
                    f"Message IDs checked: "
                    f"{sync_result['checked_count']}"
                )
                print(
                    f"Missing messages loaded: "
                    f"{sync_result['missing_count']}"
                )

                display_search_summary(
                    len(active_results),
                    saved_count,
                    duplicate_count,
                    processing_time,
                )

                if active_results:
                    display_results_page(
                        active_results,
                        current_page,
                        page_size,
                    )
                else:
                    print("No missing Gmail messages.")
                continue

            if command == "/help":
                display_help()
                continue

            if command == "/stats":
                display_storage_stats(results, saved_message_ids)
                continue

            print("Unknown command.")
            print("Type /help to see available commands.")
            continue

        start_time = time.time()

        if current_source == "gmail":
            gmail_query = build_gmail_query(
                search_text,
                search_mode,
            )
            try:
                active_results = load_emails_from_gmail(
                    limit=100,
                    query=gmail_query,
                )
            except Exception as error:
                print(f"Gmail search failed: {error}")
                continue
            processing_time = time.time() - start_time

        elif current_source == "mbox":
            if mbox_messages is None:
                print("No MBOX file loaded.")
                print("Use: /load_mbox <file_path>")
                continue

            active_results, processing_time = search_mbox_emails(
                mbox_messages,
                search_text,
                search_mode,
            )

        else:
            print("Unknown source.")
            continue

        saved_count, duplicate_count = merge_new_messages(
            active_results,
            results,
            saved_message_ids,
        )
        save_results_to_csv(results)

        current_page = 0
        display_search_summary(
            len(active_results),
            saved_count,
            duplicate_count,
            processing_time,
        )
        display_results_page(
            active_results,
            current_page,
            page_size,
        )


if __name__ == "__main__":
    run()
