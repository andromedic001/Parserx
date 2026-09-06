"""Offline packaged-app check: python gui.py --self-test (exit code 0 = pass)."""
import mailbox
import tempfile
import time
import tkinter as tk
from email.message import EmailMessage
from pathlib import Path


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
        finally:
            root.destroy()
