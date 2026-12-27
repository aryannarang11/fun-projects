# This file contains functions to retrieve football data from https://football-data.co.uk/,
# create the league tables after a specific number of matchdays, and calculate and visualize
# competitiveness statistics for each country and season.

import csv
from pathlib import Path

import pandas as pd
import requests

from football_league_competitiveness.config import (
    BASE_URL,
    COUNTRY_LEAGUE_MAPPING,
    MATCHDAY_DATA_FILE_PATH,
    ODDS_COLS,
    PLOT_FILE_PATH,
    REQ_COLS,
)


def get_football_data(country: str, season: str) -> pd.DataFrame:
    """Retrieve football data for a specific country and season."""

    league_code = COUNTRY_LEAGUE_MAPPING.get(country)
    if not league_code:
        raise ValueError(
            f"Country '{country}' is not supported. Please choose from {list(COUNTRY_LEAGUE_MAPPING.keys())}."
        )
    if len(season) != 4:
        raise ValueError("Season must be a 4-digit string, e.g., '2526'.")

    full_url = f"{BASE_URL}/{season}/{league_code}.csv"

    print(full_url)

    try:
        df = pd.read_csv(full_url, usecols=lambda c: c in REQ_COLS)
        return df
    except pd.errors.ParserError as e:
        if "fields in line" not in str(e):
            raise
        print(
            f"ParserError encountered for {country} {season}. Attempting to handle inconsistent row lengths."
        )
        df = _load_ragged_csv(full_url, REQ_COLS)
        print(f"Successfully loaded {country} {season} using fallback parser.")
        return df


def _load_ragged_csv(url: str, cols: list[str]) -> pd.DataFrame:
    """Fallback loader for historical football-data CSVs with malformed rows or duplicate trailing headers."""
    resp = requests.get(url)
    resp.raise_for_status()
    reader = csv.reader(resp.content.decode("latin-1").splitlines())
    header = next(reader)

    # Map only the requested columns that exist in this file to their integer positions
    col_idx = {col: header.index(col) for col in cols if col in header}

    rows = []
    for row in reader:
        if not any(cell.strip() for cell in row):
            continue
        rows.append({col: row[i] if i < len(row) else "" for col, i in col_idx.items()})

    return pd.DataFrame(rows)


def create_season_list(start_season: str, end_season: str) -> list:
    """Create a list of seasons from start_season to end_season."""
    if len(start_season) != 4 or len(end_season) != 4:
        raise ValueError("Seasons must be 4-digit strings, e.g., '2526'.")

    start_year = int(start_season[:2])
    end_year = int(end_season[:2])

    if start_year > end_year:
        raise ValueError("start_season must be less than or equal to end_season.")

    seasons = []
    for year in range(start_year, end_year + 1):
        next_year = (year + 1) % 100
        season_str = f"{year:02d}{next_year:02d}"
        seasons.append(season_str)

    return seasons


def create_parsed_data_file(countries: list, seasons: list, output_file: Path) -> None:
    """Create a CSV file containing parsed football data for specified countries and seasons."""
    all_data = pd.DataFrame()

    for country in countries:
        for season in seasons:
            try:
                data = get_football_data(country, season)
                data.insert(0, "Country", country)
                data.insert(1, "Season", season)
                all_data = pd.concat([all_data, data], ignore_index=True)
            except Exception as e:
                print(f"Error retrieving data for {country} {season}: {e}")

    all_data.to_csv(output_file, index=False)
    print(f"Parsed data saved to {output_file}")


# %%
def load_all_matchday_data() -> pd.DataFrame:
    """Load the all_matchday_data.csv file into a DataFrame."""
    try:
        df = pd.read_csv(MATCHDAY_DATA_FILE_PATH, dtype={"Season": str})
        return df
    except FileNotFoundError:
        raise FileNotFoundError(
            f"File {MATCHDAY_DATA_FILE_PATH} not found. Please ensure the file exists."
        )


def get_draw_rate_by_country() -> pd.DataFrame:
    """Calculate the draw rate for each country based on the loaded matchday data."""
    df = load_all_matchday_data()
    draw_rate_df = (
        df.groupby("Country")["FTR"]
        .apply(lambda x: (x == "D").sum() / len(x))
        .reset_index(name="DrawRate")
    )
    return draw_rate_df


