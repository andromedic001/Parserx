"""Offline packaged-app check: python gui.py --self-test (exit code 0 = pass)."""
import mailbox
import tempfile
import time
import tkinter as tk
from email.message import EmailMessage
from pathlib import Path


def _idle_oauth(connection):
    # Offline stand-in for a user who closed the browser without responding.
    time.sleep(60)
    connection.close()


def run():
    import parserx.storage.csv_store as storage
    import parserx.storage.sync_state as sync_state
    from openpyxl import load_workbook
    from parserx.ui.window import ParserWindow
    with tempfile.TemporaryDirectory(prefix='parserx-check-') as folder:
        folder = Path(folder)
        storage.RESULTS_CSV_FILE = folder / 'results.csv'
        sync_state.SYNC_STATE_FILE = folder / 'sync_state.json'
        archive = folder / 'sample archive.mbox'
        box = mailbox.mbox(str(archive))
        mail = EmailMessage()
        mail['From'] = 'Test <test@example.com>'
        mail['Subject'] = '=1+1'
        mail['Date'] = 'Sun, 06 Sep 2026 12:00:00 +0000'
        mail['Message-ID'] = '<selftest@example.com>'
        mail.set_content('Offline test')
        box.add(mail)
        box.close()
        root = tk.Tk()
        root.withdraw()
        window = ParserWindow(root)
        def wait():
            deadline = time.monotonic() + 10
            while window.busy and time.monotonic() < deadline:
                root.update()
                time.sleep(.01)
            if window.busy:
                raise RuntimeError('UI operation timed out')
        try:
            wait()
            window._run(lambda: window.service.load_mbox(archive))
            wait()
            window.date_from.set('2026-09-05')
            window.date_to.set('2026-09-07')
            assert window.mode.get() == 'Date'
            window.search()
            wait()
            assert len(window.table.get_children()) == 1
            window.search()
            wait()
            assert len(window.service.results) == 1
            destination = folder / 'export.xlsx'
            window._run(lambda: window.service.export(window.rows, destination))
            wait()
            book = load_workbook(destination)
            assert book.active['C2'].value == '=1+1'
            assert book.active['C2'].data_type == 's'
            book.close()
            window._run(window._initialize)
            wait()
            assert len(window.service.results) == 1
            import multiprocessing
            from parserx.gmail import auth
            context = multiprocessing.get_context('spawn')
            incoming, outgoing = context.Pipe(duplex=False)
            process = context.Process(target=_idle_oauth, args=(outgoing,), daemon=True)
            process.start()
            outgoing.close()
            auth._cancel_sign_in.clear()
            auth.sign_in_active.set()
            def pending_login():
                try:
                    return auth._wait_for_login(process, incoming)
                finally:
                    auth.sign_in_active.clear()
            window._run(pending_login)
            root.after(400, window.cancel_login_button.invoke)
            wait()
            assert not process.is_alive()
            assert 'cancelled' in window.status.get().lower()
            assert not window.busy
            auth._cancel_sign_in.clear()
        finally:
            root.destroy()
