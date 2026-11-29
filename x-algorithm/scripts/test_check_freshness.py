"""Tests for check_freshness.py with GitHub mocked out.

Run: python3 test_check_freshness.py
"""

import contextlib
import io
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_freshness as cf  # noqa: E402

HEAD = "f" * 40


def run(files, weights=(), head=HEAD):
    """Run main() --json against a fake upstream; return (exit code, report)."""
    compare = {"ahead_by": 3, "files": [{"filename": f} for f in files]}
    out = io.StringIO()
    with mock.patch.object(cf, "head_sha", return_value=head), \
            mock.patch.object(cf, "api", return_value=compare), \
            mock.patch.object(cf, "weight_changes", return_value=list(weights)), \
            contextlib.redirect_stdout(out):
        code = cf.main(["--json"])
    return code, json.loads(out.getvalue())


class Freshness(unittest.TestCase):
    def test_up_to_date(self):
        code, report = run([], head=cf.SNAPSHOT_SHA)
        self.assertEqual(code, 0)
        self.assertEqual(report["head"], cf.SNAPSHOT_SHA)

    def test_cited_sources_count_as_relevant(self):
        for path in ("home-mixer/models/content_features.rs",
                     "visibility-filtering/rules.rs",
                     "home-mixer/sources/popular_posts_source.rs",
                     "home-mixer/params/config.rs",
                     "xai-value-model/scoring.rs",
                     "vm-ranker/scoring/value_model.rs",
                     "home-mixer/candidate_pipeline/phoenix_candidate_pipeline.rs"):
            with self.subTest(path=path):
                code, report = run([path])
                self.assertEqual(code, 2)
                self.assertEqual(report["changed_files"], [path])

    def test_background_changes_are_reported_but_not_relevant(self):
        code, report = run(["README.md", "docs/overview.md", "thunder/src/lib.rs"])
        self.assertEqual(code, 0)
        self.assertEqual(report["changed_files"], [])
        self.assertEqual(report["background_files"],
                         ["README.md", "docs/overview.md", "thunder/src/lib.rs"])

    def test_unrelated_changes_are_ignored(self):
        code, report = run(["Cargo.lock", "other/thing.rs"])
        self.assertEqual(code, 0)
        self.assertEqual(report["changed_files"], [])

    def test_weight_change_is_relevant(self):
        code, report = run([], weights=[{"name": "ReplyWeight", "snapshot": 5.0, "current": 6.0}])
        self.assertEqual(code, 2)
        self.assertEqual(report["weight_changes"][0]["current"], 6.0)

    def test_unlisted_files_are_unknown_not_stale(self):
        out = io.StringIO()
        with mock.patch.object(cf, "head_sha", return_value=HEAD), \
                mock.patch.object(cf, "api", side_effect=ValueError("rate limited")), \
                mock.patch.object(cf, "weight_changes", return_value=[]), \
                contextlib.redirect_stdout(out):
            self.assertEqual(cf.main(["--json"]), 3)
        self.assertTrue(json.loads(out.getvalue())["files_unknown"])

    def test_weight_change_wins_over_unlisted_files(self):
        weights = [{"name": "ReplyWeight", "snapshot": 5.0, "current": 6.0}]
        with mock.patch.object(cf, "head_sha", return_value=HEAD), \
                mock.patch.object(cf, "api", side_effect=ValueError("rate limited")), \
                mock.patch.object(cf, "weight_changes", return_value=weights), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cf.main(["--json"]), 2)


class ComparePaging(unittest.TestCase):
    def pages(self, total):
        names = [f"other/f{i}.rs" for i in range(total - 1)] + ["xai-value-model/scoring.rs"]

        def api(path):
            page = int(path.rsplit("page=", 1)[1])
            chunk = names[(page - 1) * cf.COMPARE_PAGE:page * cf.COMPARE_PAGE]
            return {"ahead_by": 9, "files": [{"filename": n} for n in chunk]}
        return api

    def test_core_file_past_the_first_page_is_found(self):
        with mock.patch.object(cf, "api", side_effect=self.pages(250)):
            ahead, files = cf.compare_files("a", "b")
        self.assertEqual((ahead, len(files)), (9, 250))
        self.assertIn("xai-value-model/scoring.rs", files)

    def test_capped_list_is_unknown(self):
        out = io.StringIO()
        with mock.patch.object(cf, "head_sha", return_value=HEAD), \
                mock.patch.object(cf, "api", side_effect=self.pages(cf.COMPARE_MAX_FILES + 5)), \
                mock.patch.object(cf, "weight_changes", return_value=[]), \
                contextlib.redirect_stdout(out):
            self.assertEqual(cf.main(["--json"]), 3)
        self.assertIsNone(json.loads(out.getvalue())["changed_files"])


class Weights(unittest.TestCase):
    SOURCE = """
param!(
    FavoriteWeight,
    f64,
    "rust_home_mixer_favorite_weight",
    0.708
);
param!(ReplyWeight, f64, "rust_home_mixer_reply_weight", 5.0);
param!(NegativeFeedbackWeight, f64, "x", -52.27,);
param!(BigWeight, f64, "x", 1_000.0);
param!(MaxPostAgeHours, f64, "x", 48.0);
param!(RetrievalValueModelWeights, String, "x", "");
"""

    def test_parses_real_declaration_shapes(self):
        with mock.patch.object(cf, "_fetch", return_value=self.SOURCE):
            self.assertEqual(cf.weights_at("abc"), {
                "FavoriteWeight": 0.708, "ReplyWeight": 5.0,
                "NegativeFeedbackWeight": -52.27, "BigWeight": 1000.0})

    def test_no_weights_parsed_is_an_error(self):
        with mock.patch.object(cf, "_fetch", return_value="fn main() {}"):
            with self.assertRaises(ValueError):
                cf.weights_at("abc")

    def test_failed_weight_fetch_is_unknown_not_current(self):
        out = io.StringIO()
        with mock.patch.object(cf, "head_sha", return_value=HEAD), \
                mock.patch.object(cf, "api", side_effect=ValueError("403")), \
                mock.patch.object(cf, "weight_changes", side_effect=ValueError("no weights")), \
                contextlib.redirect_stdout(out):
            self.assertEqual(cf.main([]), 3)
        self.assertIn("Weights could not be checked", out.getvalue())
        self.assertNotIn("current as printed", out.getvalue())


if __name__ == "__main__":
    unittest.main()