def create_tables_at_gw(games_played: int) -> pd.DataFrame:
    """Create a league table after a specified matchday for a given country and season."""

    df = load_all_matchday_data()
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df["match_id"] = df.index

    # Creating Home Team Table
    home_df = df.copy()
    home_df = home_df.rename(
        columns={
            "HomeTeam": "Team",
            "AwayTeam": "Opponent",
            "FTHG": "GF",
            "FTAG": "GA",
        }
    )
    home_df["Pts"] = home_df["FTR"].map({"H": 3, "D": 1, "A": 0})
    home_df["IsHome"] = True

    # Creating Away Team Table
    away_df = df.copy()
    away_df = away_df.rename(
        columns={
            "HomeTeam": "Opponent",
            "AwayTeam": "Team",
            "FTHG": "GA",
            "FTAG": "GF",
        }
    )
    away_df["Pts"] = away_df["FTR"].map({"H": 0, "D": 1, "A": 3})
    away_df["IsHome"] = False

    # Combine both tables, sort correctly, and add GD column
    all_match_participants = pd.concat([home_df, away_df], ignore_index=False)
    all_match_participants = all_match_participants.sort_values(
        ["Country", "Season", "Date", "match_id", "IsHome"],
        ascending=[True, True, True, True, False],
    ).reset_index(drop=True)
    all_match_participants["GD"] = (
        all_match_participants["GF"] - all_match_participants["GA"]
    )

    # Adding Game Week column
    all_match_participants["GW"] = (
        all_match_participants.groupby(["Country", "Season", "Team"]).cumcount() + 1
    )

    # Limiting matches to <= matchday
    all_match_participants_le_gw = all_match_participants.query("GW <= @games_played")

    league_tables = (
        all_match_participants_le_gw.groupby(["Country", "Season", "Team"])
        .agg({"GW": "max", "Pts": "sum", "GF": "sum", "GA": "sum", "GD": "sum"})
        .sort_values(
            by=["Country", "Season", "Pts", "GD", "GF"],
            ascending=[True, True, False, False, False],
        )
        .reset_index()
        .rename(columns={"GW": "GP"})
    )

    return league_tables


