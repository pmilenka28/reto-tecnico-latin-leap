import tempfile
import unittest
from pathlib import Path

from latin_leap_radar.models import RawItem
from latin_leap_radar.pipeline import dedupe_by_url
from latin_leap_radar.scoring import score_item
from latin_leap_radar.sources import Source, parse_rss
from latin_leap_radar.storage import connect, export_csv, list_candidates, upsert_candidates


class SourceStoragePipelineTests(unittest.TestCase):
    def test_parse_rss_items(self):
        xml = Path("tests/fixtures/sample_rss.xml").read_bytes()
        source = Source(name="fixture", url="https://example.com/feed")

        items = parse_rss(xml, source)

        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].title, "Aurora Pay raises $1.2M pre-seed round in Mexico")

    def test_storage_upsert_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "radar.sqlite3"
            csv_path = Path(tmp) / "export.csv"
            conn = connect(db_path)
            candidate = score_item(
                RawItem(
                    source_name="fixture",
                    source_url="https://example.com/feed",
                    title="Nube AI raises seed round in Colombia",
                    url="https://example.com/nube-ai",
                    summary="Colombian AI SaaS startup for enterprise workflows.",
                )
            )

            upsert_candidates(conn, [candidate])
            rows = list_candidates(conn)
            export_csv(conn, csv_path)
            conn.close()

            self.assertEqual(len(rows), 1)
            self.assertTrue(csv_path.exists())
            self.assertIn("Nube AI", csv_path.read_text(encoding="utf-8"))

    def test_dedupe_keeps_single_url(self):
        item = RawItem(
            source_name="fixture",
            source_url="https://example.com/feed",
            title="Nube AI raises seed round in Colombia",
            url="https://example.com/nube-ai?utm_source=x",
            summary="Colombian AI SaaS startup.",
        )
        duplicate = RawItem(
            source_name="fixture",
            source_url="https://example.com/feed",
            title="Nube AI raises seed round in Colombia",
            url="https://example.com/nube-ai",
            summary="Colombian AI SaaS startup.",
        )

        unique = dedupe_by_url([score_item(item), score_item(duplicate)])

        self.assertEqual(len(unique), 1)


if __name__ == "__main__":
    unittest.main()
