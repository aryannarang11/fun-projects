from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent

BASE_URL = "https://www.football-data.co.uk/mmz4281"

COUNTRY_LEAGUE_MAPPING = {
    "England": "E0",
    "Spain": "SP1",
    "Germany": "D1",
    "Italy": "I1",
    "France": "F1",
}

MATCHDAY_DATA_FILE_PATH = Path(PROJECT_ROOT).joinpath("data", "all_matchday_data.csv")
PLOT_FILE_PATH = Path(PROJECT_ROOT).joinpath("data", "competitiveness_bubble_plot.png")

CORE_COLS = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]
ODDS_COLS = ["B365H", "B365D", "B365A"]
REQ_COLS = CORE_COLS + ODDS_COLS
