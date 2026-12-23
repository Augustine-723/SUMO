# Switching-weight ablation: 0.05 to 0.01

Single-factor comparison. The only config changes are `reward.switching` (0.05 → 0.01) and the identifying `status`. Training code and data splits are unchanged. DQN/PPO means average the three model seeds within each traffic seed. All rows use 10 paired traffic seeds.

## Scale-aware paired summary

| Demand | Scenario | Version | Method | n | Delay s (mean ± SD) | Priority wait s (mean ± SD) | Phase switches (mean ± SD) | Traffic cost (mean ± SD) | Switch cost (mean ± SD) | Unfinished vehicles |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1x | morning | v1 (sw=0.05) | DQN | 10 | 15.203 ± 0.502 | 10.493 ± 0.645 | 82.87 ± 1.43 | 3.922 ± 0.300 | 4.143 ± 0.072 | 0.00 |
| 1x | morning | v2 (sw=0.01) | DQN | 10 | 14.423 ± 0.440 | 9.874 ± 0.444 | 102.73 ± 1.17 | 3.482 ± 0.238 | 1.027 ± 0.012 | 0.00 |
| 1x | morning | v1 (sw=0.05) | PPO | 10 | 14.808 ± 0.608 | 10.339 ± 0.643 | 116.20 ± 0.85 | 3.730 ± 0.334 | 5.810 ± 0.042 | 0.00 |
| 1x | morning | v2 (sw=0.01) | PPO | 10 | 14.488 ± 0.835 | 10.003 ± 0.863 | 134.00 ± 0.00 | 3.539 ± 0.449 | 1.340 ± 0.000 | 0.00 |
| 1x | morning | v1 (sw=0.05) | priority_actuated | 10 | 14.423 ± 0.714 | 9.676 ± 0.793 | 95.70 ± 2.79 | 3.437 ± 0.429 | 4.785 ± 0.140 | 0.00 |
| 1x | morning | v2 (sw=0.01) | priority_actuated | 10 | 14.423 ± 0.714 | 9.676 ± 0.793 | 95.70 ± 2.79 | 3.437 ± 0.429 | 0.957 ± 0.028 | 0.00 |
| 1x | noon | v1 (sw=0.05) | DQN | 10 | 14.519 ± 0.349 | 11.716 ± 0.388 | 83.47 ± 1.22 | 3.837 ± 0.182 | 4.173 ± 0.061 | 0.00 |
| 1x | noon | v2 (sw=0.01) | DQN | 10 | 13.831 ± 0.366 | 11.245 ± 0.354 | 103.90 ± 1.09 | 3.485 ± 0.188 | 1.039 ± 0.011 | 0.00 |
| 1x | noon | v1 (sw=0.05) | PPO | 10 | 14.465 ± 0.467 | 11.906 ± 0.323 | 117.53 ± 0.79 | 3.848 ± 0.224 | 5.877 ± 0.039 | 0.00 |
| 1x | noon | v2 (sw=0.01) | PPO | 10 | 14.436 ± 0.791 | 11.741 ± 0.636 | 133.40 ± 0.70 | 3.799 ± 0.390 | 1.334 ± 0.007 | 0.00 |
| 1x | noon | v1 (sw=0.05) | priority_actuated | 10 | 14.015 ± 0.328 | 11.023 ± 0.431 | 97.40 ± 2.01 | 3.503 ± 0.176 | 4.870 ± 0.101 | 0.00 |
| 1x | noon | v2 (sw=0.01) | priority_actuated | 10 | 14.015 ± 0.328 | 11.023 ± 0.431 | 97.40 ± 2.01 | 3.503 ± 0.176 | 0.974 ± 0.020 | 0.00 |
| 3x | morning | v1 (sw=0.05) | DQN | 10 | 194.545 ± 13.562 | 206.030 ± 17.239 | 103.60 ± 1.80 | 333.908 ± 26.102 | 5.180 ± 0.090 | 54.03 |
| 3x | morning | v2 (sw=0.01) | DQN | 10 | 196.692 ± 10.748 | 218.283 ± 13.461 | 89.27 ± 2.12 | 346.681 ± 20.784 | 0.893 ± 0.021 | 54.20 |
| 3x | morning | v1 (sw=0.05) | PPO | 10 | 154.761 ± 13.521 | 168.935 ± 13.255 | 128.37 ± 0.62 | 263.476 ± 22.636 | 6.418 ± 0.031 | 2.93 |
| 3x | morning | v2 (sw=0.01) | PPO | 10 | 158.300 ± 17.504 | 171.709 ± 18.541 | 132.90 ± 0.74 | 268.980 ± 30.356 | 1.329 ± 0.007 | 3.00 |
| 3x | morning | v1 (sw=0.05) | priority_actuated | 10 | 140.731 ± 10.775 | 178.834 ± 13.312 | 94.70 ± 4.14 | 257.343 ± 19.881 | 4.735 ± 0.207 | 32.90 |
| 3x | noon | v1 (sw=0.05) | DQN | 10 | 39.843 ± 4.158 | 12.789 ± 0.357 | 105.00 ± 1.45 | 38.201 ± 4.562 | 5.250 ± 0.072 | 0.00 |
| 3x | noon | v2 (sw=0.01) | DQN | 10 | 46.296 ± 8.762 | 14.259 ± 0.887 | 101.50 ± 4.10 | 46.104 ± 9.979 | 1.015 ± 0.041 | 0.00 |
| 3x | noon | v1 (sw=0.05) | PPO | 10 | 36.160 ± 7.683 | 12.656 ± 0.230 | 120.67 ± 0.99 | 34.176 ± 8.107 | 6.033 ± 0.050 | 0.00 |
| 3x | noon | v2 (sw=0.01) | PPO | 10 | 35.594 ± 7.265 | 12.659 ± 0.286 | 131.70 ± 0.48 | 33.562 ± 7.574 | 1.317 ± 0.005 | 0.00 |
| 3x | noon | v1 (sw=0.05) | priority_actuated | 10 | 39.776 ± 6.211 | 12.659 ± 0.555 | 101.00 ± 2.00 | 38.200 ± 6.721 | 5.050 ± 0.100 | 0.00 |

