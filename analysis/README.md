# How a traffic cutoff changes a fare comparison

[Read the findings](https://docs.page/gusgordon/airport-pair-history-mcp/traffic-thresholds) · [Download the comparison table](https://github.com/gusgordon/airport-pair-history-mcp/releases/download/traffic-2026-q1/traffic.csv) · [Source fields and limitations](https://data.transportation.gov/Aviation/Consumer-Airfare-Report-Table-1a-All-U-S-Airport-P/tfrh-tu9e)

**Question.** For two U.S. city markets, how often would a rule excluding airport pairs with fewer than 50 daily passengers remove the lowest average fare?

**Q1 2026.** We found 710 city-market pairs in the extract. Of those, 571 had at least two reported airport pairs. The cutoff left the minimum unchanged in 439, raised it in 132 and left none empty. Among those 132, the median difference was **USD 52.15 each way**.

The rule removes some very small samples. The surviving fares can reflect different schedules, cabins and passenger mixes. The comparison cannot establish how much a traveler could save.

## Regenerate the table

In a checkout of the [study tag](https://github.com/gusgordon/airport-pair-history-mcp/tree/traffic-2026-q1), run this command from the project root. The script needs Python 3.11 or later and only the standard library.

```sh
uv run --no-project python analysis/traffic.py > traffic.csv
```

The script reads [three fixed extracts](https://github.com/gusgordon/airport-pair-history-mcp/blob/traffic-2026-q1/src/airport_pair_history_mcp/pairs.csv) of the U.S. Department of Transportation Domestic Airfare Consumer Report, Table 1a. See the [source snapshots](https://github.com/gusgordon/airport-pair-history-mcp#data-and-limitations) and [DOT methodology](https://www.transportation.gov/policy/aviation-policy/air-fare-information-consumers). The file contains 6,307 airport-pair observations from 2025-Q3, 2025-Q4 and 2026-Q1. The summary goes to standard error and the comparison table goes to standard output.

Within each quarter, group observations by the unordered pair of DOT city market identifiers. Keep groups with at least two rows before applying a traffic rule. Rank airport pairs on unrounded fares. For each group repeat the comparison at 10, 25, 50 and 100 average daily passengers, counting a pair exactly on the cutoff as eligible. Each city-market pair counts once per threshold per quarter.

## Check the output in SQL

Run this query in [DuckDB](https://duckdb.org/) beside `traffic.csv`. Subtract the unrounded means before calculating the median.

```sql
SELECT quarter, daily_minimum,
       count(*) AS comparisons,
       count(*) FILTER (WHERE outcome = 'same') AS unchanged,
       count(*) FILTER (WHERE outcome = 'higher') AS increased,
       count(*) FILTER (WHERE outcome = 'empty') AS missing,
       round(median(retained_mean_usd - initial_mean_usd)
             FILTER (WHERE outcome = 'higher'), 2) AS median_rise
FROM read_csv_auto('traffic.csv')
WHERE daily_minimum = 50
GROUP BY quarter, daily_minimum
ORDER BY quarter;
```

| Quarter | Comparisons | Unchanged | Increased | Empty | Median rise, USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2025-Q3 | 579 | 462 | 117 | 0 | 38.55 |
| 2025-Q4 | 569 | 452 | 117 | 0 | 45.30 |
| 2026-Q1 | 571 | 439 | 132 | 0 | 52.15 |

The set of markets can change each quarter. Across all three, the output has 1,719 city-market comparisons at each of four cutoffs, giving 6,876 rows. Filter to one quarter and one cutoff for a cross-section.

## Read one row

For `2026-Q1`, filter to markets `32337` and `32457` and a minimum of `50`. These are Indianapolis and the San Francisco area. Use [airport codes](https://ignav.com/docs/airports) to compare individual airports for [a future travel date](https://ignav.com/docs/solutions/fare-analytics#airport-history). Market IDs belong to the DOT dataset.

| Field | Interpretation |
| --- | --- |
| `market_1`, `market_2` | Ordered by market ID so that reverse directions share one row. Codes in the pair fields follow this order. |
| `reported_pairs`, `eligible_pairs` | Three reported airport pairs, two retained. |
| `initial_pair`, `initial_mean_usd`, `initial_daily_passengers` | IND-OAK, 267.0818076, 47.94444444. |
| `retained_pair`, `retained_mean_usd`, `retained_daily_passengers` | IND-SFO, 325.2255813, 312.0333333. These fields are blank for an empty comparison. |
| `increase_usd` | 58.14. Rounded to the nearest cent after subtraction. Blank for an empty comparison. |
| `outcome` | `higher` here. `same` means that the minimum stayed the same. `empty` means that no pair met the cutoff. |

The minimum describes an average across reported tickets, both travel directions combined. It says nothing about whether a flight operates today.
