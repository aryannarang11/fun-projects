# Football League Competitiveness

Which of the top 5 European football leagues is the most competitive, and does that change with time?

This project compares England, France, Germany, Italy, and Spain across 25 seasons, from 2002/03 to 2026/27. It measures how equal the teams are, how much the top teams dominate, and how difficult the results are to predict.

![Bubble plot of inequality and unpredictability for each league season](data/competitiveness_bubble_plot.png)

*Each bubble is one league season. The top left is the most competitive: equal teams and unpredictable results. The bottom right is the least competitive. A larger bubble (`Top_k_excess_CR`) means that the top 5 teams have a larger share of the points.*

## Conclusions

The 2026/27 season is not complete. Its results use matches up to 21 December 2026.

**1. France was the most competitive league, and Italy was the least equal.** These are the averages for the 24 complete seasons:

| League | Inequality (NSR) | Top-5 excess points share | Unpredictability (Brier) |
|---|---|---|---|
| France | **1.39** | **0.104** | **0.600** |
| Germany | 1.51 | 0.122 | 0.592 |
| Spain | 1.54 | 0.125 | 0.576 |
| England | 1.55 | 0.122 | 0.572 |
| Italy | 1.65 | 0.130 | 0.573 |

Bold shows the most competitive value. England and Italy are almost equal for predictability.

**2. All five leagues became less equal.** The average inequality increased from 1.45 (2002/03 to 2009/10) to 1.61 (2018/19 to 2025/26). Results also became a little easier to predict: the average Brier score decreased from 0.593 to 0.578.

**3. This season, England is different from Italy and Spain.** Of its 25 seasons, England has its 5th most equal and its 2nd least predictable. Italy and Spain each have one of their five least equal seasons, and their 3rd most predictable.

**4. One dominant champion does not make a full league predictable.** Lyon won a 7th consecutive title in 2007/08, but that season has the highest Brier score of all 125. The metrics measure the full league, not only the race for the title.

**5. The famous title races were in unequal leagues.** Italy 2017/18 (Juventus 95 points, Napoli 91) is the least equal and most predictable season in the data. England 2018/19 (Manchester City 98, Liverpool 97) is the 3rd least equal and 2nd most predictable. A close race at the top can hide a large distance to the other teams.

## Metrics

| Metric | What it measures | More competitive |
|---|---|---|
| **Noll-Scully ratio (NSR)** | The spread of points per game, divided by the spread expected if all teams were equal. A value of 1 is the spread that chance alone would give. | Lower |
| **Top-5 excess points share** | The share of all points that the top 5 teams have, minus the share they would have if all teams were equal. This adjusts for the number of teams in the league. | Lower |
| **Brier score** | The error between the Bet365 probabilities (with the bookmaker margin removed) and the actual results. | Higher |

The first two metrics use the first 16 games of each team, so that the current season can be compared with earlier seasons.

## Limits

- **The periods are different.** The Brier score uses all the matches in a season, but the other two metrics use only the first 16 games. Thus, they do not include what occurred later in the season.
- **Some teams have fewer games.** In 2026/27, the French and German teams had played only 14 games.
- **The first two metrics are very similar.** Their correlation is 0.92, so they are not independent evidence.
- **The Brier score also depends on the bookmaker.** Better odds decrease the score, even if the league does not change.

## Run the project

You need [uv](https://docs.astral.sh/uv/) and Python 3.14 or later.

```bash
uv sync
uv run python src/football_league_competitiveness/football_data_analysis.py
```

The script opens an interactive 3D plot in your browser, saves the bubble plot to `data/`, and shows it in a window.

The match data is in `data/all_matchday_data.csv`. To download it again, remove the comment marks from the `create_parsed_data_file` block at the end of the script.

## Data source

The match results and Bet365 odds are from [football-data.co.uk](https://www.football-data.co.uk/).
