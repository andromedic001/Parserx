"""Project paths shared by source launches and the portable executable."""
import sys
from pathlib import Path


def application_directory():
    if getattr(sys, 'frozen', False):
        folder = Path(sys.executable).resolve().parent
        return folder.parent if folder.name == 'dist' else folder
    return Path(__file__).resolve().parent.parent


APP_DIR = application_directory()
CONFIG_DIR = APP_DIR / 'config'
DATA_DIR = APP_DIR / 'data'
EXPORT_DIR = APP_DIR / 'exports'
RESULTS_CSV_FILE = DATA_DIR / 'results.csv'
RESULTS_XLSX_FILE = EXPORT_DIR / 'results.xlsx'
SYNC_STATE_FILE = DATA_DIR / 'sync_state.json'
TOKEN_FILE = DATA_DIR / 'token.json'
CREDENTIALS_FILE = CONFIG_DIR / 'credentials.json'
