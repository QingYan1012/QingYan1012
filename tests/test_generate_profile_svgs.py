import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import generate_profile_svgs as gps  # noqa: E402


class TestGenerateProfileSvgs(unittest.TestCase):
    def test_generate_all_produces_valid_xml_svgs(self) -> None:
        stats = gps.default_stats()
        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "assets"
            written = gps.generate_all(out_dir, stats)
            self.assertEqual(len(written), 9)
            for svg_path in written:
                self.assertTrue(svg_path.exists(), f"Missing {svg_path}")
                content = svg_path.read_text(encoding="utf-8")
                root = ET.fromstring(content)
                self.assertTrue(root.tag.endswith("svg"))

    def test_aggregate_stats_from_graphql_filters_forks_for_languages(self) -> None:
        sample = {
            "data": {
                "user": {
                    "followers": {"totalCount": 12},
                    "following": {"totalCount": 8},
                    "pullRequests": {"totalCount": 5},
                    "contributionsCollection": {
                        "totalCommitContributions": 90,
                        "restrictedContributionsCount": 10,
                    },
                    "repositories": {
                        "totalCount": 3,
                        "nodes": [
                            {
                                "name": "nexustv",
                                "isFork": False,
                                "stargazerCount": 4,
                                "languages": {
                                    "edges": [
                                        {"size": 700, "node": {"name": "TypeScript"}},
                                        {"size": 300, "node": {"name": "Rust"}},
                                    ]
                                },
                            },
                            {
                                "name": "forked-huge-repo",
                                "isFork": True,
                                "stargazerCount": 2,
                                "languages": {
                                    "edges": [{"size": 999999, "node": {"name": "Java"}}]
                                },
                            },
                        ],
                    },
                }
            }
        }
        stats = gps.aggregate_stats_from_graphql("QingYan1012", sample, updated_at="2026-12-18 00:00 UTC+8")
        self.assertEqual(stats.public_repos, 3)
        self.assertEqual(stats.total_stars, 6)
        self.assertEqual(stats.commits_ytd, 100)
        self.assertEqual(stats.followers, 12)
        self.assertEqual(stats.languages, [("TypeScript", 70.0), ("Rust", 30.0)])

    def test_aggregate_stats_empty_languages_falls_back(self) -> None:
        sample = {
            "data": {
                "user": {
                    "followers": {"totalCount": 0},
                    "following": {"totalCount": 0},
                    "pullRequests": {"totalCount": 0},
                    "contributionsCollection": {
                        "totalCommitContributions": 0,
                        "restrictedContributionsCount": 0,
                    },
                    "repositories": {"totalCount": 0, "nodes": []},
                }
            }
        }
        stats = gps.aggregate_stats_from_graphql("QingYan1012", sample, updated_at="2026-12-18")
        self.assertEqual(stats.total_stars, 0)
        self.assertGreater(len(stats.languages), 0)

    def test_xml_escaping_prevents_malformed_svg(self) -> None:
        stats = gps.default_stats()
        stats.username = 'User<&>"Test'
        svg_text = gps.render_stats_dashboard(stats)
        root = ET.fromstring(svg_text)
        self.assertTrue(root.tag.endswith("svg"))


if __name__ == "__main__":
    unittest.main()
