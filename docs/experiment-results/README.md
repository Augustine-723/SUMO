# Experiment results

## Compact formal study

The six archived DQN/PPO models completed the compact protocol: 300 training episodes total, 120 validation simulations, and 140 independent test cases. The completion work reused these checkpoints without retraining.

- [Compact report](compact/REPORT.md) · [140 test cases](compact/test.csv)
- [Learning-dynamics charts](compact/learning-dynamics/episode_reward.png) and [two-panel morning/noon policy change](compact/learning-dynamics/policy_change.png)
- Per-model `learning.csv`, `validation.csv`, and `selection.json`, plus [selected-episode summary](compact/learning-dynamics/selection_summary.csv)

## Demand and fixed-time comparisons

The 3x evaluation completed 160 controller cases: two scenarios × ten traffic seeds × eight controllers. The paired report averages the three DQN and three PPO model seeds within each traffic seed. `fixed_protected` adds 20 matched-clearance cases at 1x and 20 at 3x.

| Scenario | 1x comparison | 3x comparison |
|---|---|---|
| Morning | [morning_1x.png](demand-3x/morning_1x.png) | [morning_3x.png](demand-3x/morning_3x.png) |
| Noon | [noon_1x.png](demand-3x/noon_1x.png) | [noon_3x.png](demand-3x/noon_3x.png) |

See [paired cases](demand-3x/paired.csv), [summary](demand-3x/summary.csv), and the [fixed-protected case metrics](fixed/fixed_protected.csv). Every `(demand, scenario, traffic_seed)` group has matching route hashes across controllers. Unfinished vehicles, pedestrian jams, and other safety outcomes remain in the CSVs.

## Paired statistics

[Paired Wilcoxon signed-rank results and 95% paired bootstrap intervals](stats/REPORT.md) use ten traffic-seed observations per scenario and demand. DQN/PPO values are averaged across three training seeds before pairing.

## Chart selection

The experiment-results docs publish only six PNGs: the two compact learning-dynamics figures above and the four demand comparison figures in the table. Other diagnostics remain as underlying CSV data or local experiment outputs.

## Interpretation caveats

Demand is synthetic, including the demand paired with field-observed signal timing. The network models two compatible phase groups serving vehicles and perpendicular pedestrians; it does not include an exclusive all-pedestrian phase. `fixed_observed` is the distinct field-timing reference with 1s yellow and 0s all-red. The matched-clearance group (`fixed_protected`, `priority_actuated`, DQN, PPO) uses 3s yellow and 2s all-red. The 3x scenarios multiply each time period, direction, and traffic-class demand count by three. Interpret delay and waiting alongside unfinished counts and jam indicators.

## Reproduction

Use SUMO 1.29.0 and the Python environment in the project README. `scripts/fixed_observed.py` and `scripts/demand_3x.py` use `results/formal_compact/` when the sibling archive directory is absent. The 3x case report can be rebuilt with `python scripts/demand_3x_report.py --summary`, charts and paired CSVs with `python scripts/publish_experiment_results.py`, and paired statistics with `python scripts/paired_stats.py`.
