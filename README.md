# Parserx — desktop email parser

Personal desktop version for Windows: Gmail and MBOX metadata search, incremental updates, CSV persistence and Excel export.

## Start

Open `dist/Parserx.exe`. Python is not required for the executable.
For Gmail, keep your Google Desktop OAuth `credentials.json` beside the executable. Your existing local configuration has been copied into this personal build folder. Complete Google sign-in in your browser when requested.
For MBOX, no Google account is needed: Browse MBOX → select archive → enter a query → Search.

The interface is in English. Search modes retain their original names:
- `all`: sender and subject.
- `sender`: sender name/address.
- `subject`: subject.
- `date`: search only by From / To; the text query is ignored. Enter at least one date.
- From / To: YYYY-MM-DD, both dates inclusive, interpreted in the computer's local timezone. These fields also filter sender/subject/all searches. Leave either end blank for an open range. Clear Dates removes the date filter.
- Date fields apply to Search, not Load/Update/Sync or All Saved. Gmail filters by its message timestamp; MBOX uses the Date header, converted to local time. Malformed MBOX dates are skipped when a date range is active.
- Empty query: all loaded MBOX messages, or recent Gmail messages up to the Gmail limit.

## Gmail buttons

- **Sign in / Reconnect**: open Google sign-in without deleting token.json. Expired/revoked refresh tokens also trigger sign-in automatically on the next connection. The token is replaced only after successful authorization; cancelling keeps the old file.

- **Load Gmail**: load recent messages up to the limit and initialize the Update cursor.
- **Update Gmail**: retrieve newly added messages since the previous cursor. This does not mirror deletions or label changes.
- **Sync Gmail**: search the latest messages up to the limit for records absent from saved results. Increase the limit to inspect older messages.
- **All Saved**: show everything saved to CSV.
- **Export Table**: export every result in the current table, including pages that are not visible. Choose All Saved first to export all saved records.

Search results are saved automatically. Pages contain up to 100 rows. Background work keeps the window responsive; wait for the operation to finish before closing it. Browser sign-in has a three-minute timeout.

## Local data

`results.csv`, `sync_state.json`, `token.json` and the Google configuration live beside the executable (beside source files when running Python). The Data Folder button opens that folder. Excel uses the location chosen in the save dialog.

If Windows Controlled Folder Access blocks Parserx from saving under Documents, allow the exact `Parserx.exe` through Windows Security, as was done for the development Python. Keep the protection enabled.

This is a personal build, not a public OAuth release. Do not share the data folder: it contains your OAuth tokens and email results. Secrets are not embedded in the executable and remain excluded from Git.

## Development

Requires Python 3.11+ with Tkinter.

```powershell
python -m pip install -r requirements.txt
python gui.py
python -m unittest discover -s tests -v
python gui.py --self-test
.\build_exe.ps1
```

The build script accepts `-Python "C:\path\to\python.exe"` when Python is not on PATH. The old console entry point is still `python main.py`.
`Parserx.exe --self-test` runs a short offline GUI/MBOX/Excel/restart check with temporary synthetic data and returns exit code 0 on success. It does not connect to Gmail or alter personal data.

## Release scope

GUI and local offline workflows have automated checks. Live Gmail login/search/update and a manual visual check on the user's PC are still required before calling v1.0 final. SQLite, installers, auto-update and public OAuth distribution are outside this personal v1.0 scope.

Date filtering reference: https://developers.google.com/workspace/gmail/api/guides/filtering

Mode labels are All, Sender, Subject and Date. Entering either date automatically selects Date; clearing both restores the previous text mode. Date is absent from the dropdown while both fields are empty. With dates entered you can still choose Sender, Subject or All to combine text with the date range.
