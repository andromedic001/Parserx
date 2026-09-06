import random
import time
from email.utils import parseaddr
from googleapiclient.errors import HttpError
from parserx.gmail.auth import get_gmail_service
from parserx.gmail.quota import GmailQuotaLimiter
from parserx.ui.console import display_loading_progress

gmail_quota_limiter = GmailQuotaLimiter(max_units=14_000, window_seconds=60.0)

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

