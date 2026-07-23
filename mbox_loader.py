import mailbox
import time
from email.utils import parseaddr

from console_ui import display_loading_progress

def load_emails_from_mbox(file_path, limit=100):
    loaded_emails = []

    try:
        mbox = mailbox.mbox(file_path)
        total_to_load = min(len(mbox), limit)

        for index, message in enumerate(mbox):
            if index >= limit:
                break

            raw_sender = message.get("from", "")
            sender_name, sender_email = parseaddr(raw_sender)

            subject = message.get("subject", "")
            date = message.get("date", "")

            message_id = f"{sender_email}|{subject}|{date}"

            loaded_emails.append({
                "message_id": message_id,
                "email": sender_email,
                "sender": sender_name if sender_name else raw_sender,
                "subject": subject,
                "date": date
            })

            loaded_count = index + 1

            if loaded_count % 100 == 0 or loaded_count == total_to_load:
                display_loading_progress(
                    "MBOX messages",
                    loaded_count,
                    total_to_load
                )

            print()
            print(f"Loaded emails from MBOX: {len(loaded_emails)}")

            return loaded_emails
    
    except FileNotFoundError:
        print(f"MBOX file not found: {file_path}")
        return []
    

def search_mbox_emails(emails, search_text, search_mode):
    start_time = time.time()
    search_results = []

    for email_item in emails:
        sender = email_item["sender"]
        subject = email_item["subject"]
        date = email_item["date"]

        if search_mode == "sender":
            searchable_text = sender

        elif search_mode == "subject":
            searchable_text = subject

        elif search_mode == "date":
            searchable_text = date

        else:
            searchable_text = sender + " " + subject

        keywords = search_text.split()

        if all(keyword in searchable_text.lower() for keyword in keywords):
            search_results.append(email_item)

    end_time = time.time()
    search_time = end_time - start_time

    return search_results, search_time