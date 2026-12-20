"""Measure how a daily passenger cutoff affects the lowest airport-pair mean."""

import csv
import sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from statistics import median

SOURCE = Path(__file__).resolve().parents[1] / "src/airport_pair_history_mcp/pairs.csv"
CUTOFFS = (10, 25, 50, 100)


def markets():
    groups = defaultdict(list)
    with SOURCE.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            q = r["year"] + "-Q" + r["quarter"]
            (a, x), (b, y) = sorted(
                (r["citymarketid_" + i], r["airport_" + i]) for i in "12"
            )
            groups[q, a, b].append(
                (Decimal(r["fare"]), x + "-" + y, Decimal(r["passengers"]))
            )
    return {k: sorted(v) for k, v in sorted(groups.items()) if len(v) >= 2}


def cents(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def report(output):
    rows = csv.writer(output, lineterminator="\n")
    rows.writerow(
        [
            "quarter",
            "market_1",
            "market_2",
            "reported_pairs",
            "daily_minimum",
            "eligible_pairs",
            "initial_pair",
            "initial_mean_usd",
            "initial_daily_passengers",
            "retained_pair",
            "retained_mean_usd",
            "retained_daily_passengers",
            "increase_usd",
            "outcome",
        ]
    )
    stats = defaultdict(list)
    for (quarter, a, b), pairs in markets().items():
        price, pair, traffic = pairs[0]
        for cutoff in CUTOFFS:
            kept = [p for p in pairs if p[2] >= cutoff]
            before = [
                quarter,
                a,
                b,
                len(pairs),
                cutoff,
                len(kept),
                pair,
                price,
                traffic,
            ]
            if kept:
                new_price, new_pair, new_traffic = kept[0]
                delta = new_price - price
                rows.writerow(
                    [
                        *before,
                        new_pair,
                        new_price,
                        new_traffic,
                        cents(delta),
                        "higher" if delta else "same",
                    ]
                )
                stats[quarter, cutoff].append(delta)
            else:
                rows.writerow([*before, None, None, None, None, "empty"])
                stats[quarter, cutoff].append(None)

    print(
        "quarter minimum total same higher empty median_increase_usd", file=sys.stderr
    )
    for (q, n), values in stats.items():
        higher = [v for v in values if v is not None and v > 0]
        print(
            q,
            n,
            len(values),
            values.count(0),
            len(higher),
            values.count(None),
            cents(median(higher)),
            file=sys.stderr,
        )


if __name__ == "__main__":
    report(sys.stdout)
