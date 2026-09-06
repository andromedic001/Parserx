"""Parserx desktop UI. Network and file work stays off the Tk event loop."""
from __future__ import annotations

import os
import queue
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from parserx.paths import APP_DIR
from parserx.service import ParserService
from parserx.ui.tasks import start_task
from parserx.ui.layout import build_layout
from parserx.gmail.auth import sign_in_active, cancel_sign_in, SignInCancelled


class ParserWindow:
    PAGE_SIZE = 100

    def __init__(self, root):
        self.root = root
        root.title("Parserx — Mail and Archives")
        root.geometry("1100x720")
        root.minsize(900, 620)
        style = ttk.Style(root)
        if 'vista' in style.theme_names():
            style.theme_use('vista')
        style.configure('Treeview', rowheight=28)
        style.configure('Title.TLabel', font=('Segoe UI', 22, 'bold'))
        self.events = queue.Queue()
        self.busy = False
        self._close_when_idle = False
        self.service = None
        self.rows = []
        self.page = 0
        self.source = tk.StringVar(value='MBOX')
        self.mode = tk.StringVar(value='All')
        self._previous_mode = 'All'
        self._had_dates = False
        self.query = tk.StringVar()
        self.limit = tk.StringVar(value='100')
        self.date_from = tk.StringVar()
        self.date_to = tk.StringVar()
        self.mbox_path = tk.StringVar(value='No archive selected')
        self.status = tk.StringVar(value='Loading saved results…')
        self.page_label = tk.StringVar()
        self.controls = []
        self._build()
        self.date_from.trace_add('write', self._dates_changed)
        self.date_to.trace_add('write', self._dates_changed)
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(80, self._poll)
        self._run(self._initialize)

    def _initialize(self):
        self.service = ParserService()
        return self.service.results.copy(), f"Saved messages: {len(self.service.results)}"

    def _button(self, parent, text, command, **pack):
        button = ttk.Button(parent, text=text, command=command)
        button.pack(side='left', padx=(0, 8), **pack)
        self.controls.append((button, 'normal'))
        return button

    def _build(self):
        build_layout(self)

    def _run(self, operation):
        if self.busy:
            return
        self.busy = True
        self.status.set('Working… If prompted, complete Google sign-in in your browser.')
        for widget, _ in self.controls:
            widget.configure(state='disabled')
        self.progress.start(12)

        start_task(operation, self.events)

    def _poll(self):
        # Tk is only touched on the main thread, including status updates.
        for _ in range(100):
            try:
                kind, payload = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == 'progress':
                self.status.set(payload)
                continue
            self.busy = False
            self.progress.stop()
            for widget, state in self.controls:
                widget.configure(state=state)
            if kind == 'done':
                rows, status = payload
                if rows is not None:
                    self.rows = list(rows)
                    self.page = 0
                self.status.set(status)
            else:
                text = str(payload)
                if getattr(getattr(payload, 'resp', None), 'status', None) == 404:
                    text = 'Gmail history has expired. Click Load Gmail, then Sync Gmail to find missing messages.'
                elif 'invalid_grant' in text:
                    text = 'Google access has expired or was revoked. Click Sign in / Reconnect, then repeat the operation.'
                if isinstance(payload, SignInCancelled):
                    self.status.set(text)
                else:
                    self.status.set('Operation did not complete.')
                    messagebox.showerror('Parserx', text, parent=self.root)
            self.render()
            if self._close_when_idle:
                self.root.destroy()
                return
        self.cancel_login_button.configure(state='normal' if sign_in_active.is_set() else 'disabled')
        self.root.after(80, self._poll)

    def render(self):
        self.table.delete(*self.table.get_children())
        start = self.page * self.PAGE_SIZE
        for index, row in enumerate(self.rows[start:start + self.PAGE_SIZE], start=start):
            self.table.insert('', 'end', iid=str(index), values=[row.get(key, '') for key in ('sender', 'email', 'subject', 'date')])
        pages = max(1, (len(self.rows) + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        self.page_label.set(f'Page {self.page + 1} / {pages} · results: {len(self.rows)}')
        self.previous.configure(state='normal' if self.page > 0 and not self.busy else 'disabled')
        self.next.configure(state='normal' if self.page + 1 < pages and not self.busy else 'disabled')
        self.update_delete_button()

    def update_delete_button(self, event=None):
        enabled = not self.busy and bool(self.table.selection())
        self.delete_button.configure(state='normal' if enabled else 'disabled')

    def delete_selected(self):
        if self.busy or self.service is None:
            return
        selected = [self.rows[int(item)] for item in self.table.selection()]
        if not selected:
            return
        confirmed = messagebox.askyesno(
            'Delete saved results',
            f'Delete {len(selected)} selected saved result(s)?\n\n'
            'This removes them from local saved results only. Gmail messages and MBOX files will not be changed.\n'
            'Searching or syncing again may add these results back.',
            parent=self.root, default='no',
        )
        if confirmed:
            visible = self.rows.copy()
            self._run(lambda: self.service.delete_selected(selected, visible))

    def move_page(self, delta):
        target = self.page + delta
        if not self.busy and 0 <= target <= max(0, (len(self.rows) - 1) // self.PAGE_SIZE):
            self.page = target
            self.render()

    def _limit(self):
        try:
            value = int(self.limit.get())
            if value < 1:
                raise ValueError
            return value
        except ValueError:
            messagebox.showerror('Parserx', 'Gmail limit must be a whole number greater than zero.', parent=self.root)
            return None

    def browse(self):
        if self.busy:
            return
        path = filedialog.askopenfilename(parent=self.root, title='Select an MBOX archive', filetypes=[('MBOX', '*.mbox *.mbx'), ('All files', '*.*')])
        if path:
            self.source.set('MBOX')
            self.mbox_path.set(path)
            self.service.mbox_messages = None
            self._run(lambda: self.service.load_mbox(path))

    def search(self):
        if self.busy or self.service is None:
            return
        source, text, mode = self.source.get(), self.query.get().strip(), self.mode.get().lower()
        limit = self._limit() if source == 'Gmail' else 100
        if limit is not None:
            start, end = self.date_from.get(), self.date_to.get()
            self._run(lambda: self.service.search(source, text, mode, limit, start, end))

    def _dates_changed(self, *_):
        has_dates = bool(self.date_from.get().strip() or self.date_to.get().strip())
        self.mode_box.configure(values=['All', 'Sender', 'Subject'] + (['Date'] if has_dates else []))
        if has_dates and not self._had_dates:
            self._previous_mode = self.mode.get()
            self.mode.set('Date')
        elif not has_dates and self.mode.get() == 'Date':
            self.mode.set(self._previous_mode)
        self._had_dates = has_dates

    def clear_dates(self):
        if not self.busy:
            self.date_from.set('')
            self.date_to.set('')

    def reconnect(self):
        if not self.busy and self.service is not None:
            self._run(self.service.reconnect_gmail)

    def gmail_action(self, name):
        if self.busy or self.service is None:
            return
        limit = self._limit() if name != 'update_gmail' else None
        if name != 'update_gmail' and limit is None:
            return
        self.source.set('Gmail')
        operation = getattr(self.service, name)
        self._run(operation if name == 'update_gmail' else lambda: operation(limit))

    def show_saved(self):
        if not self.busy and self.service is not None:
            self.rows = self.service.results.copy()
            self.page = 0
            self.status.set(f'All saved messages: {len(self.rows)}')
            self.render()

    def export(self):
        if self.busy:
            return
        if not self.rows:
            messagebox.showinfo('Parserx', 'There are no results to export.', parent=self.root)
            return
        path = filedialog.asksaveasfilename(parent=self.root, title='Export all results in the current table', initialfile='results.xlsx', defaultextension='.xlsx', filetypes=[('Excel', '*.xlsx')])
        if path:
            rows = self.rows.copy()
            self._run(lambda: self.service.export(rows, path))

    def close(self):
        if self.busy and sign_in_active.is_set():
            self._close_when_idle = True
            cancel_sign_in()
            self.status.set('Cancelling Google sign-in…')
            return
        if self.busy:
            messagebox.showinfo('Parserx', 'Please wait for the operation to finish. If Google sign-in is open, complete it in your browser.', parent=self.root)
            return
        self.root.destroy()


def run():
    root = tk.Tk()
    ParserWindow(root)
    root.mainloop()
