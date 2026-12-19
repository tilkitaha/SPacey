# SPacey · TESS follow-up scheduling

**Question.** How many distinct TESS candidates can one simulated telescope cover without losing priority targets as timing uncertainty grows?

NASA's [Exoplanet Exploration science gaps](https://exoplanets.nasa.gov/internal_resources/3193/ExEP_Science_Gap_List_2025.pdf) discuss limited follow-up resources and transit timing. This independent study addresses one part of that problem, the allocation of photometric follow-up windows. Its policies are experimental comparators, not NASA procedures.

[Download the offline explorer](https://raw.githubusercontent.com/tilkitaha/SPacey/main/followup/SPacey_TESS.html) and open it locally. Select a budget, click a block for timing details, or export the selection as CSV.

## Results from the fixed January 2027 scenario

| Padded time cap | Priority then earliest end | Priority then shortest | MILP | MILP hours | Priority targets in each plan |
|---|---:|---:|---:|---:|---:|
| [120 h](schedule_120h.csv) | 38 | 44 | 45 | 118.78 | 11 |
| [160 h](schedule_160h.csv) | 56 | 60 | 62 | 159.01 | 11 |
| [200 h](schedule_200h.csv) | 70 | 64 | 73 | 198.82 | 11 |

All columns count distinct TOIs, not necessarily distinct stars. The optimized gains over the strongest heuristic were 1, 2 and 3 targets. These are schedule counts under fixed constraints, not new detections, hours saved, or improved measured ephemerides. A target with a short duration can be favored even when a longer event is scientifically more valuable.

[Budget comparisons](budgets.csv) · [Uncapped benchmark](benchmark.json) · [Feasible windows](opportunities.csv) · [Uncapped schedule](schedule.csv)

## Reproduction

Use Python 3.12 from this directory. The CSV and Earth orientation data dependency are pinned. The planner runs offline and may take a few minutes.

```bash
python -m pip install -r requirements.txt
python planner.py
python budgets.py
python render.py
python -m unittest -v
```

## From archive to calendar

1. Read the [19 December 2026 snapshot](tess.csv) of 4,787 TESS planet candidates (PC). See the [TAP query](url.txt) and [column definitions](https://exoplanetarchive.ipac.caltech.edu/docs/API_TOI_columns.html). Retain complete rows with positive duration, period and epoch/period uncertainties, TESS magnitude ≤ 13 and depth ≥ 1,000 ppm. 2,720 rows pass. These are design choices, not NASA thresholds.
2. Predict transit n as epoch + n × period. Use the larger absolute reported error on each side and propagate independent errors as σ(n) = √(σ_epoch² + n²σ_period²). Flag candidates with predicted σ ≥ 30 minutes at the transit nearest 1 January 2029. This threshold is an illustrative planning preference. The Kepler classifier is not applied to TESS.
3. Assume catalog BJD is BJD_TDB. Use Astropy's built-in ephemeris and two light-time iterations to obtain observer UTC. Simulate a hypothetical site at 28.3° N, 16.5° W, 2,300 m from 1 Jan 2027 12:00 UTC to 31 Jan 12:00 UTC. Pad each nominal transit on each side by 20 minutes plus 2σ. Exclude blocks at least 12 hours long. Require target altitude ≥ 30° and Sun altitude ≤ −18° at 73 evenly spaced samples including endpoints. This leaves 553 opportunities for 258 candidates, including 14 priority targets.
4. Use one binary variable per window. Permit at most one visit per TOI. For every start time, at most one interval can be active, including 10 minutes of changeover after each observation. The budget counts padded exposure blocks, not changeovers. Use HiGHS via SciPy to maximize priority count, then total count. A priority bonus larger than the total number of windows guarantees precedence. For capped runs, require the solver bound gap below one integer objective unit. The uncapped run also minimizes duration among ties.
5. Compare against two greedy policies with identical eligibility, timing, budget and uniqueness constraints. Each scans priority targets first, then other targets, in order of earliest finish or shortest padded duration. Keep each feasible block without rearranging earlier choices.

## Limits before field use

A single site and month cannot establish general performance. The linear model ignores covariance, duration uncertainty, timing variations and newer follow-up measurements. Large propagated errors can reflect stale solutions. The illustrative schedule excludes weather, Moon, terrain, instrument sensitivity, actual slew paths, target blending and competing programs. Confirm ephemerides, observability and priorities with observers before use. A useful next test would compare predictions against independent later transit measurements across multiple seasons and sites.

Data credit goes to the NASA Exoplanet Archive, operated by Caltech under contract with NASA through the Exoplanet Exploration Program. [Archive citation guidance](https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html). Independent project developed with AI assistance. No NASA affiliation or endorsement.
