"""Regression checks for the two-comparison protocol."""

import itertools
import math
import random
import unittest

import preferencelab as lab


class PopulationTests(unittest.TestCase):
    def test_same_win_rates_different_disagreement(self):
        split = lab.truth(((0, 1, 2), (2, 1, 0)))
        middle = lab.truth(((1, 0, 2), (2, 0, 1)))
        self.assertEqual(split["popularity"], (0.5, 0.5, 0.5))
        self.assertEqual(split["popularity"], middle["popularity"])
        self.assertEqual(split["divisiveness"], (1, 0, 1))
        self.assertEqual(middle["divisiveness"], (0, 1, 1))

    def test_nonuniform_weights_come_from_ballot_multiplicity(self):
        scores = lab.truth(((0, 1, 2),) * 3 + ((2, 1, 0),))
        self.assertEqual(scores["popularity"], (0.75, 0.5, 0.25))
        self.assertEqual(scores["divisiveness"], (1, 0, 1))

    def test_invalid_pairs_and_rankings_are_rejected(self):
        for bad in [(), ((1, 2),), ((0, 1, 2), (0, 0, 1)), ((0, 1, 2), (0, 2, 1))]:
            with self.subTest(profile=bad), self.assertRaises(ValueError):
                lab.truth(bad)

    def test_synthetic_is_seeded_and_does_not_mutate_global_rng(self):
        original = random.getstate()
        a = lab.synthetic(10, 400, 0.2, 42)
        self.assertEqual(a, lab.synthetic(seed=42))
        self.assertNotEqual(a, lab.synthetic(seed=41))
        self.assertNotEqual(a, lab.synthetic(minority=0.4, seed=42))
        self.assertEqual(len(a), 400)
        self.assertTrue(all(sorted(row) == list(range(10)) for row in a))
        self.assertEqual(random.getstate(), original)
        for kwargs in [{"candidates": 3}, {"voters": 0}, {"minority": 0.6}]:
            with self.assertRaises(ValueError):
                lab.synthetic(**kwargs)


class EstimatorTests(unittest.TestCase):
    def test_census_recovers_scores_even_with_correlated_answers(self):
        from preferencelab.study import Survey

        # Enumerate every ballot and opponent pair. Forgetting the fixed
        # comparison's contribution to the Borda score breaks this identity.
        profile = lab.synthetic(5, 100, 0.25, 31)
        census = Survey(5)
        for ballot in profile:
            for a in ballot:
                for b, c in itertools.combinations([i for i in ballot if i != a], 2):
                    census.observe(
                        a,
                        b,
                        c,
                        ballot.index(a) < ballot.index(b),
                        ballot.index(a) < ballot.index(c),
                    )
        for name, values in lab.truth(profile).items():
            for actual, target in zip(census.points()[name], values):
                self.assertAlmostEqual(actual, target)
        self.assertEqual(census.missing(), 0)

    def test_one_response_updates_two_distinct_groups_and_one_pivot(self):
        from preferencelab.study import Survey

        survey = Survey(5)
        survey.observe(0, 1, 3, True, False)
        self.assertEqual(survey.missing(), 38)
        self.assertEqual(survey.points()["popularity"][0], 0.5)
        self.assertEqual(survey.counts[0], 1)
        self.assertEqual(survey.groups[0][1][1], [1, 0])
        self.assertEqual(survey.groups[0][3][0], [1, 1])

    def test_interval_width_uses_number_of_voters(self):
        from preferencelab.study import Survey

        survey = Survey(4)
        for _ in range(1000):
            survey.observe(0, 1, 2, True, False)
        bounds = survey.bounds(1000, 0.05)
        radius = math.sqrt(math.log(2 * 28 * 1000 / 0.05) / 2000)
        low, high = bounds["popularity"][0]
        self.assertAlmostEqual(low, 0.5 - radius)
        self.assertAlmostEqual(high, 0.5 + radius)
        self.assertEqual(bounds["divisiveness"][1], (0, 1))
        self.assertEqual(bounds["popularity"][1], (0, 1))

    def test_overlap_is_unresolved_and_wrong_sets_are_counted(self):
        from preferencelab.study import classify

        estimate = (1, 2, 3)
        separated = [(0, 0.3), (0.4, 1), (0.5, 0.9), (0.7, 1)]
        self.assertEqual(classify(estimate, estimate, separated), "correct")
        self.assertEqual(classify(estimate, (0, 1, 2), separated), "incorrect")
        separated[0] = (0, 0.4)
        self.assertEqual(classify(estimate, estimate, separated), "unresolved")


class ProtocolTests(unittest.TestCase):
    def test_wide_cutoffs_can_be_certified_on_both_metrics(self):
        # A designed positive control. Popularity ties within the top three
        # do not matter when the membership of the set is unambiguous.
        profile = ((1, 3, 2, 0), (3, 1, 0, 2), (3, 0, 2, 1), (0, 1, 2, 3), (0, 1, 3, 2))
        rows = lab.simulate(profile, budgets=(1, 20000))
        self.assertEqual([r["status"] for r in rows[:2]], ["unresolved"] * 2)
        for row in rows[2:]:
            self.assertEqual(row["status"], "correct")
            self.assertEqual(row["estimate"], (0, 1, 3))

    def test_cutoff_ties_are_not_decided_by_id_in_ground_truth(self):
        tied = ((0, 1, 2, 3), (3, 2, 1, 0))
        with self.assertRaisesRegex(ValueError, "tie"):
            lab.simulate(tied)

    def test_simulation_rejects_invalid_budgets_and_protocols(self):
        profile = lab.synthetic()
        for options in [
            {"strategy": "oracle"},
            {"alpha": 0},
            {"alpha": 1},
            {"budgets": ()},
            {"budgets": (2, 1)},
            {"budgets": (0,)},
            {"budgets": (1, 1)},
            {"budgets": (1.5,)},
        ]:
            with self.subTest(options=options), self.assertRaises(ValueError):
                lab.simulate(profile, **options)

    def test_sampling_reproducible_and_first_100_voters_uniform(self):
        profile = lab.synthetic()
        rows = lab.simulate(profile, "adaptive", (1, 100, 1000), seed=2)
        self.assertEqual(
            rows, lab.simulate(profile, "adaptive", (1, 100, 1000), seed=2)
        )
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["status"], "unresolved")
        self.assertEqual(rows[0]["missing_groups"], 178)
        uniform = lab.simulate(profile, "uniform", (1, 100, 1000), seed=2)
        self.assertEqual(
            [row["mae"] for row in rows[:4]], [row["mae"] for row in uniform[:4]]
        )
        self.assertNotEqual(rows[-1]["mae"], uniform[-1]["mae"])
        for row in rows:
            self.assertEqual(row["point_correct"], row["estimate"] == row["truth"])
            self.assertGreater(row["gap"], 0)
            self.assertTrue(0 <= row["mae"] <= 1)

    def test_reporting_more_checkpoints_never_changes_the_sample(self):
        profile = lab.synthetic()
        for strategy in ("uniform", "adaptive"):
            a = lab.simulate(profile, strategy, (2000,))
            b = lab.simulate(profile, strategy, (150, 615, 2000))
            self.assertEqual(a, b[-2:])
