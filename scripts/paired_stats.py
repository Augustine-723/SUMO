"""Paired seed statistics for 1x and 3x completed controller evaluations."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/experiment-results/stats'
METRICS=['average_delay_s','priority_wait_s','phase_switches','composite_cost','unfinished_vehicles']
PAIRS=[('DQN','PPO'),('DQN','priority_actuated'),('PPO','priority_actuated'),
       ('DQN','fixed_protected'),('PPO','fixed_protected')]

def signed_rank_pvalue(delta):
    values=np.asarray(delta,dtype=float)
    values=values[~np.isclose(values,0)]
    if len(values)==0: return 1.0
    magnitudes=np.abs(values)
    order=np.argsort(magnitudes,kind='mergesort')
    ranks=np.empty(len(values),dtype=float)
    start=0
    while start<len(order):
        stop=start+1
        while stop<len(order) and np.isclose(magnitudes[order[stop]],magnitudes[order[start]],rtol=1e-12,atol=1e-15):
            stop+=1
        ranks[order[start:stop]]=(start+1+stop)/2
        start=stop
    observed=abs(2*ranks[values>0].sum()-ranks.sum())
    extreme=0
    for mask in range(1<<len(values)):
        positive=sum(ranks[i] for i in range(len(values)) if mask & (1<<i))
        if abs(abs(2*positive-ranks.sum())-observed)<1e-12 or abs(2*positive-ranks.sum())>observed:
            extreme+=1
    return extreme/(1<<len(values))

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=ROOT/'docs/experiment-results/demand-3x/paired.csv');a=p.parse_args()
    frame=pd.read_csv(a.input)
    out=[]; rng=np.random.default_rng(42)
    for (demand,scenario), group in frame.groupby(['demand','scenario'],sort=True):
        # DQN/PPO are already averaged over the three model seeds in paired.csv.
        pivot=group.pivot(index='traffic_seed',columns='method',values=METRICS)
        assert len(pivot)==10, (demand,scenario,len(pivot))
        for metric in METRICS:
            for A,B in PAIRS:
                delta=(pivot[(metric,A)]-pivot[(metric,B)]).to_numpy(float)
                pvalue=signed_rank_pvalue(delta)
                draws=rng.choice(delta,size=(10000,len(delta)),replace=True).mean(axis=1)
                out.append(dict(demand=demand,scenario=scenario,metric=metric,A=A,B=B,n=10,
                    mean_difference_A_minus_B=float(delta.mean()),wilcoxon_p_value=pvalue,
                    bootstrap_95_ci_low=float(np.quantile(draws,.025)),
                    bootstrap_95_ci_high=float(np.quantile(draws,.975)),
                    A_better_count=int((delta<0).sum()),pairwise_win_count=f'{int((delta<0).sum())}/10'))
    OUT.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(out).to_csv(OUT/'paired_stats.csv',index=False)
    (OUT/'REPORT.md').write_text('# Paired statistics\n\nFor each demand level and scenario, DQN and PPO are averaged across their three training seeds, leaving 10 paired traffic-seed observations. Mean difference is A − B; lower values are better. Two-sided paired Wilcoxon signed-rank p-values use the exact sign-flip distribution over nonzero signed ranks (ties retain average ranks); paired bootstrap 95% percentile intervals use 10,000 resamples with RNG seed 42. Win count is the number of seeds where A has a lower metric value.\n\nSee [paired_stats.csv](paired_stats.csv).\n')
if __name__=='__main__': main()
