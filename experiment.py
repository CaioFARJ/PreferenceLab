"""Reproduce the paired pilot from a clean checkout with the Python standard library."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import fmean

from preferencelab import simulate, synthetic

SHARES = (0.05, 0.20, 0.40)
PROFILES = range(5)
REPLICATES = range(10)
BUDGETS = (500, 2000, 8000, 32000)
STRATEGIES = ("uniform", "adaptive")


def trials():
    """Use common random numbers across arms, distinct seeds across trial blocks."""
    for share in SHARES:
        for profile_seed in PROFILES:
            population = synthetic(10, 400, share, profile_seed)
            for replicate in REPLICATES:
                seed = 1000 + profile_seed * 10 + replicate
                for strategy in STRATEGIES:
                    for row in simulate(population, strategy, BUDGETS, seed):
                        yield {"share": share, "profile": profile_seed, **row}


def summarize(records):
    """Pool equally many trials per profile and retain abstentions in denominators."""
    groups = defaultdict(list)
    for r in records:
        groups[r["share"], r["metric"], r["budget"], r["strategy"]].append(r)
    for (share, metric, budget, strategy), rows in sorted(groups.items()):
        yield {
            "share": share,
            "metric": metric,
            "budget": budget,
            "strategy": strategy,
            "trials": len(rows),
            "point_hits": sum(r["point_correct"] for r in rows),
            "mae": fmean(r["mae"] for r in rows),
            "missing_groups": fmean(r["missing_groups"] for r in rows),
            **{
                s: sum(r["status"] == s for r in rows)
                for s in ("correct", "incorrect", "unresolved")
            },
        }


def encode(x):
    if isinstance(x, tuple):
        return "|".join(map(str, x))
    if isinstance(x, float):
        return f"{x:.8f}".rstrip("0").rstrip(".")
    return x


def save(path, records):
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(records[0])
        out.writerows([encode(x) for x in r.values()] for r in records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    folder = parser.parse_args().out
    records = list(trials())
    folder.mkdir(exist_ok=True, parents=True)
    save(folder / "trials.csv", records)
    save(folder / "summary.csv", list(summarize(records)))
    print(f"Wrote {len(records)} checkpoint records to {folder}")


if __name__ == "__main__":
    main()
