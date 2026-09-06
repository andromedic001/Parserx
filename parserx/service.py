"""Application actions shared by the desktop interface and offline tests."""
from parserx.storage.csv_store import load_results_from_csv, merge_new_messages, save_results_to_csv
from parserx.storage.sync_state import load_sync_state, save_sync_state
from parserx.mbox.loader import load_emails_from_mbox, search_mbox_emails
from parserx.gmail.auth import get_gmail_service
from parserx.gmail.messages import build_gmail_query, load_emails_from_gmail
from parserx.gmail.sync import get_current_gmail_sync_state, sync_emails_from_gmail, sync_missing_emails_from_gmail
from parserx.export.excel import export_results_to_excel
from parserx.search.dates import parse_date_range, gmail_date_query, filter_mbox_dates


class ParserService:
    def __init__(self):
        self.results = []
        self.saved_ids = set()
        self.mbox_messages = None
        load_results_from_csv(self.results, self.saved_ids)

    def _save(self, messages, state=None):
        # Commit the message file before advancing the Gmail history cursor.
        updated = self.results.copy()
        ids = self.saved_ids.copy()
        count, duplicates = merge_new_messages(messages, updated, ids)
        if not save_results_to_csv(updated):
            raise OSError("Could not save results. Check write access to the application folder.")
        self.results, self.saved_ids = updated, ids
        if state and not save_sync_state(state['account_email'], state['history_id']):
            raise OSError("Messages were saved, but the Gmail update cursor could not be saved. Retry the operation.")
        return messages, f"Found: {len(messages)} · added: {count} · duplicates: {duplicates}"

    def load_mbox(self, path):
        messages = load_emails_from_mbox(path)
        if messages is None:
            raise OSError("Could not read the MBOX archive. Check the selected file and read permissions.")
        self.mbox_messages = messages
        return [], f"MBOX loaded: {len(messages)} messages. Enter a query or click Search to show all messages."

    def search(self, source, text, mode, limit, date_from='', date_to=''):
        start, end = parse_date_range(date_from, date_to)
        if mode == 'date':
            if not start and not end:
                raise ValueError('Date mode: enter a From or To date. The text query is ignored.')
            text, mode = '', 'all'
        invalid = 0
        if source == 'MBOX':
            if self.mbox_messages is None:
                raise ValueError("Select an MBOX archive using Browse first.")
            messages, _ = search_mbox_emails(self.mbox_messages, text, mode)
            messages, invalid = filter_mbox_dates(messages, start, end)
        else:
            query = build_gmail_query(text, mode) if text else ''
            dates = gmail_date_query(start, end)
            query = ' '.join(part for part in [f'({query})' if query else '', dates] if part)
            messages = load_emails_from_gmail(limit=limit, query=query or None)
        rows, status = self._save(messages)
        if invalid:
            status += f' · skipped invalid dates: {invalid}'
        return rows, status

    def reconnect_gmail(self):
        service = get_gmail_service(force_login=True)
        profile = service.users().getProfile(userId='me').execute()
        return None, f"Connected to {profile['emailAddress']}. Click Load Gmail if you changed accounts."

    def load_gmail(self, limit):
        # Capture the cursor BEFORE loading, so arrivals during loading are
        # replayed by Update and deduplicated, rather than skipped.
        state = get_current_gmail_sync_state()
        messages = load_emails_from_gmail(limit=limit)
        return self._save(messages, state)

    def update_gmail(self):
        state = load_sync_state()
        if state is None:
            raise ValueError("Click Load Gmail first to initialize updates.")
        current = get_current_gmail_sync_state()
        if current['account_email'] != state['account_email']:
            raise ValueError("The Gmail account has changed. Click Load Gmail first.")
        result = sync_emails_from_gmail(state['history_id'], self.saved_ids)
        if result['account_email'] != state['account_email']:
            raise ValueError("The Gmail account changed during the update. Load Gmail again.")
        return self._save(result['messages'], result)

    def sync_gmail(self, limit):
        result = sync_missing_emails_from_gmail(self.saved_ids, limit=limit)
        return self._save(result['messages'])

    def export(self, rows, path):
        if not export_results_to_excel(rows, path):
            raise OSError("Could not save the Excel file. Close it in Excel and check the destination folder.")
        return None, f"Excel saved: {path}"

    def delete_selected(self, selected_rows, visible_rows):
        def identity(row):
            return row.get('message_id') or f"{row.get('email', '')}|{row.get('subject', '')}|{row.get('date', '')}"
        selected_ids = {identity(row) for row in selected_rows}
        remaining = [row for row in self.results if identity(row) not in selected_ids]
        removed = len(self.results) - len(remaining)
        if not save_results_to_csv(remaining):
            raise OSError('Could not save changes. No saved results were deleted.')
        self.results = remaining
        self.saved_ids = {identity(row) for row in remaining}
        visible = [row for row in visible_rows if identity(row) not in selected_ids]
        return visible, f'Deleted {removed} saved result(s). Gmail and MBOX messages were not changed.'
