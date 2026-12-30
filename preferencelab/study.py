"""Sample two comparisons on the same ballot and estimate two top-three sets."""

import itertools
from math import fsum, isclose, log, sqrt
from random import Random


def synthetic(candidates=10, voters=400, minority=0.2, seed=42):
    """Return best-first rankings in a finite two-bloc random utility model."""
    if not isinstance(candidates, int) or candidates < 4:
        raise ValueError("Specify at least four candidates.")
    if not isinstance(voters, int) or voters < 2 or not 0 <= minority <= 0.5:
        raise ValueError(
            "Specify at least two voters and a minority share in [0, 0.5]."
        )
    rng = Random(seed)
    swing = {k * candidates // 4 for k in (1, 2, 3)}
    base = [0.9 - 1.8 * i / (candidates - 1) for i in range(candidates)]
    size = round(minority * voters)
    ballots = []
    for voter in range(voters):
        shift = -1.2 if voter < size else 1.2
        values = [
            value + (shift if i in swing else 0) + rng.gauss(0, 0.8)
            for i, value in enumerate(base)
        ]
        ballots.append(
            tuple(sorted(range(candidates), key=values.__getitem__, reverse=True))
        )
    return tuple(ballots)


def _positions(profile):
    """Invert each permutation so that rows support constant-time comparisons."""
    if not profile or len(profile[0]) < 3:
        raise ValueError("Provide complete ballots over at least three candidates.")
    ids = list(range(len(profile[0])))
    positions = []
    for ballot in profile:
        if sorted(ballot) != ids or not all(isinstance(i, int) for i in ballot):
            raise ValueError(
                "Each ballot must rank every ID from 0 to m-1 exactly once."
            )
        row = [0] * len(ids)
        for rank, i in enumerate(ballot):
            row[i] = rank
        positions.append(row)
    return positions


def truth(profile):
    """Compute normalized Borda and mean absolute conditional gaps from all ballots."""
    return _population(_positions(profile))


def _population(positions):
    m = len(positions[0])
    n = len(positions)
    popularity, divisiveness = [], []
    for a in range(m):
        wins = [m - 1 - row[a] for row in positions]
        total = sum(wins)
        popularity.append(total / (n * (m - 1)))
        gaps = []
        for b in range(m):
            if a == b:
                continue
            above = [win for row, win in zip(positions, wins) if row[a] < row[b]]
            k = len(above)
            if k in (0, n):
                raise ValueError(
                    "A unanimous comparison leaves a conditional score undefined."
                )
            # Subtract the two group means using integer counts before division.
            gaps.append(abs(n * sum(above) - k * total) / (k * (n - k) * (m - 1)))
        divisiveness.append(fsum(gaps) / (m - 1))
    return {"popularity": tuple(popularity), "divisiveness": tuple(divisiveness)}


class Survey:
    """Running estimates from answers alone. No access to the population or its scores."""

    def __init__(self, m):
        self.m = m
        self.counts = [0] * m
        self.sums = [0.0] * m
        # groups[a][b][win] = [n, wins against the other opponent].
        self.groups = [
            {b: [[0, 0], [0, 0]] for b in range(m) if b != a} for a in range(m)
        ]

    def observe(self, a, b, c, over_b, over_c):
        """One bounded popularity observation and two distinct conditional streams."""
        self.counts[a] += 1
        self.sums[a] += (over_b + over_c) / 2
        left = self.groups[a][b][over_b]
        right = self.groups[a][c][over_c]
        left[0] += 1
        left[1] += over_c
        right[0] += 1
        right[1] += over_b

    def missing(self):
        return sum(
            n == 0 for row in self.groups for pair in row.values() for n, _ in pair
        )

    def points(self):
        popularity = [s / n if n else 0.5 for s, n in zip(self.sums, self.counts)]
        divisiveness = []
        for row in self.groups:
            gaps = []
            for (n0, s0), (n1, s1) in row.values():
                # A random second opponent excludes the fixed one. Put its
                # known win (or loss) back to recover the full Borda scale.
                q0 = s0 / n0 if n0 else 0.5
                q1 = s1 / n1 if n1 else 0.5
                gaps.append(abs(1 + (self.m - 2) * (q1 - q0)) / (self.m - 1))
            divisiveness.append(fsum(gaps) / (self.m - 1))
        return {"popularity": popularity, "divisiveness": divisiveness}

    def bounds(self, horizon, alpha):
        """Union bound over streams and all positive counts up to the fixed horizon."""
        m = self.m
        streams = m + 2 * m * (m - 1)
        factor = log(2 * streams * horizon / alpha) / 2

        def interval(n, total):
            if not n:
                return 0.0, 1.0
            radius = sqrt(factor / n)
            return max(0, total / n - radius), min(1, total / n + radius)

        popularity = [interval(n, s) for n, s in zip(self.counts, self.sums)]
        divisiveness = []
        for row in self.groups:
            low = high = 0.0
            for loss, win in row.values():
                l0, u0 = interval(*loss)
                l1, u1 = interval(*win)
                # Bound the signed gap first. If zero lies inside, its
                # absolute value has lower bound zero.
                left = (1 + (m - 2) * (l1 - u0)) / (m - 1)
                right = (1 + (m - 2) * (u1 - l0)) / (m - 1)
                low += max(0, left, -right)
                high += max(-left, right)
            divisiveness.append((low / (m - 1), high / (m - 1)))
        return {"popularity": popularity, "divisiveness": divisiveness}


def _order(scores):
    """Stable sort breaks point ties in favor of the lower ID."""
    return sorted(range(len(scores)), key=scores.__getitem__, reverse=True)


def classify(estimate, target, bounds):
    """Only report a set if all three members strictly clear every outsider."""
    inner = min(bounds[i][0] for i in estimate)
    outer = max(hi for i, (_, hi) in enumerate(bounds) if i not in estimate)
    if inner <= outer:
        return "unresolved"
    return "correct" if estimate == target else "incorrect"


def simulate(
    profile, strategy="uniform", budgets=(500, 2000, 8000), seed=1, alpha=0.05
):
    """Return two records per checkpoint along one cumulative simulation path.

    Draw voters with replacement. The adaptive rule updates its focus every
    100 voters, independent of when results are logged. A separate random
    stream for responses pairs ballot draws across strategies for a given seed.
    """
    budgets = tuple(budgets)
    if strategy not in ("uniform", "adaptive") or not 0 < alpha < 1:
        raise ValueError("Choose uniform or adaptive and 0 < alpha < 1.")
    if (
        not budgets
        or any(type(b) is not int or b < 1 for b in budgets)
        or any(a >= b for a, b in itertools.pairwise(budgets))
    ):
        raise ValueError("Budgets must be strictly increasing positive integers.")
    positions = _positions(profile)
    m = len(positions[0])
    if m < 4:
        raise ValueError("A top-three experiment needs at least four candidates.")
    population = _population(positions)
    targets = {}
    for metric, scores in population.items():
        order = _order(scores)
        gap = scores[order[2]] - scores[order[3]]
        if isclose(gap, 0, abs_tol=1e-12):
            raise ValueError(f"Cutoff tie in {metric}.")
        targets[metric] = tuple(sorted(order[:3])), gap

    pivots = Random(f"pivots-{seed}")
    responses = Random(f"responses-{seed}")
    sample = Survey(m)
    opponents = [list(row) for row in sample.groups]
    records, focus = [], []
    previous = 0
    for budget in budgets:
        for t in range(previous, budget):
            if strategy == "adaptive" and t and t % 100 == 0:
                focus = sorted(
                    {
                        i
                        for scores in sample.points().values()
                        for i in _order(scores)[2:4]
                    }
                )
            a = (
                pivots.choice(focus)
                if focus and pivots.random() >= 0.2
                else pivots.randrange(m)
            )
            # Pick two distinct opponents uniformly without allocating a list.
            j = responses.randrange(m - 1)
            k = responses.randrange(m - 2)
            b, c = opponents[a][j], opponents[a][k + (k >= j)]
            ballot = responses.choice(positions)
            sample.observe(a, b, c, ballot[a] < ballot[b], ballot[a] < ballot[c])
        previous = budget
        intervals = sample.bounds(budgets[-1], alpha)
        for metric, points in sample.points().items():
            estimate = tuple(sorted(_order(points)[:3]))
            target, gap = targets[metric]
            errors = [abs(p - q) for p, q in zip(points, population[metric])]
            records.append(
                {
                    "strategy": strategy,
                    "seed": seed,
                    "budget": budget,
                    "metric": metric,
                    "gap": gap,
                    "status": classify(estimate, target, intervals[metric]),
                    "point_correct": estimate == target,
                    "mae": fsum(errors) / m,
                    "missing_groups": sample.missing(),
                    "truth": target,
                    "estimate": estimate,
                }
            )
    return records
