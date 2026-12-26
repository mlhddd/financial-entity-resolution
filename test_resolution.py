import unittest
import duckdb
from resolve import company_slug, normalize_slug, example, resolve


class MatchingTests(unittest.TestCase):
    def test_company_paths(self):
        for value in [
            "de.linkedin.com/company/EXAMPLE-17/jobs/",
            "/company/example-17?x=1",
            "https://linkedin.com/company/example-17#overview",
        ]:
            self.assertEqual(company_slug(value), "example-17")

    def test_non_company_links(self):
        for value in [
            None,
            "",
            "https://linkedin.com/in/sample",
            "https://evil.example/company/x",
            "linkedin.com.example/company/x",
            "ftp://linkedin.com/company/x",
            "https://linkedin.com@invalid.example/company/x",
            "/company/",
            "/school/name",
            "/company/%2Fhidden",
            "https://[invalid",
            "plain-slug",
        ]:
            self.assertIsNone(company_slug(value))

    def test_sentinels(self):
        for value in [None, " NULL ", "nan", "n/a", "name with spaces", "a/b"]:
            self.assertIsNone(normalize_slug(value))

    def test_decisions_and_cardinality(self):
        with duckdb.connect() as db:
            example(db)
            rows = resolve(db)
            self.assertEqual(rows, resolve(db))
        self.assertEqual(
            rows,
            [
                ("01", "matched", "A", 1, "A"),
                ("02", "ambiguous", None, 1, "B, C"),
                ("03", "conflicting_keys", None, 2, "A, D"),
                ("04", "no_valid_key", None, 0, None),
                ("05", "unmatched", None, 1, None),
                ("06", "matched", "D", 1, "D"),
            ],
        )

    def test_one_known_and_one_unseen_key_still_conflict(self):
        with duckdb.connect() as db:
            example(db)
            db.execute("INSERT INTO source VALUES ('01',NULL,'other-key')")
            self.assertEqual(resolve(db)[0], ("01", "conflicting_keys", None, 2, "A"))
