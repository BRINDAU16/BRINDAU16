import datetime as dt
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from generate_profile import render


class ProfileCardsTest(unittest.TestCase):
    def setUp(self):
        today = dt.datetime.now(dt.timezone.utc).date()
        self.data = {
            "days": [
                {"date": (today - dt.timedelta(days=3 - i)).isoformat(), "contributionCount": n}
                for i, n in enumerate((1, 0, 2, 3))
            ],
            "repositories": 3,
            "stars": 2,
            "languages": {"C++": 75, "A&B": 25},
        }

    def test_cards_are_valid_and_escape_labels(self):
        cards = render(self.data)
        self.assertEqual(set(cards), {"stats.svg", "top-langs.svg", "activity.svg", "streak.svg"})
        for svg in cards.values():
            ET.fromstring(svg)
        self.assertIn("A&amp;B", cards["top-langs.svg"])
        self.assertIn("75.0%", cards["top-langs.svg"])

    def test_streak_and_activity(self):
        cards = render(self.data)
        self.assertIn("6 contributions in the last year", cards["activity.svg"])
        self.assertEqual(cards["streak.svg"].count(">2</text>"), 2)

    def test_yesterday_can_end_current_streak(self):
        self.data["days"][-1]["contributionCount"] = 0
        self.assertIn(">1</text>", render(self.data)["streak.svg"])

    def test_empty_calendar_fails(self):
        self.data["days"] = []
        with self.assertRaises(ValueError):
            render(self.data)


if __name__ == "__main__":
    unittest.main()
