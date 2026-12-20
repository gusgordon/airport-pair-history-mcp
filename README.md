# U.S. airport pair history for MCP

Which airports are worth checking on a trip? This read-only [Model Context Protocol](https://modelcontextprotocol.io/) server compares historical fares when you can change airports at either end. It runs over stdio with 6,307 observations from the U.S. Department of Transportation. After installation it works offline. No API keys or traveler records are needed.

[Download version 1.0.0](https://github.com/gusgordon/airport-pair-history-mcp/releases/tag/v1.0.0) · [Source data](https://data.transportation.gov/Aviation/Consumer-Airfare-Report-Table-1a-All-U-S-Airport-P/tfrh-tu9e) · [Try the interactive fare grid](https://gusgordon.github.io/us-airport-fare-gaps/pairs/#2026-Q1-ORD-DAL)

## An example between Chicago and Dallas

> Starting with ORD and DAL, compare nearby airport pairs for the first quarter of 2026. Did either single change lower the average?

| Chicago airport | Dallas Love Field (DAL) | Dallas Fort Worth (DFW) |
| --- | ---: | ---: |
| O’Hare (ORD) | $172.11 | $236.63 |
| Midway (MDW) | $200.76 | **$132.95** |

Changing only the Chicago airport raised the average. So did changing only the Dallas airport. Changing both lowered the average by **$39.16 each way**. These are historical means across different tickets, including both travel directions. Check fares, schedules and ground transport for your own dates.

## Connect a client

The [official MCP Registry entry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.gusgordon%2Fairport-pair-history-mcp/versions/latest) and [server.json](server.json) identify the same bundle. For clients that use the registry, look up `io.github.gusgordon/airport-pair-history-mcp` and select version 1.0.0. The registry metadata includes the SHA-256 checksum.

Install [uv](https://docs.astral.sh/uv/) and Git. For a desktop client that accepts an `mcpServers` configuration, use the pinned release.

```json
{
  "mcpServers": {
    "airport-history": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/gusgordon/airport-pair-history-mcp.git@v1.0.0",
        "airport-pair-history-mcp"
      ]
    }
  }
}
```

The first run downloads code and dependencies. Clients that support the MCPB 0.4 uv runtime can also use the [desktop bundle](https://github.com/gusgordon/airport-pair-history-mcp/releases/download/v1.0.0/airport-pair-history.mcpb). The Python wheel, source code and bundle include the same data. This server starts a local process, opens no network listener and needs no user files.

### Gemini CLI

With [uv](https://docs.astral.sh/uv/) on your path, install the extension from the versioned release.

```sh
gemini extensions install https://github.com/gusgordon/airport-pair-history-mcp --ref gemini-v1.0.0
gemini extensions list
```

Review the local command in [gemini-extension.json](gemini-extension.json). Restart Gemini CLI and check `/mcp`. Use one installation method per client to avoid duplicate tools. The extension starts the same three local tools and includes an [airport transfer skill](skills/airport-transfer-break-even/SKILL.md). First setup downloads Python dependencies. The server runs offline, but your assistant may send prompts and results to its model provider.

> For two people flying one way, would $55 more for a shared ride erase the 2026-Q1 fare difference between ORD–DAL and MDW–DFW?

Using the rounded means above, the one-way threshold is 2 × $39.16 = $78.32. A $55 increase **for the party** leaves $23.32. A $55 increase **per traveler** makes the switch $31.68 more expensive. These are examples with historical averages. For [current flight searches](https://ignav.com/docs/search), compare the [whole-party amounts](https://ignav.com/docs/response-format) once and keep [bag requirements](https://ignav.com/docs/filtering) consistent.

## Try a passenger cutoff

In 2026-Q1, Indianapolis–Oakland averaged 47.94 passengers a day. A cutoff of 50 hides that pair and raises the lowest reported average for the two city markets by **$58.14**. Across the 571 comparisons with multiple reported pairs, the same filter raised the minimum in 132 cases.

[Run three local MCP calls](https://docs.page/gusgordon/airport-pair-history-mcp) · [Check four passenger thresholds](https://docs.page/gusgordon/airport-pair-history-mcp/traffic-thresholds) · [Explain a missing pair](https://docs.page/gusgordon/airport-pair-history-mcp/missing-pairs)

To plan a search for future dates, [prepare a week of requests for three airports](https://docs.page/gusgordon/airport-pair-history-mcp/search-plan). The [calendar guide](https://ignav.com/docs/solutions/flight-price-calendar) explains why 21 airport-date combinations take three calendar requests and how to verify a candidate.

## Choose a tool

| Tool | Example arguments | Result |
| --- | --- | --- |
| `find_airport_markets` | `{"query":"Chicago"}` | DOT market names and their airport codes from the three extracts. Returns up to 12 matches and the total count. |
| `airport_pair_history` | `{"origin":"ORD","destination":"DAL"}` | Quarterly averages in USD and daily passenger counts. A missing observation has null values. |
| `compare_airport_pairs` | `{"origin":"ORD","destination":"DAL","quarter":"2026-Q1","daily_minimum":50}` | A ranked list, the starting pair and the lowest means with and without keeping at least one airport. |

Use airport codes for both ends. The code order determines the display order. The underlying DOT data combines both directions. The comparison defaults to 2026-Q1 and a minimum of 50 passengers per day. Set `daily_minimum` to zero to include every reported pair. The method is available as the MCP resource `airfares://study/method`.

**Reading the difference.** The field `additional_drop_usd` compares the best option that keeps at least one airport, including the starting pair, with the best option overall. A zero means both results match to within half a cent. Null means no qualifying pair kept either of the requested airports. The calculation subtracts unrounded averages before rounding to cents.

**Reading the gaps.** The server crosses the airport codes seen in each DOT market at any point in these three quarters. `below_minimum` lists reported pairs removed by the traffic rule. `absent_from_quarter` lists combinations missing from the extract. Neither establishes whether a flight operates. A shared market does not imply equal ground access.

## Check fares for a future trip

[Ignav](https://ignav.com/) made this offline tool for route research. It has no live prices, booking links or ticketing functions. To decide [which airport pairs to track](https://ignav.com/docs/solutions/fare-analytics#airport-history), include every combination that works for your ground transfers. For current quotes, try individual pairs in the [flight search playground](https://ignav.com/playground). Keep the [airport codes](https://ignav.com/docs/airports), passenger counts and fare filters explicit. A [fare calendar](https://ignav.com/docs/cheapest-dates) can compare departure dates for each pair.

For an assistant that also needs live searches, configure the [hosted flight MCP server](https://ignav.com/docs/mcp) separately. It requires an account and has [usage pricing](https://ignav.com/pricing). The local history server never contacts it.

## Reproduce the analysis

From a checkout with Python 3.11 or newer, run the tests and start the stdio server.

```sh
uv sync --locked
uv run --locked python -m unittest discover -s tests
uv run --locked airport-pair-history-mcp
```

The server waits for an MCP client on standard input. The tests include a real stdio session. To inspect the numbers in Python, run the following in the project environment.

```python
from airport_pair_history_mcp.server import compare_airport_pairs

for q in ("2025-Q3", "2025-Q4", "2026-Q1"):
    data = compare_airport_pairs("ORD", "DAL", q)
    print(q, data["lowest_overall"]["pair"], data["additional_drop_usd"])
```

| Quarter | Lowest average pair | Additional drop |
| --- | --- | ---: |
| 2025-Q3 | MDW–DFW | $39.81 |
| 2025-Q4 | MDW–DFW | $42.64 |
| 2026-Q1 | MDW–DFW | $39.16 |

## Data and limitations

The [bundled CSV](src/airport_pair_history_mcp/pairs.csv) combines three ten-column extracts of DOT’s Domestic Airfare Consumer Report, Table 1a. It covers 155 airport codes across 121 city markets. It is a fixed historical sample of domestic travel. The [DOT methodology](https://www.transportation.gov/policy/aviation-policy/air-fare-information-consumers) explains the fare measures. Passenger mix, cabin class, connections and season can affect averages.

| Quarter | Rows | Exact source snapshot |
| --- | ---: | --- |
| 2025-Q3 | 2,131 | [July–September](https://github.com/gusgordon/us-airport-fare-gaps/blob/v1.1.0/docs/changes/2025-q3.csv) |
| 2025-Q4 | 2,096 | [October–December](https://github.com/gusgordon/us-airport-fare-gaps/blob/v1.1.0/docs/changes/2025-q4.csv) |
| 2026-Q1 | 2,080 | [January–March](https://github.com/gusgordon/us-airport-fare-gaps/blob/v1.1.0/docs/markets.csv) |

To rebuild the CSV, concatenate these files in order and retain only the first header. The [full study](https://github.com/gusgordon/us-airport-fare-gaps/tree/v1.1.0) links the original queries. For a fixed set of airports across all three quarters, use the [matched comparison](https://gusgordon.github.io/us-airport-fare-gaps/changes/).

Code is [MIT licensed](LICENSE). DOT marks its source records as [public domain U.S. government data](https://data.transportation.gov/api/views/tfrh-tu9e.json). DOT did not produce this analysis.
