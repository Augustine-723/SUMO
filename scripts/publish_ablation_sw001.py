"""Publish scale-aware v1 vs sw001 paired comparison after both v2 evaluations."""
import difflib
import json
import shutil
from pathlib import Path
import pandas as pd
from paired_stats import signed_rank_pvalue

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs/experiment-results/ablation-sw001'
METRICS=['average_delay_s','priority_wait_s','phase_switches','traffic_cost','switch_cost','unfinished_vehicles']
TEST_METRICS=['average_delay_s','priority_wait_s','phase_switches','traffic_cost','unfinished_vehicles']

def enrich(frame,weight):
    out=frame.copy()
    out['switch_cost']=weight*out.phase_switches
    out['traffic_cost']=out.composite_cost-out.switch_cost
    return out

def make_v2_1x():
    f=pd.read_csv(ROOT/'results/ablation_sw001/test.csv')
    f=f.groupby(['scenario','traffic_seed','method'],as_index=False)[
        ['average_delay_s','priority_wait_s','phase_switches','composite_cost','unfinished_vehicles']].mean()
    return enrich(f,.01)

def make_v2_3x():
    rows=[json.loads(p.read_text()) for p in (ROOT/'results/demand_3x_sw001').glob('*/*/*/info.json')]
    if len(rows)!=120: raise RuntimeError(f'Expected 120 v2 3x model cases, found {len(rows)}')
    f=pd.DataFrame(rows).groupby(['scenario','traffic_seed','method'],as_index=False)[
        ['average_delay_s','priority_wait_s','phase_switches','composite_cost','unfinished_vehicles']].mean()
    return enrich(f,.01)

