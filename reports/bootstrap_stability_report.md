# Decision-Focused Inventory Optimization: Bootstrap Stability Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Repeated Subset Design

This report repeatedly resamples the existing decision-evidence table using recorded random seeds and a documented subset rule. The goal is to check whether rank disagreement evidence depends on a single hand-picked subset.

## Bootstrap Summary

| metric                  |      mean |       std |   ci_lower |   ci_upper |   n_bootstrap_runs | random_seeds   |
|:------------------------|----------:|----------:|-----------:|-----------:|-------------------:|:---------------|
| rank_disagreement_rate  |  0.666667 | 0.235702  |   0.358333 |  0.975     |                  4 | 7,11,19,23     |
| cost_regret_vs_best     | 14.1667   | 6.40095   |   4.33333  | 19.75      |                  4 | 7,11,19,23     |
| stockout_cost_reduction |  5.83333  | 2.5       |   2.04167  |  8.20833   |                  4 | 7,11,19,23     |
| fill_rate_delta         |  0.0375   | 0.0163936 |   0.0125   |  0.0525833 |                  4 | 7,11,19,23     |

## Bootstrap Runs

|   random_seed | subset_rule                                                                                                                        |   sample_size |   item_count |   store_count |   category_count |   cutoff_window_count | sampled_items                             | sampled_stores   | sampled_categories      | sampled_cutoff_windows           |   rank_disagreement_rate |   cost_regret_mean |   stockout_cost_reduction_mean |   fill_rate_delta_mean |
|--------------:|:-----------------------------------------------------------------------------------------------------------------------------------|--------------:|-------------:|--------------:|-----------------:|----------------------:|:------------------------------------------|:-----------------|:------------------------|:---------------------------------|-------------------------:|-------------------:|-------------------------------:|-----------------------:|
|             7 | row bootstrap with replacement; sample_fraction=0.75; sample_size=3; metadata columns=item_id,store_id,category_id,forecast_cutoff |             3 |            3 |             2 |                2 |                     2 | FOODS_1_001,FOODS_1_002,HOUSEHOLD_1_001   | CA_1,CA_3        | FOODS,HOUSEHOLD         | 2016-01-31,2016-03-27            |                 0.666667 |           16.6667  |                        6.66667 |              0.0433333 |
|            11 | row bootstrap with replacement; sample_fraction=0.75; sample_size=3; metadata columns=item_id,store_id,category_id,forecast_cutoff |             3 |            3 |             2 |                2 |                     2 | FOODS_1_001,FOODS_1_002,HOUSEHOLD_1_001   | CA_1,CA_3        | FOODS,HOUSEHOLD         | 2016-01-31,2016-03-27            |                 0.666667 |           16.6667  |                        6.66667 |              0.0433333 |
|            19 | row bootstrap with replacement; sample_fraction=0.75; sample_size=3; metadata columns=item_id,store_id,category_id,forecast_cutoff |             3 |            2 |             2 |                2 |                     2 | FOODS_1_002,HOBBIES_1_001                 | CA_1,CA_2        | FOODS,HOBBIES           | 2016-02-28,2016-03-27            |                 0.333333 |            3.33333 |                        1.66667 |              0.01      |
|            23 | row bootstrap with replacement; sample_fraction=0.75; sample_size=3; metadata columns=item_id,store_id,category_id,forecast_cutoff |             3 |            3 |             3 |                3 |                     3 | FOODS_1_001,HOBBIES_1_001,HOUSEHOLD_1_001 | CA_1,CA_2,CA_3   | FOODS,HOBBIES,HOUSEHOLD | 2016-01-31,2016-02-28,2016-03-27 |                 1        |           20       |                        8.33333 |              0.0533333 |

## Interpretation

The means, standard deviations, and confidence intervals describe variation across repeated item/store/category/cutoff samples. These intervals are stability checks, not causal confidence intervals.

## Known Limitations

- The committed report is a synthetic no-data artifact.
- Repeated-run summaries do not prove causality or real Walmart inventory impact.
- Real robustness evidence requires rerunning this on larger local M5 subsets.

## Reproducibility

```bash
python3 -m src.evaluation.bootstrap_stability --demo --report-output reports/bootstrap_stability_report.md --summary-output reports/tables/bootstrap_summary.csv --runs-output reports/tables/bootstrap_runs.csv
```
