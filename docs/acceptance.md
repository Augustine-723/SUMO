# Acceptance gates

## Completed checks

- Compact formal study: six DQN/PPO models, 300 training episodes total per the compact protocol, 120 validation runs, and 140 independent test cases. See [the report](experiment-results/compact/REPORT.md), [test data](experiment-results/compact/test.csv), and [learning-dynamics artifacts](experiment-results/compact/learning-dynamics/).
- Threefold-demand evaluation: 160/160 controller cases across morning/noon and traffic seeds 2001–2010, with route hashes matched across controllers for each demand/scenario/seed group.
- Matched-clearance fixed baseline: 20 cases at 1x and 20 at 3x, using the same 30s/70s green durations and 5s pedestrian clearance as the observed fixed schedule, with 3s yellow and 2s all-red.
- Paired statistics: 10 traffic-seed observations per scenario and demand, averaging the three DQN/PPO model seeds before inference.
- Time-aware regression tests: `python -m unittest discover -s tests -p test_time_aware.py` passes.

## Scope and caveats

Traffic demand is synthetic. The field-observed reference uses observed signal timing and synthetic demand. The two compatible phase groups jointly serve vehicles and perpendicular pedestrians; no exclusive all-pedestrian phase is modeled. `fixed_observed` is retained as a separate 1s-yellow/0s-all-red reference. `fixed_protected` and the actuated/RL controllers use the matched 3s-yellow/2s-all-red clearance. Unfinished vehicles, pedestrian jams, teleports, and safety events remain in the recorded results.

The compact default is 50 episodes per model, three training seeds, 120 validation simulations, and 140 independent test cases. Do not mix checkpoints or outputs across protocol budgets. The legacy protocol remains in `configs/time_aware_v1.json`.