def main():
    DOC.mkdir(parents=True,exist_ok=True)
    config1=(ROOT/'configs/time_aware_compact.json').read_text().splitlines(True)
    config2=(ROOT/'configs/time_aware_compact_sw001.json').read_text().splitlines(True)
    diff=''.join(difflib.unified_diff(config1,config2,fromfile='configs/time_aware_compact.json',tofile='configs/time_aware_compact_sw001.json'))
    (DOC/'config_diff.txt').write_text(diff)
    shutil.copy2(ROOT/'results/ablation_sw001_meta/hashes.json',DOC/'hashes.json')
    shutil.copy2(ROOT/'results/ablation_sw001/test.csv',DOC/'test_1x.csv')

    v1=pd.read_csv(ROOT/'docs/experiment-results/demand-3x/paired.csv')
    v1=v1[v1.method.isin(['DQN','PPO','priority_actuated'])].copy()
    v1=enrich(v1,.05); v1['version']='v1 (sw=0.05)'
    one=make_v2_1x(); one['demand']='1x'; one['version']='v2 (sw=0.01)'
    three=make_v2_3x(); three['demand']='3x'; three['version']='v2 (sw=0.01)'
    v1rows=v1.rename(columns={'scenario':'scenario','traffic_seed':'traffic_seed'})
    v1rows=v1rows[['demand','scenario','traffic_seed','method',*METRICS,'version']]
    one=one[['scenario','traffic_seed','method',*METRICS]].assign(demand='1x',version='v2 (sw=0.01)')
    three=three[['scenario','traffic_seed','method',*METRICS]].assign(demand='3x',version='v2 (sw=0.01)')
    raw=pd.concat([v1rows,one,three],ignore_index=True)
    summaries=[]
    for (demand,scenario,version,method),g in raw.groupby(['demand','scenario','version','method']):
        if len(g)!=10: raise RuntimeError(f'Expected n=10 for {demand}/{scenario}/{version}/{method}; got {len(g)}')
        row=dict(demand=demand,scenario=scenario,version=version,method=method,n=10)
        for metric in METRICS:
            row[metric]=g[metric].mean(); row[metric+'_sd']=g[metric].std()
        summaries.append(row)
    summary=pd.DataFrame(summaries).sort_values(['demand','scenario','method','version'])
    summary.to_csv(DOC/'summary_ablation.csv',index=False)

    pvals=[]
    for demand in ('1x','3x'):
        for scenario in ('morning','noon'):
            for method in ('DQN','PPO'):
                old=raw[(raw.demand==demand)&(raw.scenario==scenario)&(raw.version=='v1 (sw=0.05)')&(raw.method==method)].set_index('traffic_seed')
                new=raw[(raw.demand==demand)&(raw.scenario==scenario)&(raw.version=='v2 (sw=0.01)')&(raw.method==method)].set_index('traffic_seed')
                if len(old)!=10 or len(new)!=10 or not old.index.equals(new.index):
                    raise RuntimeError(f'Unpaired comparison {demand}/{scenario}/{method}')
                row=dict(demand=demand,scenario=scenario,method=method,n=10)
                for metric in TEST_METRICS:
                    row[metric+'_mean_diff_v2_minus_v1']=(new[metric]-old[metric]).mean()
                    row[metric+'_wilcoxon_p']=signed_rank_pvalue((new[metric]-old[metric]).to_numpy())
                pvals.append(row)
    pval=pd.DataFrame(pvals)

    lines=['# Switching-weight ablation: 0.05 to 0.01','',
      'Single-factor comparison. The only config changes are `reward.switching` (0.05 → 0.01) and the identifying `status`. Training code and data splits are unchanged. DQN/PPO means average the three model seeds within each traffic seed. All rows use 10 paired traffic seeds.',
      '', '## Scale-aware paired summary','',
      '| Demand | Scenario | Version | Method | n | Delay s (mean ± SD) | Priority wait s (mean ± SD) | Phase switches (mean ± SD) | Traffic cost (mean ± SD) | Switch cost (mean ± SD) | Unfinished vehicles |',
      '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in summary.itertuples(index=False):
        lines.append(f'| {r.demand} | {r.scenario} | {r.version} | {r.method} | 10 | {r.average_delay_s:.3f} ± {r.average_delay_s_sd:.3f} | {r.priority_wait_s:.3f} ± {r.priority_wait_s_sd:.3f} | {r.phase_switches:.2f} ± {r.phase_switches_sd:.2f} | {r.traffic_cost:.3f} ± {r.traffic_cost_sd:.3f} | {r.switch_cost:.3f} ± {r.switch_cost_sd:.3f} | {r.unfinished_vehicles:.2f} |')
    lines += ['', '## Paired v2 minus v1 tests','',
      'Exact two-sided paired Wilcoxon signed-rank p-values compare sw=0.01 with sw=0.05 on the same 10 traffic seeds. Mean differences are v2 − v1; negative values favor v2 for these lower-is-better metrics.',
      '', '| Demand | Scenario | Method | Δ delay s (p) | Δ priority wait s (p) | Δ switches (p) | Δ traffic cost (p) | Δ unfinished vehicles (p) |',
      '|---|---|---|---:|---:|---:|---:|---:|']
    for r in pval.itertuples(index=False):
        def cell(metric): return f'{getattr(r,metric+"_mean_diff_v2_minus_v1"):.3f} ({getattr(r,metric+"_wilcoxon_p"):.4f})'
        lines.append(f'| {r.demand} | {r.scenario} | {r.method} | {cell("average_delay_s")} | {cell("priority_wait_s")} | {cell("phase_switches")} | {cell("traffic_cost")} | {cell("unfinished_vehicles")} |')
    baseline=summary[(summary.demand=='1x')&(summary.version=='v2 (sw=0.01)')].set_index(['scenario','method'])
    lines += ['', '## Findings','']
    for scenario in ('morning','noon'):
        for method in ('DQN','PPO'):
            model=baseline.loc[(scenario,method)]; priority=baseline.loc[(scenario,'priority_actuated')]
            delay='lower' if model.average_delay_s<priority.average_delay_s else 'not lower'
            wait='lower' if model.priority_wait_s<priority.priority_wait_s else 'not lower'
            lines.append(f'- 1x {scenario}, {method} with sw=0.01: delay is {delay} than priority_actuated ({model.average_delay_s:.2f} vs {priority.average_delay_s:.2f}s); priority wait is {wait} ({model.priority_wait_s:.2f} vs {priority.priority_wait_s:.2f}s).')
    old=summary[(summary.demand=='3x')&(summary.scenario=='morning')&(summary.method=='DQN')&(summary.version=='v1 (sw=0.05)')].iloc[0]
    new=summary[(summary.demand=='3x')&(summary.scenario=='morning')&(summary.method=='DQN')&(summary.version=='v2 (sw=0.01)')].iloc[0]
    lines.append(f'- 3x morning DQN: sw=0.01 has {new.unfinished_vehicles:.2f} vs {old.unfinished_vehicles:.2f} unfinished vehicles and {new.average_delay_s:.2f} vs {old.average_delay_s:.2f}s delay (v2 vs v1). See paired p-values above.')
    lines += ['', 'Raw `composite_cost` is intentionally not compared across weights. `traffic_cost` and `switch_cost` are reported separately. Demand is synthetic; jammed and unfinished cases are retained.', '']
    (DOC/'REPORT.md').write_text('\n'.join(lines))
    print('published',len(summary),'summary rows and',len(pval),'paired p-value rows')
if __name__=='__main__': main()
