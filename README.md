# Parserx

A Windows console utility for searching email metadata from Gmail and Google Takeout MBOX archives.

## Features

- Gmail OAuth login with read-only access
- Search by sender, subject, date, or combined fields
- Load Google Takeout `.mbox` archives
- Incremental Gmail updates through the History API
- Find Gmail messages missing from local results
- CSV persistence and duplicate prevention
- Paginated console output
- Excel export

## Requirements

- Python 3.11+
- A Google OAuth Desktop client in `credentials.json`

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Run:

```powershell
python main.py
```

## Main commands

```text
/source gmail | mbox
/mode all | sender | subject | date
/load_gmail <number>
/load_mbox <path>
/update_gmail
/sync_gmail <number>
/list
/next
/prev
/page <number>
/export_excel
/stats
/help
/exit
```

## Build a Windows executable

Keep `credentials.json` beside `main.py`, then run:

```powershell
.\build_exe.ps1
```

The executable will be created at:

```text
dist\Parserx.exe
```

Local data files (`token.json`, `sync_state.json`, `results.csv`, and `results.xlsx`) are created beside the executable.

## Security

Never commit or share:

- `token.json`
- `credentials.json`
- `sync_state.json`
- exported mail archives or result files

If a token or OAuth secret has been exposed, revoke the token and rotate the OAuth client secret before distributing the program.
