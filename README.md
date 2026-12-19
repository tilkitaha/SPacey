# SPacey · Exoplanet follow-up planning and machine learning

**[TESS telescope scheduler](followup/README.md) · [Interactive planner download](https://raw.githubusercontent.com/tilkitaha/SPacey/main/followup/SPacey_TESS.html) · [160-hour schedule](followup/schedule_160h.csv)**

How can a single telescope cover more targets when transit predictions become uncertain? Using a real NASA archive snapshot of 4,787 TESS candidates, SPacey found 553 feasible observing windows in a simulated 30-night campaign. With a 160-hour cap, mixed-integer optimization scheduled **62 distinct candidates** versus 60 and 56 for two greedy policies. All three covered 11 priority targets. These are simulated allocations. The independent Kepler experiment below evaluates catalog ranking on historical labels.

## Kepler · Ranking transit signals

If reviewers could inspect only **one in five** catalog entries, how many confirmed planets would appear in that shortlist?

SPacey compares gradient-boosted trees with logistic regression on historical Kepler Objects of Interest. At a budget of 1,465 records, the tree model retrieved **1,423 confirmed planets** versus **1,012** for logistic regression. This is a retrospective catalog experiment. It does not establish the discovery rate on unresolved candidates.

![Cumulative recovery of confirmed planets at different review budgets](ranking.svg)

**[Download the offline explorer](https://raw.githubusercontent.com/tilkitaha/SPacey/main/SPacey.html)** · [Candidate scores](results/candidates.csv) · [Fold metrics](results/metrics.csv) · [Türkçe çalışma rehberi](LEARN_TR.md)

Save the HTML file locally and open it in a browser. Move the review slider, search by Kepler ID, or sort candidates by disagreement. No server, API key or third-party scripts are required.

## Results

| Model | Average precision | ROC AUC | Precision at top 20% | Recall at top 20% |
|---|---:|---:|---:|---:|
| Logistic regression | 0.659 | 0.807 | 69.1% | 36.9% |
| Histogram gradient boosting | 0.953 | 0.975 | 97.1% | 51.8% |

Metrics pool predictions from five held-out folds. Positive prevalence was 37.5%. Tree average precision ranged from 0.943 to 0.959 across folds. In an exploratory slice limited to transit depths below 500 ppm, average precision was 0.925 vs. 0.526 across 3,655 records. The slice shares data with the main evaluation.

## Data and evaluation

1. Freeze 9,564 rows from 8,214 unique Kepler target IDs. Remove 364 records missing at least one of the nine input fields. This can bias the sample toward cleaner measurements.
2. Use orbital period, duration, depth, impact parameter, model signal-to-noise ratio, stellar temperature, surface gravity, stellar radius and Kepler magnitude. Apply log1p to five skewed inputs. Exclude identifiers, vetting indicators and both disposition fields from predictors.
3. Group by kepid with shuffled five-fold GroupKFold, seed 42. Each star belongs to exactly one fold, including its unresolved signals. Fit training-fold scaling for the linear baseline. No hyperparameter search.
4. Train on CONFIRMED (2,746) and FALSE POSITIVE (4,581) records using koi_disposition as the target. Exclude CANDIDATE from training and metrics. Rank the remaining 1,873 candidates using their held-out scores. Resolve ties by KOI name.
5. Compare the top floor(0.20 × 7,327) rows per model. The tree shortlist contains 42 false positives and leaves 1,323 confirmed planets unselected.

## Reproduce

From the repository root with Python 3.12 and a fresh virtual environment, run the following commands.

```bash
python -m pip install -r requirements.txt
python train.py
python -m unittest -v
```

The training script checks the bundled snapshot, writes per-record scores and metrics under results/, and rebuilds SPacey.html. The dashboard explanatory copy and README describe this fixed run. Update them when changing the experiment.

## Limits and next experiment

The archive reflects historical vetting and follow-up decisions. Transit-fit parameters can encode prior scientific judgments. Grouping by star addresses repeated targets but cannot remove selection bias. The scores are uncalibrated, and scores from different folds may differ in scale. This project uses fitted catalog features, not raw photometry. A stronger prospective test would freeze an older snapshot, then evaluate only candidates resolved later using independent follow-up.

## Data credit

[Kepler cumulative table](https://exoplanetarchive.ipac.caltech.edu/docs/PurposeOfKOITable.html) · [Column definitions](https://exoplanetarchive.ipac.caltech.edu/docs/API_kepcandidate_columns.html) · [Exact TAP query](results/summary.json) · [Archive citations](https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html)

Snapshot retrieved 19 December 2026. SHA-256 is recorded in train.py. The live archive can change.

This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program. See Christiansen et al. (2025) for the archive overview. Independent educational project, developed with AI assistance. No NASA affiliation or endorsement.
