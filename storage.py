import csv

def load_results_from_csv(results, saved_message_ids):
    try:
        with open("results.csv", "r", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                message_id = row.get("message_id")

                if not message_id:
                    message_id = f'{row["email"]}|{row["subject"]}|{row["date"]}'

                results.append({
                    "message_id": message_id,
                    "email": row["email"],
                    "sender": row["sender"],
                    "subject": row["subject"],
                    "date": row["date"]
                })

                saved_message_ids.add(message_id)
        print("Saved results loaded.")

    except FileNotFoundError:
        print("results.csv not found. Starting fresh.")
    
        
def rebuild_message_id_index(results):
    ids = set()

    for item in results:
        ids.add(item["message_id"])

    return ids


def save_results_to_csv(results):
    with open("results.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames = ["message_id", "email", "sender", "subject", "date"])
        writer.writeheader()
        writer.writerows(results)
    print("Results saved to results.csv")
    

def merge_new_messages(messages, results, saved_message_ids):
    saved_count = 0
    duplicate_count = 0

    for message in messages:
        email = message.get("email", "")
        sender = message["sender"]
        subject = message["subject"]
        date = message["date"]

        message_id = message.get("message_id", f"{email}|{subject}|{date}")

        if message_id not in saved_message_ids:
            results.append({
                "message_id": message_id,
                "email": email,
                "sender": sender,
                "subject": subject,
                "date": date
            })

            saved_message_ids.add(message_id)
            saved_count += 1

        else:
            duplicate_count += 1

    return saved_count, duplicate_count


def clear_all_results(results, saved_message_ids):
    results.clear()
    saved_message_ids.clear()
    
    with open("results.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames = ["message_id", "email", "sender", "subject", "date"])
        writer.writeheader()
        
        
def remove_result_by_number(results, saved_message_ids, index_text):
    if not index_text.isdigit():
        print("Invalid number. Use: /remove 1")
        return

    index = int(index_text) - 1

    if index < 0 or index >= len(results):
        print("Invalid index. Use /list to see available numbers.")
        return

    item = results.pop(index)
    message_id = item["message_id"]
    saved_message_ids.discard(message_id)
    email = item["email"]
    
    save_results_to_csv(results)

    print(f"Removed: {email}")


def remove_results_from_number(results, saved_message_ids, index_text):
    if not index_text.isdigit():
        print("Invalid number. Use: /remove_all 1")
        return

    index = int(index_text) - 1

    if index < 0 or index >= len(results):
        print("Invalid index. Use /list to see available numbers.")
        return

    selected_sender = results[index]["sender"]
    before_count = len(results)

    results[:] = [
        item for item in results
        if item["sender"] != selected_sender
    ]

    saved_message_ids.clear()

    for item in results:
        saved_message_ids.add(item["message_id"])

    removed_count = before_count - len(results)

    save_results_to_csv(results)

    print(f"Removed all records from sender: {selected_sender}")
    print(f"Removed records: {removed_count}")