# Paired statistics

For each demand level and scenario, DQN and PPO are averaged across their three training seeds, leaving 10 paired traffic-seed observations. Mean difference is A − B; lower values are better. Two-sided paired Wilcoxon signed-rank p-values use the exact sign-flip distribution over nonzero signed ranks (ties retain average ranks); paired bootstrap 95% percentile intervals use 10,000 resamples with RNG seed 42. Win count is the number of seeds where A has a lower metric value.

See [paired_stats.csv](paired_stats.csv).