## Paired v2 minus v1 tests

Exact two-sided paired Wilcoxon signed-rank p-values compare sw=0.01 with sw=0.05 on the same 10 traffic seeds. Mean differences are v2 − v1; negative values favor v2 for these lower-is-better metrics.

| Demand | Scenario | Method | Δ delay s (p) | Δ priority wait s (p) | Δ switches (p) | Δ traffic cost (p) | Δ unfinished vehicles (p) |
|---|---|---|---:|---:|---:|---:|---:|
| 1x | morning | DQN | -0.779 (0.0059) | -0.620 (0.0098) | 19.867 (0.0020) | -0.440 (0.0039) | 0.000 (1.0000) |
| 1x | morning | PPO | -0.319 (0.0371) | -0.337 (0.0137) | 17.800 (0.0020) | -0.191 (0.0195) | 0.000 (1.0000) |
| 1x | noon | DQN | -0.688 (0.0059) | -0.470 (0.0059) | 20.433 (0.0020) | -0.352 (0.0039) | 0.000 (1.0000) |
| 1x | noon | PPO | -0.029 (1.0000) | -0.165 (0.6953) | 15.867 (0.0020) | -0.049 (0.6953) | 0.000 (1.0000) |
| 3x | morning | DQN | 2.147 (0.7695) | 12.253 (0.1055) | -14.333 (0.0020) | 12.772 (0.3750) | 0.167 (0.7695) |
| 3x | morning | PPO | 3.539 (0.2324) | 2.773 (0.4922) | 4.533 (0.0020) | 5.504 (0.6250) | 0.067 (0.9062) |
| 3x | noon | DQN | 6.452 (0.0039) | 1.471 (0.0020) | -3.500 (0.0059) | 7.903 (0.0020) | 0.000 (1.0000) |
| 3x | noon | PPO | -0.565 (0.3750) | 0.004 (0.8438) | 11.033 (0.0020) | -0.614 (0.1934) | 0.000 (1.0000) |

## Findings

- 1x morning, DQN with sw=0.01: delay is not lower than priority_actuated (14.42 vs 14.42s); priority wait is not lower (9.87 vs 9.68s).
- 1x morning, PPO with sw=0.01: delay is not lower than priority_actuated (14.49 vs 14.42s); priority wait is not lower (10.00 vs 9.68s).
- 1x noon, DQN with sw=0.01: delay is lower than priority_actuated (13.83 vs 14.02s); priority wait is not lower (11.25 vs 11.02s).
- 1x noon, PPO with sw=0.01: delay is not lower than priority_actuated (14.44 vs 14.02s); priority wait is not lower (11.74 vs 11.02s).
- 3x morning DQN: sw=0.01 has 54.20 vs 54.03 unfinished vehicles and 196.69 vs 194.55s delay (v2 vs v1). See paired p-values above.

Raw `composite_cost` is intentionally not compared across weights. `traffic_cost` and `switch_cost` are reported separately. Demand is synthetic; jammed and unfinished cases are retained.
