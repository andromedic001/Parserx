def display_startup_screen():
    print("\nEmail Subject Parser")
    print("Search Gmail or a loaded MBOX archive.")
    print("\nSource: /source gmail | mbox")
    print("Mode:   /mode all | sender | subject | date")
    print("Help:   /help")

def display_help():
    print("\nAvailable commands:")

    print("\nSearch settings:")
    print("/source gmail | mbox  - select the email source")
    print("/mode all             - search sender, subject and content")
    print("/mode sender          - search by sender")
    print("/mode subject         - search by subject")
    print("/mode date            - search by date")

    print("\nLoading:")
    print("/load_gmail <number>  - load the latest Gmail messages")
    print("/load_mbox <path>     - load messages from an MBOX file")

    print("\nResults:")
    print("/list                 - show saved results")
    print("/next                 - show the next page")
    print("/prev                 - show the previous page")
    print("/page <number>        - open a specific page")
    print("/stats                - show storage statistics")

    print("\nExport and removal:")
    print("/export_excel         - export saved results to Excel")
    print("/remove <number>      - remove one saved message")
    print("/remove_all <number>  - remove all messages from the selected sender")
    print("/clear                - clear all saved results")

    print("\nProgram:")
    print("/help                 - show this help")
    print("/exit                 - close the program")
           
    
def display_storage_stats(results, saved_message_ids):
    print("\nStorage statistics:")
    print(f"Saved messages: {len(saved_message_ids)}")
    print(f"Results in memory: {len(results)}")

def display_loading_progress(source_name, loaded_count, total_count):
    print(
        f"\rLoading {source_name}: "
        f"{loaded_count}/{total_count}",
        end="",
        flush=True
    )
    
    
def display_search_summary(
    match_count,
    saved_count,
    duplicate_count,
    processing_time
):
    print("\nSearch summary:")
    print(f"Total matches: {match_count}")
    print(f"Saved new messages: {saved_count}")
    print(f"Skipped duplicates: {duplicate_count}")
    print(f"Processing time: {processing_time:.2f} seconds")