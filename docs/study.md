# Two answers from the same voter

## Question and design

A poll can ask a voter to compare proposal A with B, then A with C. Which proposal should be A for the next voter? The pilot compares a uniform draw with a simple adaptive rule that spends more queries near the estimated third-place cutoffs. Both arms get the same number of voters and the same two questions per draw.

The target is an **unordered set** of three proposals for each of two scores. The evaluator computes the exact targets on a finite population before sampling. It rejects profiles with a unanimous pair, where one conditional group would be empty, or a tie at either cutoff. All 15 generated profiles were eligible.

## Scores on complete ballots

Let $m$ be the number of proposals. On ballot $v$, the normalized Borda score $S_v(A)$ is the fraction of the other $m-1$ proposals that A outranks. Popularity is its mean over ballots. For divisiveness, split the electorate for each opponent B into those ranking A above B and those ranking B above A. Take the absolute gap between the two groups’ mean scores, then average those gaps equally over opponents.

$$
D(A) = \frac{1}{m-1}\sum_{B \ne A}\left|\mathbb{E}[S_v(A) \mid A \succ_v B] - \mathbb{E}[S_v(A) \mid B \succ_v A]\right|.
$$

The two electorates in the [opening example](../README.md) give A the same popularity of 0.5. Its divisiveness is 0 in the middle-ground electorate and 1 in the split electorate. Even a small group can yield a large gap. Its size affects how often a survey observes it.

## Estimation from two comparisons

Sample distinct opponents B and C uniformly without replacement, independently of the sampled ballot. Let $X_B$ and $X_C$ indicate wins for A. One draw contributes **one** bounded popularity observation $(X_B+X_C)/2$.

For each fixed B, group responses by $X_B=g$. Within that group, estimate the probability $q_g$ that A beats the other opponent. Since the second opponent excludes B, the mean Borda score in that group is

$$
\mu_g = \frac{g + (m-2)q_g}{m-1}.
$$

The first term restores the comparison already known. Swap B and C to update another conditional stream from the same ballot. These two updates are dependent. They never enter the same stream on the same draw. The [census test](../tests/test_study.py) enumerates all opponent pairs on a small population to check the identity.

The point estimator uses 0.5 for an unobserved binary mean and breaks exact score ties by lower ID. Taking an absolute value of a noisy difference can inflate small gaps. The point estimator is a diagnostic, particularly when many groups are missing.

## How a decision is made

For each run let $H=32{,}000$, $K=m+2m(m-1)$ and $\alpha=0.05$. For each stream at each positive count $n$ through $H$, intersect the mean plus or minus the following Hoeffding radius with $[0,1]$.

$$
r(n)=\sqrt{\frac{\log(2KH/\alpha)}{2n}}.
$$

An unseen stream retains $[0,1]$. Transform the conditional endpoints with the formula above. For a difference interval $[l,u]$, the absolute gap ranges from $\max(0,l,-u)$ to $\max(-l,u)$. Average the resulting endpoints across opponents.

This construction budgets error across streams and possible counts within one run. Each pivot is chosen before drawing a fresh ballot and fresh opponents. Conditional on the pivot, the observation law is fixed. One can pre-generate independent draws for each pivot, then reveal its next draw on demand. Within a conditional stream, retaining draws that match the specified group gives samples from that group. The union bound needs no independence between streams. The construction is conservative and specific to this finite horizon and sampling model.

Report a set only when every selected lower bound strictly exceeds every outside upper bound. Compare reported sets with the population to label them correct or incorrect. Otherwise record **unresolved**. The simulation continues to each checkpoint, even if a previous interval separated. It does not estimate a stopping time.

## Paired experiment

