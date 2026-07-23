import time 

## LOADING FROM ANOTHER BLOCKS

from storage import (
    load_results_from_csv,
    save_results_to_csv,
    merge_new_messages,
    clear_all_results,
    remove_result_by_number,
    remove_results_from_number
)

from mbox_loader import (
    load_emails_from_mbox,
    search_mbox_emails
)

from pagination import (
    display_results_page
)

from excel_exporter import export_results_to_excel

from gmail_loader import (
    load_emails_from_gmail,
    build_gmail_query,
    get_current_gmail_sync_state,
    sync_emails_from_gmail
)

from sync_state import (
    load_sync_state,
    save_sync_state
)

from console_ui import (
    display_startup_screen,
    display_help,
    display_storage_stats,
    display_search_summary,
)


## VARIABLES

mbox_messages = None

should_exit = False
search_mode = "all"
current_source = "gmail"

active_results = []
current_page = 0
page_size = 20

results = []
saved_message_ids = set()
load_results_from_csv(results, saved_message_ids)

display_startup_screen()

## MAIN LOOP

while not should_exit:
    search_text = input(f"\n[{current_source} | {search_mode}] Search: ").strip()
    
    if search_text.startswith("/"):
        
        if search_text.startswith("/mode"):
            parts = search_text.split()

            if len(parts) < 2:
                print("Usage: /mode all | sender | subject | date")

            elif parts[1] in ["all", "sender", "subject", "date"]:
                search_mode = parts[1]
                print(f"Search mode changed to: {search_mode}")

            else:
                print("Unknown mode. Use: all, sender, subject, date")

            continue
        
    
        if search_text.strip().lower() == "/exit":
            should_exit = True
            
            print("Program closed.")
           
            
        elif search_text.startswith("/source"):
            parts = search_text.split()

            if len(parts) < 2:
                print("Usage: /source gmail | mbox")

            elif parts[1] in ["gmail", "mbox"]:
                current_source = parts[1]
                print(f"Source changed to: {current_source}")

            else:
                print("Unknown source. Use: gmail or mbox")
          
            continue
        
               
        elif search_text.startswith("/page"):
            parts = search_text.split()

            if len(parts) < 2:
                print("Usage: /page number")

            elif not parts[1].isdigit():
                print("Page number must be a positive integer.")

            elif not active_results:
                print("No search results. Search something first.")

            else:
                page = int(parts[1]) - 1

                if page < 0:
                    print("Page number must be greater than 0.")

                elif page * page_size >= len(active_results):
                    print("Page does not exist.")

                else:
                    current_page = page
                    display_results_page(active_results, current_page, page_size)
          
                
        elif search_text == "/list":
            active_results = results.copy()
            current_page = 0

            display_results_page(
                active_results,
                current_page,
                page_size
            )
                
           
        elif search_text == "/next":
            if not active_results:
                print("No search results. Search something first.")
            elif (current_page + 1) * page_size >= len(active_results):
                print("You are already on the last page.")
            else:
                current_page += 1
                display_results_page(active_results, current_page, page_size)
         
            
        elif search_text == "/prev":
            if current_page > 0:
                current_page -= 1
                display_results_page(active_results, current_page, page_size)
                
            else:
                print("You are already on the first page.")
    ##EXCEL


        elif search_text == "/export_excel":
            export_results_to_excel(results)

    ## MBOX READING FROM FILE
    
    
        elif search_text.startswith("/load_mbox"):
            parts = search_text.split(maxsplit=1)

            if len(parts) < 2:
                print("Usage: /load_mbox file_path")
            else:
                mbox_messages = load_emails_from_mbox(
                    parts[1],
                    limit=100
                )

                current_source = "mbox"
                print("Source changed to: mbox")
                        
    ## REMOVERS/CLEAR
    
    
        elif search_text.startswith("/remove_all"):
            parts = search_text.split()

            if len(parts) < 2:
                print("Usage: /remove_all number")
            else:
                remove_results_from_number(results, saved_message_ids, parts[1])
                
                
        elif search_text.startswith("/remove"):
            parts = search_text.split()

            if len(parts) < 2:
                print("Usage: /remove number")
            else:
                remove_result_by_number(results, saved_message_ids, parts[1])
        
         
        elif search_text == "/clear":
            clear_all_results(results, saved_message_ids)
            print("File 'results.csv' is fully cleared")
 
            
    ## LOAD FROM GMAIL_LOADER
    
    
        elif search_text.startswith("/load_gmail"):
            parts = search_text.split()

            if len(parts) >= 2 and parts[1].isdigit():
                limit = int(parts[1])
            else:
                limit = 10

            start_time = time.time()

            gmail_messages = load_emails_from_gmail(limit=limit)

            load_time = time.time() - start_time

            saved_count, duplicate_count = merge_new_messages(
                gmail_messages,
                results,
                saved_message_ids
            )

            save_results_to_csv(results)

            gmail_sync_state = get_current_gmail_sync_state()

            save_sync_state(
                gmail_sync_state["account_email"],
                gmail_sync_state["history_id"]
            )
            active_results = gmail_messages
            current_page = 0

            display_search_summary(
                len(active_results),
                saved_count,
                duplicate_count,
                load_time
            )

            display_results_page(
                active_results,
                current_page,
                page_size
            )

            continue
        
        ## SYNCHRONIZATION OF THE LAST MESSAGES FROM GMAIL
        
        elif search_text == "/sync_gmail":
            sync_state = load_sync_state()

            if sync_state is None:
                print("Gmail synchronization is not initialized.")
                print("Run /load_gmail first.")
                continue

            start_time = time.time()

            try:
                sync_result = sync_emails_from_gmail(
                    start_history_id=sync_state["history_id"],
                    saved_message_ids=saved_message_ids
                )

            except RuntimeError as error:
                print(f"Synchronization failed: {error}")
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
                saved_message_ids
            )

            # Сначала сохраняем письма.
            save_results_to_csv(results)

            # History ID обновляем только после успешного CSV.
            save_sync_state(
                sync_result["account_email"],
                sync_result["history_id"]
            )

            processing_time = time.time() - start_time

            active_results = gmail_messages
            current_page = 0

            print("\nGmail synchronization completed.")
            print(
                f"Changed message IDs: "
                f"{sync_result['changed_count']}"
            )
            print(
                f"New messages loaded: "
                f"{sync_result['new_count']}"
            )

            display_search_summary(
                len(active_results),
                saved_count,
                duplicate_count,
                processing_time
            )

            if active_results:
                display_results_page(
                    active_results,
                    current_page,
                    page_size
                )
            else:
                print("No new Gmail messages.")

            continue
    ## HELPERS      
    
        elif search_text == "/help":
            display_help()
        
        
        elif search_text == "/stats":
            display_storage_stats(results, saved_message_ids)
            
        else:
            print("Unknown command.")
            print("Type /help to see available commands.")
        
    ## SEARCH   
   
    else:
        if current_source == "gmail":
            start_time = time.time()
            
            gmail_query = build_gmail_query(
                            search_text,
                            search_mode
                        )
            active_results = load_emails_from_gmail(
                limit=100,
                query=gmail_query
            )
            

            processing_time = time.time() - start_time

        elif current_source == "mbox":
            if mbox_messages is None:
                print("No MBOX file loaded.")
                print("Use: /load_mbox file_path")
                continue

            active_results, processing_time = search_mbox_emails(
                mbox_messages,
                search_text,
                search_mode
            )

        else:
            print("Unknown source.")
            continue

        saved_count, duplicate_count = merge_new_messages(
            active_results,
            results,
            saved_message_ids
        )

        save_results_to_csv(results)

        current_page = 0
        
        display_search_summary(
            len(active_results),
            saved_count,
            duplicate_count,
            processing_time
        )
        display_results_page(
            active_results,
            current_page,
            page_size
        )