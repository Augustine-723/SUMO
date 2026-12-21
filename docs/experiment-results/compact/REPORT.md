# Independent evaluation

|Scenario|Method|Delay mean ± SD (s)|Priority wait mean ± SD (s)|Composite cost mean ± SD|
|---|---|---|---|---|
|morning|priority_actuated|14.423 ± 0.714|9.676 ± 0.793|8.222 ± 0.441|
|morning|DQN|15.203 ± 0.737|10.493 ± 1.013|8.065 ± 0.518|
|morning|PPO|14.808 ± 0.811|10.339 ± 0.892|9.540 ± 0.740|
|noon|priority_actuated|14.015 ± 0.328|11.023 ± 0.431|8.373 ± 0.230|
|noon|DQN|14.519 ± 0.816|11.716 ± 0.749|8.011 ± 0.325|
|noon|PPO|14.465 ± 0.668|11.906 ± 0.625|9.725 ± 0.646|

SD is descriptive across evaluation cases, not an independent-seed confidence interval. Parameter changes are within-network diagnostics. Synthetic demand; no field deployment claim.