- Generate 400 complete rankings of 10 proposals for each combination of minority share (5%, 20%, 40%) and population seed (0–4). Proposal $i$ has utility $0.9-1.8i/9$ plus independent Gaussian noise with standard deviation 0.8. Proposals 2, 5 and 7 receive a shift of +1.2 in the majority bloc and −1.2 in the minority bloc. Sort by decreasing utility.
- For each population, run 10 paired surveys with seeds $1000 + 10p + j$ for population seed $p$ and replicate $j$ from 0 to 9. Within a pair, both policies use the same stream of ballot draws and opponent indices. The opponents themselves can differ when the pivot changes.
- Uniform sampling chooses every pivot with probability 0.1. Adaptive sampling starts uniformly. After each 100 draws it pools the third- and fourth-placed IDs in both point rankings. The next block draws uniformly from this pool with probability 0.8 and from all IDs with probability 0.2.
- Evaluate cumulative draws at 500, 2,000, 8,000 and 32,000. There are 150 pairs and 300 survey paths. The 2,400 CSV records include both metrics and four checkpoints per path. Repeated draws from 400 ballots do not represent 32,000 distinct people.

## What changed with the minority share

At 32,000 draws, each cell below counts exact point matches out of 50 trials. The gap is the median population score difference between third and fourth across five profiles.

| Minority | Metric | Median gap | Uniform | Adaptive | Confirmed sets, uniform / adaptive |
| ---: | --- | ---: | ---: | ---: | ---: |
| 5% | Popularity | 0.0514 | 50 | 50 | 0 / 6 |
| 5% | Divisiveness | 0.0062 | 19 | 10 | 0 / 0 |
| 20% | Popularity | 0.0128 | 43 | 42 | 0 / 0 |
| 20% | Divisiveness | 0.0691 | 50 | 45 | 0 / 0 |
| 40% | Popularity | 0.1186 | 50 | 50 | 33 / 17 |
| 40% | Divisiveness | 0.0950 | 50 | 50 | 0 / 0 |

There were 56 correct reports, zero incorrect reports and 544 unresolved decisions at the last checkpoint. Sparse reporting makes zero observed errors a weak result. In particular, the intervals never separated the three most divisive proposals from the rest, even when the point estimates recovered them in every trial.

Adaptive sampling traded broad coverage for attention to two estimated boundaries. In the 5% scenario after 500 draws, an average of 23.30 conditional groups remained unseen under adaptive sampling versus 14.38 under uniform sampling, out of 180. At the largest budget both strategies saw nearly all groups, yet the adaptive strategy still had greater mean absolute score error in each scenario. The experiment provides no general advantage for this particular adaptive policy.

## Limits and next experiment

The five populations per share are a small set of simulated environments. Trials reuse populations, checkpoints share prefixes and the same seeds couple scenarios. The model assumes complete strict rankings, consistent answers, independent draws with replacement and no nonresponse. No results describe real voters.

Changing the bloc share also changed the true gap at the cutoff. A follow-up should match profiles by that gap within each minority condition, vary it independently, and compare paired errors across fresh populations. A separate diagnostic could replace only missing conditional means with population values to quantify how much uncertainty sparse groups explain. That diagnostic must stay outside the survey policy.

## Files and fields

[trials.csv](../results/trials.csv) records the share, profile seed, strategy, survey seed, cumulative budget, metric, cutoff gap, interval decision, point match, mean absolute error across proposals, number of unobserved conditional groups and the true and estimated sets. Sets use zero-based IDs separated by vertical bars. [summary.csv](../results/summary.csv) pools trials within each scenario. All decimal outputs are rounded to at most eight places after evaluation.

## Related work

- [Navarrete et al., Nature Human Behaviour](https://doi.org/10.1038/s41562-023-01755-x) study political divisiveness with participation data from two elections.
- [Ouaguenouni et al., Efficient Elicitation of Collective Disagreements](https://arxiv.org/abs/2605.19521) examine what aggregate preference information disagreement measures require.
- [Heckel et al., Approximate Ranking from Pairwise Comparisons](https://proceedings.mlr.press/v84/heckel18a.html) motivate adaptive allocation near ranking boundaries. The heuristic here uses point ranks and linked responses. The paper’s guarantees do not carry over to this pilot.
