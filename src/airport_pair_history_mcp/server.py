"""Read-only airport market comparisons over a local DOT extract."""

import csv
from decimal import ROUND_HALF_UP, Decimal
from itertools import product
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field
from typing_extensions import TypedDict

SOURCE = "https://data.transportation.gov/d/tfrh-tu9e"
SCOPE = (
    "Historical DOT Table 1a mean fares in USD each way, both directions combined. "
    "Airport pairs missing from this extract may have service. Check current quotes separately."
)
PERIODS = ("2025-Q3", "2025-Q4", "2026-Q1")
Airport = Annotated[
    str, Field(pattern=r"^[A-Za-z]{3}$", description="Airport code, e.g. ORD")
]
Quarter = Literal["2025-Q3", "2025-Q4", "2026-Q1"]
READ_ONLY = ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=False,
)
server = MCPServer(
    "airport-pair-history",
    title="U.S. airport pair history",
    version="1.0.0",
    description="Compare U.S. domestic airport fares for Q3 2025 through Q1 2026.",
    instructions=SCOPE,
    log_level="WARNING",
)


class Market(TypedDict):
    market: str
    codes: list[str]
    dot_id: str


class Sources(TypedDict):
    scope: str
    source: str


class Matches(Sources):
    match_count: int
    markets: list[Market]


class Observation(TypedDict):
    quarter: str
    mean_usd: float | None
    daily_passengers: float | None


class History(Sources):
    pair: str
    quarters: list[Observation]


class Pair(TypedDict):
    pair: str
    mean_usd: float
    daily_passengers: float


class Comparison(Sources):
    quarter: str
    markets: list[str]
    requested_pair: str
    daily_minimum: int
    reference: Pair | None
    lowest_changing_at_most_one: Pair | None
    lowest_overall: Pair | None
    additional_drop_usd: float | None
    ranked: list[Pair]
    below_minimum: list[str]
    absent_from_quarter: list[str]


def load():
    cities, airports, records = {}, {}, {q: {} for q in PERIODS}
    with Path(__file__).with_name("pairs.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            a, b = row["airport_1"], row["airport_2"]
            for index, code in (("1", a), ("2", b)):
                market = row["citymarketid_" + index]
                airports[code] = market
                cities.setdefault(market, (row["city" + index], set()))[1].add(code)
            quarter = row["year"] + "-Q" + row["quarter"]
            records[quarter][tuple(sorted((a, b)))] = (
                Decimal(row["fare"]),
                Decimal(row["passengers"]),
            )
    return cities, airports, records


CITIES, AIRPORTS, RECORDS = load()


def resolve(origin, destination):
    a, b = origin.upper(), destination.upper()
    for code in a, b:
        if code not in AIRPORTS:
            raise ToolError(
                "Airport outside this extract. Find a code with find_airport_markets."
            )
    if AIRPORTS[a] == AIRPORTS[b]:
        raise ToolError("Choose airports in two different DOT city markets.")
    return a, b


def rounded(n):
    return float(n.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


@server.tool(annotations=READ_ONLY)
def find_airport_markets(
    query: Annotated[str, Field(min_length=2, max_length=80)],
) -> Matches:
    """Find DOT markets by airport code or part of a city name in this extract. Up to 12 results."""
    q = query.strip()
    if len(q) < 2:
        raise ToolError("Provide at least two characters.")
    matches: list[Market] = [
        {"market": name, "codes": sorted(codes), "dot_id": key}
        for key, (name, codes) in CITIES.items()
        if q.upper() in codes or q.casefold() in name.casefold()
    ]
    matches.sort(key=lambda row: (q.upper() not in row["codes"], row["market"]))
    return {
        "match_count": len(matches),
        "markets": matches[:12],
        "scope": "Only airport codes in the 2025-Q3 through 2026-Q1 extract. Grouping follows DOT.",
        "source": SOURCE,
    }


@server.tool(annotations=READ_ONLY)
def airport_pair_history(origin: Airport, destination: Airport) -> History:
    """Get three historical quarters for a specific airport pair, without a passenger cutoff."""
    a, b = resolve(origin, destination)
    rows: list[Observation] = []
    for q in PERIODS:
        obs = RECORDS[q].get(tuple(sorted((a, b))))
        rows.append(
            {
                "quarter": q,
                "mean_usd": rounded(obs[0]) if obs else None,
                "daily_passengers": rounded(obs[1]) if obs else None,
            }
        )
    return {"pair": f"{a}-{b}", "quarters": rows, "scope": SCOPE, "source": SOURCE}


@server.tool(annotations=READ_ONLY)
def compare_airport_pairs(
    origin: Airport,
    destination: Airport,
    quarter: Quarter = "2026-Q1",
    daily_minimum: Annotated[int, Field(strict=True, ge=0, le=10000)] = 50,
) -> Comparison:
    """Rank airport pairs in both DOT markets. Compare keeping either airport with changing both.

    Provide a starting pair. Include each pair with at least daily_minimum passengers per day.
    Use zero to see all reported pairs. Only historical means are available.
    """
    a, b = resolve(origin, destination)
    left, origins = CITIES[AIRPORTS[a]]
    right, destinations = CITIES[AIRPORTS[b]]
    ranked, excluded, absent = [], [], []
    for x, y in product(sorted(origins), sorted(destinations)):
        pair = f"{x}-{y}"
        obs = RECORDS[quarter].get(tuple(sorted((x, y))))
        if obs is None:
            absent.append(pair)
        elif obs[1] < daily_minimum:
            excluded.append(pair)
        else:
            ranked.append((obs[0], x, y, obs[1]))
    ranked.sort()
    best = ranked[0] if ranked else None
    one = next((r for r in ranked if r[1] == a or r[2] == b), None)
    ref = next((r for r in ranked if r[1:3] == (a, b)), None)

    def describe(row) -> Pair:
        fare, x, y, traffic = row
        return {
            "pair": f"{x}-{y}",
            "mean_usd": rounded(fare),
            "daily_passengers": rounded(traffic),
        }

    return {
        "quarter": quarter,
        "markets": [left, right],
        "requested_pair": f"{a}-{b}",
        "daily_minimum": daily_minimum,
        "reference": describe(ref) if ref else None,
        "lowest_changing_at_most_one": describe(one) if one else None,
        "lowest_overall": describe(best) if best else None,
        "additional_drop_usd": rounded(one[0] - best[0]) if one and best else None,
        "ranked": [describe(row) for row in ranked],
        "below_minimum": excluded,
        "absent_from_quarter": absent,
        "scope": SCOPE,
        "source": SOURCE,
    }


@server.resource("airfares://study/method", mime_type="text/plain")
def method() -> str:
    """Read the source, units, coverage and comparison method."""
    return (
        f"{SCOPE}\n{SOURCE}\n"
        "6,307 airport-pair rows from 2025-Q3, 2025-Q4 and 2026-Q1. "
        "Each code belongs to its DOT city market across the three extracts. "
        "The comparison crosses all recorded airports at the two ends. "
        "Absent pairs are distinct from reported pairs below the requested daily minimum. "
        "The ranking uses unrounded fares, breaking ties by airport code. "
        "The additional drop compares the lowest average keeping at least one requested airport "
        "with the lowest across all included pairs. Null means there is no eligible comparison. "
        "Compute differences before rounding. Means reflect each pair's mix of tickets and cabins. "
        "Check schedules, ground transport, baggage and total prices for your own dates."
    )


def main():
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
