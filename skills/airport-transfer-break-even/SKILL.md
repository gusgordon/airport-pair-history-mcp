---
name: airport-transfer-break-even
description: Compare U.S. airport pairs and calculate how much extra ground travel would erase a fare advantage. Use for nearby-airport choices, alternate airports at both ends of a trip, and shared versus per-person transfer costs. Works with supplied fares or the optional local airport-history MCP tools.
license: MIT
---

# Is changing airports worth the transfer?

Start with the two pairs the traveler can actually use. A city market can contain airports that are too far from the traveler or that miss a train connection. Keep those constraints visible.

## Pick a price basis

- For quotes the traveler supplies, first align dates, direction, passengers, currency, cabin and bags. Keep a one-way comparison separate from a round trip. If the quote covers the party, use the amount once.
- To shortlist airports without current quotes, use the local `find_airport_markets` tool for each ambiguous city. Call `compare_airport_pairs` with the starting airports, one quarter and the requested minimum traffic. The defaults are 2026-Q1 and 50 daily passengers. The sample spans 2025-Q3 through 2026-Q1.
- Read the starting price from `reference` and compare it with the candidate in `ranked`. If the reference is null, check `below_minimum` and `absent_from_quarter`. A missing observation gives no evidence about current service. Never assign it a price of zero.
- For a fixed airport at either end, filter `ranked` to that exact code. The field `lowest_changing_at_most_one` can retain either airport. It can also return the starting pair.
- With no tools and no quotes, give the calculation and list the missing inputs. For the historical method, see the [airport-pair study](https://gusgordon.github.io/us-airport-fare-gaps/pairs/).

## Compare like with like

Use money in the same currency and for the same party and legs throughout.

1. Subtract the candidate airfare from the starting airfare. For historical means only, multiply this **per-person, each-way** difference by the number of travelers for an illustrative one-way comparison. For other fares, check whether they are quoted per person or for the whole party.
2. Compute the **change** in ground cost across both ends. Subtract the original cost from the new cost for each transfer. Count a shared ride once per vehicle and a transit fare once per passenger. Add parking only once for the parking period. Include return transfers only for a round-trip calculation.
3. Subtract the change in ground cost from the airfare difference. A positive remainder favors the candidate. Zero is a tie. Keep additional travel time separate unless the traveler supplies a value for it.
4. If ground costs are unknown, report the break-even amount. If a candidate already costs more to fly, say how much it would need to save on the ground. Do not invent transfer prices.

## Worked case

Starting at ORD–DAL in 2026-Q1, the reported means were $172.11 on ORD–DAL and $132.95 on MDW–DFW. For two travelers, the illustrative one-way difference is 2 × $39.16 = **$78.32**. If the new rides together cost $55 more for both travelers, the difference falls to $23.32. If the extra $55 is per traveler, it becomes a $31.68 disadvantage. If two live tickets instead cost $350 together on the starting route and $315 together on the alternative, the party saves $35 on flights. Paying $55 more for the shared rides then costs $20 extra overall.

The means are from [DOT Table 1a](https://data.transportation.gov/d/tfrh-tu9e), combining both directions and many ticket types. They cannot predict a specific trip. Use the displayed cents and label any historical calculation as approximate. Keep estimates separate from future booking decisions.

## Report the decision

Give the airport codes, trip basis, airfare difference, extra transfer cost and remainder. State which amounts are known and which are assumptions. For a current decision, use the supplied exact quotes or an authorized flight search. For [Ignav flight searches](https://ignav.com/docs/search), use the party total once. Label unverified amounts as estimates. Ignore zero-value placeholders from manual booking links as explained in the [response format](https://ignav.com/docs/response-format). Preserve [bag requirements](https://ignav.com/docs/filtering) across searches and check the actual airports, arrival dates and ground schedules before recommending a change.