def calculate_competitiveness_stats(
    games_played: int, top_k_value: int = 5
) -> pd.DataFrame:
    """Calculate competitiveness statistics for each country and season.
    The following metrics are used:
    - Noll-Scully ratio: ratio of actual standard deviation of points per game (PPG) to the ideal SD of PPG for an perfectly balanced league.
    - Top-k concentration ratio: ratio of points earned by the top k teams to sum of all points earned by all teams.
    - Brier score: mean squared error between BET365 implied probabilities and actual outcomes.
    """

    matchday_data_df = load_all_matchday_data()
    tables_df = create_tables_at_gw(games_played=games_played)
    draw_rate_df = get_draw_rate_by_country()

    # Noll-Scully Ratio Calculation
    tables_df["PPG"] = tables_df["Pts"] / tables_df["GP"]

    d = draw_rate_df["DrawRate"]
    draw_rate_df["SD_1_game"] = (2.25 - 2 * d - (d**2) / 4) ** 0.5
    SD_1_game_dict = dict(zip(draw_rate_df["Country"], draw_rate_df["SD_1_game"]))

    tables_df["PPG_NSR"] = tables_df.groupby(["Country", "Season"])["PPG"].transform(
        "std"
    ) / (tables_df["Country"].map(SD_1_game_dict) / (tables_df["GP"] ** 0.5))

    # Top-k Concentration Ratio Calculation
    tables_df["Rank"] = tables_df.groupby(["Country", "Season"])["Pts"].rank(
        ascending=False
    )
    tables_df["Top_k_Pts"] = tables_df.groupby(["Country", "Season"])["Pts"].transform(
        lambda x: x.nlargest(top_k_value).sum()
    )
    tables_df["Total_Pts"] = tables_df.groupby(["Country", "Season"])["Pts"].transform(
        "sum"
    )
    tables_df["Top_k_Concentration_Ratio"] = (
        tables_df["Top_k_Pts"] / tables_df["Total_Pts"]
    )
    tables_df["Top_k_excess_CR"] = tables_df["Top_k_Concentration_Ratio"] - (
        top_k_value
        / tables_df.groupby(["Country", "Season"])["Team"].transform("count")
    )

    # Brier Score Calculation
    Prob_columns = ["P_H", "P_D", "P_A"]
    matchday_data_df[Prob_columns] = 1 / matchday_data_df[ODDS_COLS]
    matchday_data_df["vig"] = matchday_data_df[Prob_columns].sum(axis=1)
    matchday_data_df[Prob_columns] = matchday_data_df[Prob_columns].div(
        matchday_data_df["vig"], axis=0
    )
    matchday_data_df = pd.get_dummies(
        matchday_data_df, columns=["FTR"], prefix="O", drop_first=False
    )
    matchday_data_df["squared_error"] = (
        (matchday_data_df["P_H"] - matchday_data_df["O_H"]) ** 2
        + (matchday_data_df["P_D"] - matchday_data_df["O_D"]) ** 2
        + (matchday_data_df["P_A"] - matchday_data_df["O_A"]) ** 2
    )
    brier_score_df = (
        matchday_data_df.groupby(["Country", "Season"])["squared_error"]
        .mean()
        .reset_index(name="Brier_Score")
    )

    print(brier_score_df)

    stats_summary = (
        tables_df[
            [
                "Country",
                "Season",
                "PPG_NSR",
                "Top_k_Concentration_Ratio",
                "Top_k_excess_CR",
            ]
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    stats_summary = stats_summary.merge(
        brier_score_df, on=["Country", "Season"], how="left"
    )
    return stats_summary


def plot_competitiveness_stats(stats_summary: pd.DataFrame) -> None:
    """Plot competitiveness statistics for each country and season."""
    import matplotlib.pyplot as plt
    import plotly.express as px
    import seaborn as sns

    plot_df = stats_summary.sort_values(["Country", "Season"])

    fig = px.scatter_3d(
        plot_df,
        x="PPG_NSR",
        y="Top_k_excess_CR",
        z="Brier_Score",
        color="Country",
        hover_name="Season",
        hover_data={
            "Country": True,
            "PPG_NSR": ":.3f",
            "Top_k_excess_CR": ":.3f",
            "Brier_Score": ":.3f",
        },
        labels={
            "PPG_NSR": "League Inequality<br>(PPG NSR, ↓ = More Equal)",
            "Top_k_excess_CR": "Top-5 Excess Pts Share<br>(↓ = Less Top-Heavy)",
            "Brier_Score": "Unpredictability<br>(Brier, ↑ = More Upsets)",
        },
        title="Big 5 Football Competitiveness (2002/03–2026/27)",
        opacity=0.85,
    )

    fig.update_traces(marker=dict(size=5, line=dict(width=0.5, color="white")))
    fig.update_layout(
        margin=dict(l=0, r=0, b=0, t=40),
        legend_title_text="League",
    )
    fig.show(renderer="browser")

    plt.figure(figsize=(10, 6))
    ax = sns.scatterplot(
        data=plot_df,
        x="PPG_NSR",
        y="Brier_Score",
        size="Top_k_excess_CR",
        hue="Country",
        sizes=(20, 200),
        alpha=0.35,
    )

    # (country, season): (x distance, y distance, text)
    labels = {
        ("England", "2627"): (0, 22, "England 26/27"),
        ("France", "2627"): (0, 22, "France 26/27"),
        ("Germany", "2627"): (0, 22, "Germany 26/27"),
        ("Italy", "2627"): (45, 12, "Italy 26/27"),
        ("Spain", "2627"): (-35, -35, "Spain 26/27"),
        ("England", "0304"): (140, 40, "Arsenal Invincibles (03/04)"),
        ("England", "1516"): (30, 32, "Leicester Champions (15/16)"),
        ("England", "1718"): (-50, -28, "Man City Centurions (17/18)"),
        ("England", "1819"): (-10, -22, "Man City 98, Liverpool 97 (18/19)"),
        ("England", "1920"): (30, 85, "Liverpool 99 pts (19/20)"),
        ("Italy", "1718"): (-20, 25, "Juventus 95, Napoli 91 (17/18)"),
        ("Italy", "2223"): (20, 22, "Napoli Champions (22/23)"),
        ("Germany", "2324"): (55, -20, "Leverkusen unbeaten (23/24)"),
        ("France", "1011"): (25, -25, "Lille Champions (10/11)"),
        ("France", "0708"): (-45, 12, "Lyon 7th consecutive title (07/08)"),
    }

    # Draw the labeled bubbles again on top, so that other bubbles do not hide them
    is_labeled = [key in labels for key in zip(plot_df["Country"], plot_df["Season"])]
    labeled_df = plot_df[is_labeled]
    sns.scatterplot(
        data=labeled_df,
        x="PPG_NSR",
        y="Brier_Score",
        size="Top_k_excess_CR",
        hue="Country",
        hue_order=plot_df["Country"].unique(),
        sizes=(20, 200),
        size_norm=(plot_df["Top_k_excess_CR"].min(), plot_df["Top_k_excess_CR"].max()),
        edgecolor="black",
        legend=False,
        ax=ax,
    )

    for row in labeled_df.itertuples():
        ax.annotate(
            f"{labels[(row.Country, row.Season)][2]}",
            xy=(row.PPG_NSR, row.Brier_Score),  # the bubble
            xytext=labels[(row.Country, row.Season)][:2],  # the label
            textcoords="offset points",
            ha="center",
            fontsize=8,
            bbox={
                "boxstyle": "round,pad=0.2",
                "facecolor": "white",
                "edgecolor": "none",
                "alpha": 0.8,
            },
            arrowprops={"arrowstyle": "-", "color": "black"},  # the line between them
        )
    # Space for the labels at the edges
    ax.set_xlim(0.95, 2.25)
    ax.set_ylim(0.51, 0.64)
    plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left", borderaxespad=0)
    plt.xlabel("League Inequality (PPG NSR, ↓ = More Equal)")
    plt.ylabel("Unpredictability (Brier, ↑ = More Upsets)")
    plt.title("Competitiveness in Top 5 European Leagues")

    plt.tight_layout()
    plt.savefig(PLOT_FILE_PATH, dpi=300, bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    # Example usage

    # try:
    #     create_parsed_data_file(
    #         countries=["England", "Spain", "Germany", "Italy", "France"],
    #         seasons=create_season_list("0203", "2627"),
    #         output_file=MATCHDAY_DATA_FILE_PATH,
    #     )
    # except Exception as e:
    #     print(f"Error: {e}")

    stats_summary = calculate_competitiveness_stats(games_played=16)
    plot_competitiveness_stats(stats_summary)

# %%
