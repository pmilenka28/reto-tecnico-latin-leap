import unittest

from latin_leap_radar.models import RawItem
from latin_leap_radar.scoring import score_item


class ScoringTests(unittest.TestCase):
    def test_prioritizes_spanish_latam_seed_tech(self):
        item = RawItem(
            source_name="fixture",
            source_url="https://example.com/feed",
            title="Aurora Pay raises $1.2M pre-seed round in Mexico",
            url="https://example.com/aurora-pay",
            summary="Mexican fintech startup Aurora Pay builds API software for B2B payments.",
        )

        candidate = score_item(item)

        self.assertGreaterEqual(candidate.score, 75)
        self.assertEqual(candidate.country, "Mexico")
        self.assertEqual(candidate.stage, "Pre-seed")
        self.assertEqual(candidate.sector, "Fintech")
        self.assertEqual(candidate.action, "Contact founder / map intro")

    def test_penalizes_brazil_later_stage(self):
        item = RawItem(
            source_name="fixture",
            source_url="https://example.com/feed",
            title="CloudWalk raises $1.1B Series C in Brazil",
            url="https://example.com/cloudwalk",
            summary="Brazilian fintech company closes a later-stage round.",
        )

        candidate = score_item(item)

        self.assertLess(candidate.score, 55)
        self.assertEqual(candidate.country, "Brazil")
        self.assertEqual(candidate.stage, "Later stage")

    def test_extracts_names_from_news_style_titles(self):
        cases = [
            ("Mexican Pay-on-Demand Startup Castor Raises a $1.8M Pre-Seed Round", "Castor"),
            ("Rexi levanta pre-seed de US$1,2M: impulso fintech en Argentina", "Rexi"),
            ("Mexico's Aviva Raises $2.2M In Pre-Seed Round", "Aviva"),
        ]

        for title, expected in cases:
            with self.subTest(title=title):
                candidate = score_item(
                    RawItem(
                        source_name="fixture",
                        source_url="https://example.com/feed",
                        title=title,
                        url=f"https://example.com/{expected.lower()}",
                        summary="Fintech startup in Mexico and Argentina.",
                    )
                )
                self.assertEqual(candidate.name, expected)


if __name__ == "__main__":
    unittest.main()
