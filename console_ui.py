from __future__ import annotations


def display_startup_screen() -> None:
    print("\nEmail Parser")
    print("Search Gmail or a loaded MBOX archive.")
    print("\nSource: /source gmail | mbox")
    print("Mode:   /mode all | sender | subject | date")
    print("Help:   /help")


def display_help() -> None:
    print("\nAvailable commands:")

    print("\nSearch settings:")
    print("/source gmail | mbox  - select the email source")
    print("/mode all             - search sender and subject")
    print("/mode sender          - search by sender")
    print("/mode subject         - search by subject")
    print("/mode date            - search by date")

    print("\nLoading:")
    print("/load_gmail <number>  - load the latest Gmail messages")
    print("/load_mbox <path>     - load messages from an MBOX file")
    print("/sync_gmail <number>  - find messages missing from results.csv")
    print("/update_gmail         - load messages received since last update")

    print("\nResults:")
    print("/list                  - show saved results")
    print("/next                  - show the next page")
    print("/prev                  - show the previous page")
    print("/page <number>         - open a specific page")
    print("/stats                 - show storage statistics")

    print("\nExport and removal:")
    print("/export_excel          - export saved results to Excel")
    print("/remove <number>       - remove one saved message")
    print("/remove_all <number>   - remove all messages from its sender")
    print("/clear                 - clear all saved results")

    print("\nProgram:")
    print("/help                  - show this help")
    print("/exit                  - close the program")


def display_storage_stats(results, saved_message_ids) -> None:
    print("\nStorage statistics:")
    print(f"Saved messages: {len(saved_message_ids)}")
    print(f"Results in memory: {len(results)}")


def display_loading_progress(
    source_name: str,
    loaded_count: int,
    total_count: int,
) -> None:
    print(
        f"\rLoading {source_name}: {loaded_count}/{total_count}",
        end="",
        flush=True,
    )


def display_search_summary(
    match_count: int,
    saved_count: int,
    duplicate_count: int,
    processing_time: float,
) -> None:
    print("\nSearch summary:")
    print(f"Total matches: {match_count}")
    print(f"Saved new messages: {saved_count}")
    print(f"Skipped duplicates: {duplicate_count}")
    print(f"Processing time: {processing_time:.2f} seconds")
