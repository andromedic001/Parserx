import random
import time

from googleapiclient.errors import HttpError
from email.utils import parseaddr

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from console_ui import display_loading_progress
from gmail_quota_limiter import GmailQuotaLimiter

from app_paths import CREDENTIALS_FILE, TOKEN_FILE

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

gmail_quota_limiter = GmailQuotaLimiter(
    max_units=14_000,
    window_seconds=60.0
)


def get_gmail_service():
    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    f"credentials.json not found: {CREDENTIALS_FILE}"
                )

            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE),
                SCOPES
            )
            creds = flow.run_local_server(port=0)

        with TOKEN_FILE.open("w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def list_gmail_message_ids(service, limit=None, query=None):
    if limit is not None and limit <= 0:
        return []

    message_ids = []
    next_page_token = None

    while limit is None or len(message_ids) < limit:
        remaining = None if limit is None else limit - len(message_ids)
        page_size = 500 if remaining is None else min(remaining, 500)

        gmail_quota_limiter.acquire(5)

        response = service.users().messages().list(
            userId="me",
            q=query,
            maxResults=page_size,
            pageToken=next_page_token,
        ).execute()

        page_messages = response.get("messages", [])
        message_ids.extend(page_messages)
        next_page_token = response.get("nextPageToken")

        if not next_page_token or not page_messages:
            break

    return message_ids

def split_into_chunks(items, chunk_size=20):
    for index in range(0, len(items), chunk_size):
        yield items[index:index + chunk_size]
        
def load_gmail_metadata(
    service,
    message_ids,
    total_count,
    chunk_size=20
):
    loaded_messages = []

    for message_chunk in split_into_chunks(
        message_ids,
        chunk_size=chunk_size
    ):
        chunk_results, _, _ = load_message_metadata_batch(
            service,
            message_chunk,
        )

        loaded_messages.extend(chunk_results)

        display_loading_progress(
            "Gmail messages",
            len(loaded_messages),
            total_count
        )

    print()

    return loaded_messages


def load_message_metadata_batch(
    service,
    message_ids,
    max_retries=6
):
    loaded_batch_messages = []
    pending_message_ids = list(message_ids)
    not_found_message_ids = set()
    had_retries = False
    attempt = 0

    while pending_message_ids:
        retry_message_ids = set()
        fatal_errors = []

        def handle_response(request_id, response, exception):
            if exception is not None:
                if (
                    isinstance(exception, HttpError)
                    and exception.resp.status == 404
                ):
                    not_found_message_ids.add(request_id)
                    return

                if is_retryable_gmail_error(exception):
                    retry_message_ids.add(request_id)
                else:
                    fatal_errors.append(
                        (request_id, exception)
                    )

                return
            
            headers = response["payload"]["headers"]

            raw_sender = get_header(headers, "From")
            sender_name, sender_email = parseaddr(
                raw_sender
            )

            loaded_batch_messages.append({
                "message_id": response["id"],
                "email": sender_email,
                "sender": (
                    sender_name
                    if sender_name
                    else raw_sender
                ),
                "subject": get_header(
                    headers,
                    "Subject"
                ),
                "date": get_header(
                    headers,
                    "Date"
                )
            })

        batch = service.new_batch_http_request(
            callback=handle_response
        )

        for message_info in pending_message_ids:
            batch.add(
                service.users().messages().get(
                    userId="me",
                    id=message_info["id"],
                    format="metadata",
                    metadataHeaders=[
                        "From",
                        "Subject",
                        "Date"
                    ]
                ),
                request_id=message_info["id"]
            )

        required_units = len(pending_message_ids) * 5

        gmail_quota_limiter.acquire(required_units)

        batch.execute()

        if fatal_errors:
            request_id, exception = fatal_errors[0]

            raise RuntimeError(
                f"Cannot load Gmail message "
                f"{request_id}: {exception}"
            )

        if not retry_message_ids:
            break
        
        had_retries = True
        attempt += 1

        if attempt > max_retries:
            raise RuntimeError(
                "Gmail rate limit remained active after "
                f"{max_retries} retries. "
                f"{len(retry_message_ids)} messages "
                "were not loaded, so the operation "
                "was stopped without saving partial data."
            )

        wait_seconds = min(
            2 ** (attempt - 1),
            32
        ) + random.uniform(0, 1)

        print(
            f"\nGmail temporarily limited requests. "
            f"Retrying {len(retry_message_ids)} messages "
            f"in {wait_seconds:.1f} seconds..."
        )

        time.sleep(wait_seconds)

        pending_message_ids = [
            message_info
            for message_info in pending_message_ids
            if message_info["id"] in retry_message_ids
        ]
    
    expected_loaded_count = (
        len(message_ids) - len(not_found_message_ids)
    )

    if len(loaded_batch_messages) != expected_loaded_count:
        raise RuntimeError(
            f"Loaded {len(loaded_batch_messages)} of "
            f"{expected_loaded_count} available messages."
        )

    if not_found_message_ids:
        print(
            f"\nSkipped obsolete events: "
            f"{len(not_found_message_ids)}"
        )
    return loaded_batch_messages, attempt, had_retries


def get_header(headers, name):
    for header in headers:
        if header["name"].lower() == name.lower():
            return header["value"]
    return ""

def is_retryable_gmail_error(exception):
    if not isinstance(exception, HttpError):
        return False

    status = exception.resp.status

    if status in {429, 500, 502, 503, 504}:
        return True

    if status != 403:
        return False

    error_content = exception.content

    if isinstance(error_content, bytes):
        error_content = error_content.decode(
            "utf-8",
            errors="ignore"
        )

    retryable_reasons = (
        "rateLimitExceeded",
        "userRateLimitExceeded",
        "quotaExceeded",
        "backendError"
    )

    return any(
        reason in error_content
        for reason in retryable_reasons
    )


def load_emails_from_gmail(limit=None, query=None):
    service = get_gmail_service()

    message_ids = list_gmail_message_ids(
        service,
        limit=limit,
        query=query
    )
    loaded_messages = load_gmail_metadata(
        service,
        message_ids,
        total_count=len(message_ids),
        chunk_size=20
    )

    print(f"Loaded emails from Gmail: {len(loaded_messages)}")

    return loaded_messages 
        

def build_gmail_query(search_text, search_mode):
    if search_mode == "sender":
        return f"from:{search_text}"

    if search_mode == "subject":
        return f"subject:{search_text}"

    if search_mode == "date":
        return search_text

    return f"{{from:{search_text} subject:{search_text}}}"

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