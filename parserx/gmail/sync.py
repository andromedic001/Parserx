from parserx.gmail.auth import get_gmail_service
from parserx.gmail.messages import list_gmail_message_ids, load_gmail_metadata, gmail_quota_limiter

## SYNCHRONIZATION

def get_current_gmail_sync_state():
    service = get_gmail_service()
    
    gmail_quota_limiter.acquire(1)
    
    profile = service.users().getProfile(
        userId="me"
    ).execute()

    return {
        "account_email": profile["emailAddress"],
        "history_id": profile["historyId"]
    }
 
    
def list_added_message_ids_from_history(
    service,
    start_history_id
):
    message_ids_by_id = {}

    next_page_token = None
    latest_history_id = str(start_history_id)

    while True:
        request_parameters = {
            "userId": "me",
            "startHistoryId": str(start_history_id),
            "historyTypes": ["messageAdded"],
            "maxResults": 500
        }

        if next_page_token is not None:
            request_parameters["pageToken"] = next_page_token

        gmail_quota_limiter.acquire(2)
        
        response = service.users().history().list(
            **request_parameters
        ).execute()

        latest_history_id = response.get(
            "historyId",
            latest_history_id
        )

        history_records = response.get("history", [])

        for history_record in history_records:
            added_messages = history_record.get(
                "messagesAdded",
                []
            )

            for added_item in added_messages:
                message = added_item.get("message", {})
                message_id = message.get("id")

                if not message_id:
                    continue

                message_ids_by_id[message_id] = {
                    "id": message_id,
                    "threadId": message.get("threadId", "")
                }

        next_page_token = response.get("nextPageToken")

        if not next_page_token:
            break

    return (
        list(message_ids_by_id.values()),
        latest_history_id
    )
    

def sync_emails_from_gmail(
    start_history_id,
    saved_message_ids
):
    service = get_gmail_service()

    profile = service.users().getProfile(
        userId="me"
    ).execute()

    account_email = profile["emailAddress"]

    changed_message_ids, latest_history_id = (
        list_added_message_ids_from_history(
            service,
            start_history_id
        )
    )

    new_message_ids = [
        message_info
        for message_info in changed_message_ids
        if message_info["id"] not in saved_message_ids
    ]

    if not new_message_ids:
        return {
            "messages": [],
            "account_email": account_email,
            "history_id": latest_history_id,
            "changed_count": len(changed_message_ids),
            "new_count": 0
        }

    loaded_messages = load_gmail_metadata(
        service,
        new_message_ids,
        total_count=len(new_message_ids),
        chunk_size=20
    )

    return {
        "messages": loaded_messages,
        "account_email": account_email,
        "history_id": latest_history_id,
        "changed_count": len(changed_message_ids),
        "new_count": len(loaded_messages)
    }
    
def sync_missing_emails_from_gmail(
    saved_message_ids,
    limit=10000
):
    service = get_gmail_service()

    message_ids = list_gmail_message_ids(
        service,
        limit=limit
    )

    missing_message_ids = [
        message_info
        for message_info in message_ids
        if message_info["id"] not in saved_message_ids
    ]

    if not missing_message_ids:
        return {
            "messages": [],
            "checked_count": len(message_ids),
            "missing_count": 0
        }

    loaded_messages = load_gmail_metadata(
        service,
        missing_message_ids,
        total_count=len(missing_message_ids),
        chunk_size=20
    )

    return {
        "messages": loaded_messages,
        "checked_count": len(message_ids),
        "missing_count": len(loaded_messages)
    }