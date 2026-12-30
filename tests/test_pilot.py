"""Check the published evidence without running the whole experiment."""

import csv
import unittest
from collections import Counter
from pathlib import Path

from experiment import BUDGETS, PROFILES, REPLICATES, SHARES, STRATEGIES
from figure import render

ROOT = Path(__file__).resolve().parents[1]


def read(filename):
    with (ROOT / "results" / filename).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


class PilotTests(unittest.TestCase):
    def test_pairs_share_the_same_population_and_cutoff(self):
        trials = read("trials.csv")
        pairs = {}
        for row in trials:
            key = tuple(
                row[k] for k in ("share", "profile", "seed", "metric", "budget")
            )
            arms = pairs.setdefault(key, {})
            self.assertNotIn(row["strategy"], arms)
            arms[row["strategy"]] = row["truth"], row["gap"]
            self.assertEqual(row["point_correct"], str(row["truth"] == row["estimate"]))
        self.assertEqual(
            len(pairs), len(SHARES) * len(PROFILES) * len(REPLICATES) * len(BUDGETS) * 2
        )
        for arms in pairs.values():
            self.assertEqual(set(arms), set(STRATEGIES))
            self.assertEqual(len(set(arms.values())), 1)

    def test_summary_keeps_unresolved_runs(self):
        trials = read("trials.csv")
        summary = read("summary.csv")
        self.assertEqual(len(summary), len(SHARES) * len(STRATEGIES) * len(BUDGETS) * 2)
        for row in summary:
            group = [
                r
                for r in trials
                if all(
                    r[k] == row[k] for k in ("share", "metric", "budget", "strategy")
                )
            ]
            counts = Counter(r["status"] for r in group)
            self.assertEqual(len(group), int(row["trials"]))
            for status in ("correct", "incorrect", "unresolved"):
                self.assertEqual(counts[status], int(row[status]))
            self.assertEqual(
                sum(r["point_correct"] == "True" for r in group), int(row["point_hits"])
            )
            for metric in ("mae", "missing_groups"):
                self.assertAlmostEqual(
                    sum(float(r[metric]) for r in group) / len(group),
                    float(row[metric]),
                    places=7,
                )

    def test_figure_is_derived_from_the_summary(self):
        self.assertEqual(
            render(read("summary.csv")),
            (ROOT / "docs/recovery.svg").read_text(encoding="utf-8"),
        )
