import multiprocessing
import threading
import time
import json
import os
import tempfile
import httplib2
import google_auth_httplib2
from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from parserx.paths import CREDENTIALS_FILE, TOKEN_FILE

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

sign_in_active = threading.Event()
_cancel_sign_in = threading.Event()


class SignInCancelled(Exception):
    pass


def cancel_sign_in():
    _cancel_sign_in.set()


def _oauth_worker(config_path, connection):
    try:
        flow = InstalledAppFlow.from_client_secrets_file(config_path, SCOPES)
        creds = flow.run_local_server(
            port=0, timeout_seconds=180, prompt="select_account consent",
            access_type="offline",
        )
        connection.send(('ok', creds.to_json()))
    except Exception:
        connection.send(('error', 'Google sign-in did not finish. Please try again.'))
    finally:
        connection.close()


def _wait_for_login(process, connection, timeout=185):
    deadline = time.monotonic() + timeout
    try:
        while True:
            if _cancel_sign_in.is_set():
                raise SignInCancelled('Google sign-in cancelled. You can reconnect at any time.')
            if time.monotonic() >= deadline:
                raise SignInCancelled('Google sign-in timed out. Click Sign in / Reconnect to try again.')
            if connection.poll(0.1):
                try:
                    kind, payload = connection.recv()
                except EOFError:
                    raise RuntimeError('Google sign-in stopped. Please try again.') from None
                if _cancel_sign_in.is_set():
                    raise SignInCancelled('Google sign-in cancelled.')
                if kind != 'ok':
                    raise RuntimeError(payload)
                return Credentials.from_authorized_user_info(json.loads(payload), SCOPES)
            if not process.is_alive():
                raise RuntimeError('Google sign-in stopped. Please try again.')
    finally:
        if process.is_alive():
            process.terminate()
        process.join(timeout=2)
        connection.close()


def _interactive_login():
    # A separate process lets cancellation stop the local OAuth server too.
    context = multiprocessing.get_context('spawn')
    incoming, outgoing = context.Pipe(duplex=False)
    process = context.Process(target=_oauth_worker, args=(str(CREDENTIALS_FILE), outgoing), daemon=True)
    _cancel_sign_in.clear()
    sign_in_active.set()
    try:
        process.start()
        outgoing.close()
        return _wait_for_login(process, incoming)
    finally:
        sign_in_active.clear()
        outgoing.close()
        incoming.close()


def get_gmail_service(force_login=False):
    creds = None
    save_token = False
    if TOKEN_FILE.exists() and not force_login:
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except ValueError:
            print("Saved Google credentials are invalid. Please sign in again.")

    if creds and not creds.valid and creds.refresh_token:
        try:
            creds.refresh(Request())
            save_token = True
        except RefreshError as error:
            if 'invalid_grant' not in str(error):
                raise
            print("Google access expired or was revoked. Opening sign-in…")
            creds = None

    if not creds or not creds.valid:
        if not CREDENTIALS_FILE.exists():
            raise FileNotFoundError(f"credentials.json not found: {CREDENTIALS_FILE}")
        print("Complete Google sign-in in your browser, or click Cancel Sign-in.")
        creds = _interactive_login()
        save_token = True

    if save_token:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=TOKEN_FILE.parent,
                prefix=".token-", suffix=".tmp", delete=False,
            ) as token:
                temporary = token.name
                token.write(creds.to_json())
                token.flush()
                os.fsync(token.fileno())
            os.replace(temporary, TOKEN_FILE)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    return build("gmail", "v1", http=google_auth_httplib2.AuthorizedHttp(
        creds, http=httplib2.Http(timeout=45)), cache_discovery=False)


