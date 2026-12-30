# PreferenceLab

**Can two comparisons per voter identify the three most popular proposals and the three most divisive ones?**

Take two electorates. In the first, everyone ranks A second. In the other, half rank A first and half rank it last. The aggregate results of every pairwise vote can be identical.

| Electorate | Half the ballots | Other half | A beats B | A beats C | A wins both |
| --- | --- | --- | ---: | ---: | ---: |
| Middle ground | B > A > C | C > A > B | 50% | 50% | 0% |
| Split | A > B > C | C > B > A | 50% | 50% | 50% |

The last column requires linking the two answers from **one voter**. This Python experiment asks when that extra information is enough to recover two different sets of three proposals.

[Explore the notebook](analysis.ipynb) · [Read the study](docs/study.md) · [Inspect the trials](results/trials.csv) · [Check the tests](https://github.com/CaioFARJ/PreferenceLab/actions)

## Pilot results

With a 5% minority and 32,000 voter draws, both strategies picked the correct three most popular proposals in all 50 runs. For the three most divisive proposals, uniform sampling matched the full rankings **19 times** and adaptive sampling **10 times**.

![Exact top-three recovery at four survey sizes. Both strategies struggle most with divisiveness in the 5% scenario.](docs/recovery.svg)

Those counts describe the best estimate in each run. A separate rule only reports a set when its uncertainty intervals exclude every rival. At the final checkpoint it confirmed **56 of 300** popularity sets and **none of 300** divisiveness sets. All other decisions remained unresolved. A high hit rate alone gives no assurance that a survey can tell when its answer is right.

The 5% scenario also had the smallest median gap between third and fourth place for divisiveness. This pilot does not isolate the effect of group size. [Results, limitations and next experiment](docs/study.md#what-changed-with-the-minority-share)

## Reproduce the pilot

From the repository root, use Python 3.10 or later. The simulation, tests and chart use only the standard library. The reference run used CPython 3.12.

```sh
python3 -m unittest discover -v
python3 experiment.py
python3 figure.py
git diff --exit-code -- results docs/recovery.svg
```

The last command compares a fresh run with the committed results. To keep them separate, use `python3 experiment.py --out local-data`. If you have Jupyter, open [analysis.ipynb](analysis.ipynb) from the repository root to explore the data interactively.

## Run a smaller survey

```python
from preferencelab import simulate, synthetic

population = synthetic(candidates=10, voters=400, minority=0.2, seed=42)
for arm in ("uniform", "adaptive"):
    for row in simulate(population, arm, budgets=(500, 2000), seed=7):
        print(arm, row["budget"], row["metric"], row["estimate"], row["status"])
```

Each draw samples one complete ballot with replacement and reveals two comparisons. The survey chooses its next question without seeing the full ballot. The evaluator can see the complete rankings to check the answer.

## Project map

| File | What to inspect |
| --- | --- |
| [Study design](docs/study.md) | Estimators, interval construction, paired design, references and limitations |
| [Simulation](preferencelab/study.py) | Population generator, survey state, policies and evaluation |
| [Experiment](experiment.py) | Fixed seeds, budgets and aggregation |
| [Summary](results/summary.csv) | All 48 combinations of strategy, share, metric and checkpoint |
| [Tests](tests/) | Exhaustive small-population checks, missing groups, reproducibility and reporting |

All ballots are synthetic. The repository contains no participant records. AI assistance was used for implementation, testing and documentation. This is an exploratory simulation study.
