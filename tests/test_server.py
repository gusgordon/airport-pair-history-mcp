import sys
import unittest

from mcp import Client, StdioServerParameters
from mcp.types import TextResourceContents

from airport_pair_history_mcp.server import (
    airport_pair_history,
    compare_airport_pairs,
    find_airport_markets,
)


class Comparisons(unittest.TestCase):
    def test_changing_both_ends(self):
        r = compare_airport_pairs("ord", "DAL")
        self.assertEqual(r["markets"], ["Chicago, IL", "Dallas/Fort Worth, TX"])
        assert r["reference"] and r["lowest_overall"]
        self.assertEqual(r["reference"]["mean_usd"], 172.11)
        self.assertEqual(r["lowest_changing_at_most_one"], r["reference"])
        self.assertEqual(r["lowest_overall"]["pair"], "MDW-DFW")
        self.assertEqual(r["additional_drop_usd"], 39.16)
        rev = compare_airport_pairs("DAL", "ORD")
        self.assertEqual(rev["additional_drop_usd"], r["additional_drop_usd"])
        assert rev["lowest_overall"]
        self.assertEqual(rev["lowest_overall"]["pair"], "DFW-MDW")

    def test_missing_vs_low_traffic(self):
        q = airport_pair_history("ABE", "TPA")["quarters"]
        self.assertEqual([r["mean_usd"] for r in q], [None, None, 284.25])
        r = compare_airport_pairs("ABE", "TPA")
        self.assertIsNone(r["reference"])
        self.assertIn("ABE-TPA", r["below_minimum"])
        self.assertNotIn("ABE-TPA", r["absent_from_quarter"])
        all_rows = compare_airport_pairs("ABE", "TPA", daily_minimum=0)
        assert all_rows["reference"]
        self.assertEqual(all_rows["reference"]["daily_passengers"], 20.38)
        self.assertEqual(all_rows["absent_from_quarter"], r["absent_from_quarter"])

    def test_empty_market(self):
        result = compare_airport_pairs("ABE", "LGA")
        self.assertFalse(result["ranked"])
        for key in (
            "reference",
            "lowest_changing_at_most_one",
            "lowest_overall",
            "additional_drop_usd",
        ):
            self.assertIsNone(result[key])

    def test_code_lookup(self):
        found = find_airport_markets("Chicago")["markets"]
        self.assertEqual(found[0]["codes"], ["MDW", "ORD"])
        self.assertEqual(found, find_airport_markets("MDW")["markets"])
        self.assertEqual(find_airport_markets("Atlantis")["match_count"], 0)


class Protocol(unittest.IsolatedAsyncioTestCase):
    async def test_local_stdio(self):
        config = StdioServerParameters(
            command=sys.executable, args=["-m", "airport_pair_history_mcp.server"]
        )
        async with Client(config) as client:
            tools = (await client.list_tools()).tools
            self.assertEqual(
                {t.name for t in tools},
                {
                    "compare_airport_pairs",
                    "find_airport_markets",
                    "airport_pair_history",
                },
            )
            for tool in tools:
                assert tool.annotations
                self.assertTrue(tool.annotations.read_only_hint)
                self.assertFalse(tool.annotations.open_world_hint)
                self.assertIsNotNone(tool.output_schema)
            doc = await client.read_resource("airfares://study/method")
            assert isinstance(doc.contents[0], TextResourceContents)
            self.assertIn("6,307", doc.contents[0].text)
            for name, args, expected in (
                (
                    "compare_airport_pairs",
                    {"origin": "DAL", "destination": "ORD", "quarter": "2025-Q3"},
                    compare_airport_pairs("DAL", "ORD", "2025-Q3"),
                ),
                (
                    "airport_pair_history",
                    {"origin": "SEA", "destination": "DCA"},
                    airport_pair_history("SEA", "DCA"),
                ),
                (
                    "find_airport_markets",
                    {"query": "Washington"},
                    find_airport_markets("Washington"),
                ),
            ):
                value = await client.call_tool(name, args)
                self.assertFalse(value.is_error)
                self.assertEqual(value.structured_content, expected)
            for invalid in (
                {"origin": "LAX", "destination": "BUR"},
                {"origin": "ZZZ", "destination": "SFO"},
                {"origin": "New York City", "destination": "SFO"},
                {"origin": "SFO", "destination": "BOS", "daily_minimum": -1},
                {"origin": "SFO", "destination": "BOS", "quarter": "2025-Q1"},
            ):
                result = await client.call_tool("compare_airport_pairs", invalid)
                self.assertTrue(result.is_error)
