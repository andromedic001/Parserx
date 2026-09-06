# Parserx

Windows desktop application for Gmail and MBOX metadata search.

## Run

Open `dist/Parserx.exe`. Keep it inside this project folder: source and executable share the same configuration and data.

- `config/credentials.json`: Google Desktop OAuth client configuration.
- `data/token.json`: current Google login, written after successful sign-in.
- `data/results.csv`: saved Gmail and MBOX results.
- `data/sync_state.json`: incremental Gmail update cursor.
- `exports/`: exported files. The save dialog can select another location.

These private folders are excluded from Git. The original versions were backed up before reorganization. There is one active credentials file and one active token file.

## Gmail login

Click **Sign in / Reconnect** and complete sign-in in your browser. If you close the browser page, click **Cancel Sign-in** in Parserx. The browser does not notify Parserx when its tab closes. Closing the Parserx window during sign-in also cancels the pending login. A timeout ends unattended attempts. Cancelling does not replace the existing token.

## Search

Browse MBOX loads an archive. Choose Gmail or MBOX, enter a query, then Search.
Modes are All (sender and subject), Sender, Subject and Date.
From / To use YYYY-MM-DD, inclusive, in the computer's local timezone. Entering a date selects Date; clearing both restores the previous mode. You can select Sender/Subject/All again to combine text with dates. Date mode ignores the text query.

A blank query matches all messages in the date range, or all messages when there is no date restriction. Gmail limit caps retrieved matches. Date fields apply to Search only. Invalid MBOX date headers are skipped when filtering by date.

## Buttons

- Load Gmail: save recent messages up to Gmail limit and initialize the Update cursor; ignores search filters.
- Update Gmail: save newly added messages since the cursor; does not mirror deletions or labels.
- Sync Gmail: find missing saved messages among the most recent Gmail limit messages.
- All Saved: show all results already saved from both sources, without a network request or current filters.
- Export Table: export the entire current result table, including all pages.
- Data Folder: open the shared data folder.

## Source layout

- `gui.py`, `main.py`: small desktop and console launchers.
- `parserx/ui/`: window behavior, layout, background tasks, console output and pagination.
- `parserx/gmail/`: authentication, message retrieval, history synchronization and quota control.
- `parserx/mbox/`: MBOX loading and text search.
- `parserx/search/`: date filtering.
- `parserx/storage/`: CSV and synchronization-state persistence.
- `parserx/export/`: Excel export.
- `parserx/service.py`: application operations connecting the interface and modules.
- `parserx/paths.py`: shared file locations.
- `tests/`: automated regression checks.
- `docs/`: development and release notes.

## Development

Python 3.11+ with Tkinter:

```powershell
python -m pip install -r requirements-lock.txt
python gui.py
python -m unittest discover -s tests -v
python gui.py --self-test
.\build_exe.ps1
```

`build_exe.ps1 -Python "C:\path\to\python.exe"` selects a specific Python installation.
`dist/Parserx.exe --self-test` checks synthetic MBOX data, export, reload and cancellation of a waiting subprocess. It does not access Gmail or alter personal data.

This is a personal build; public OAuth distribution is outside the current scope.

Delete Selected removes selected rows from local saved results after confirmation. Select multiple rows with Ctrl or Shift. Gmail and MBOX messages remain intact; searching or syncing may add the results again.
