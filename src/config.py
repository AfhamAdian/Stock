"""Paths and settings used by all scripts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "Dhaka Stock Exchange End-of-Day Financial Dataset"
ADJUSTED_DIR = DATASET / "Company Separated Adjusted Data"
METADATA = DATASET / "metadata" / "company_metadata.csv"

DATA = ROOT / "data"
CALENDAR_FILE = DATA / "dse_calendar.csv"      # all DSE trading days
RANK_FILE = DATA / "top100.csv"                # ranking table
RAW_DIR = DATA / "top100_raw"                  # copied CSV files, not changed
CLEAN_DIR = DATA / "top100_clean"              # preprocessed CSV files
TOP100_MD = ROOT / "Top100.md"

LOOKBACK = 400        # default number of past candles
PRED_LEN = 5          # days to predict
N_TEST_WEEKS = 52     # test weeks (back from the end of the data)
FLOOR_MIN_DAYS = 5    # same close for this many days in a row = floor region

# Folders
KRONOS_CODE = ROOT / "external" / "Kronos"     # git clone of shiyu-coder/Kronos
MODELS_DIR = ROOT / "models"                   # downloaded weights
RESULTS_DIR = ROOT / "results"                 # one folder per run
LEADERBOARD_MD = ROOT / "Leaderboard.md"

# Paper trading
BROKER_FEE = 0.004    # 0.4% on each buy and on each sell (no slippage)
N_STOCKS = 10         # benchmark: top N stocks from data/top100.csv
