"""Assemble paired 1x/3x tables and the six selected report charts."""
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs/experiment-results'
METRICS=['average_delay_s','priority_wait_s','car_wait_s','motorcycle_wait_s','pedestrian_wait_s',
         'mean_total_queue','phase_switches','composite_cost','unfinished_vehicles','unfinished_pedestrians','jammed_pedestrians']
MODELS=['fixed_observed','fixed_protected','priority_actuated','DQN','PPO']
LABELS=['fixed_observed (1sY/0sR ref)','fixed_protected','priority_actuated','DQN','PPO']
COLORS=['#cc7a29','#4d718f','#8a98a8','#14877d','#675eb3']

def record(path,demand):
    d=json.loads(path.read_text()); d['demand']=demand
    d['method']=d.get('method',d.get('controller','').split('-')[0])
    return d

def main():
    old=pd.read_csv(DOC/'demand-3x/paired.csv')
    train=pd.read_csv(DOC/'compact/test.csv')
    fixed=pd.read_csv(DOC/'fixed/fixed.csv')
    records=[]
    for (scenario,seed,method),g in train.groupby(['scenario','traffic_seed','method']):
        row=dict(demand='1x',scenario=scenario,traffic_seed=seed,method=method)
        for m in METRICS:
            row[m]=g[m].mean() if m in g else 0
        row['route_sha256']=g.route_sha256.iloc[0]
        assert g.route_sha256.nunique()==1
        records.append(row)
    for _,r in fixed.iterrows():
        row={k:r[k] for k in ['scenario','traffic_seed','route_sha256',*METRICS] if k in r}
        row.update(demand='1x',method='fixed_observed'); records.append(row)
    high_paths=sorted((ROOT/'results/demand_3x').glob('*/*/*/info.json'))
    if len(high_paths)!=160: raise RuntimeError(f'Expected 160 3x cases, found {len(high_paths)}')
    raw3=[record(p,'3x') for p in high_paths]
    for (scenario,seed),g in pd.DataFrame(raw3).groupby(['scenario','traffic_seed']):
        if len(g)!=8 or g.route_sha256.nunique()!=1: raise RuntimeError(f'3x route/method mismatch {scenario} {seed}')
    # Verify first three previously published 3x seeds against the archived table.
    recent=pd.DataFrame(raw3); recent['method']=recent.controller.str.split('-').str[0]
    check_metrics=[c for c in METRICS if c in old.columns and c in recent.columns]
    for col in check_metrics:
        computed=recent.groupby(['demand','scenario','traffic_seed','method'])[col].mean().reset_index()
        compare=old[(old.demand=='3x') & old.traffic_seed.isin([2001,2002,2003])].merge(
            computed,on=['demand','scenario','traffic_seed','method'],suffixes=('_old','_new'))
        if len(compare) and (compare[col+'_old']-compare[col+'_new']).abs().max()>1e-5:
            raise RuntimeError(f'Existing 3x seed mismatch in {col}')
    records.extend({k:d.get(k) for k in ['demand','scenario','traffic_seed','method',*METRICS,'route_sha256']}
                   for d in raw3)
    protected=[]
    for path in sorted((ROOT/'results/fixed_protected').glob('*/*/*/info.json')):
        d=record(path,path.parents[2].name)
        if d['demand'] not in ('1x','3x'):
            d['demand']=path.parents[2].name
        protected.append(d)
    if len(protected)!=40: raise RuntimeError(f'Expected 40 fixed_protected cases, found {len(protected)}')
    fixdoc=DOC/'fixed'; fixdoc.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(protected).to_csv(fixdoc/'fixed_protected.csv',index=False,encoding='utf-8-sig')
    prior=pd.read_csv(fixdoc/'summary.csv'); prior.insert(0,'demand','1x')
    extra=[]
    for (demand,scenario),g in pd.DataFrame(protected).groupby(['demand','scenario']):
        row=dict(demand=demand,scenario=scenario,method='fixed_protected')
        for metric in ['average_delay_s','priority_wait_s','motorcycle_wait_s','pedestrian_wait_s','car_wait_s','mean_total_queue','phase_switches','composite_cost','episode_reward','motorcycle_arrivals','pedestrian_arrivals','car_arrivals']:
            row[metric]=g[metric].mean()
        extra.append(row)
    pd.concat([prior,pd.DataFrame(extra)],ignore_index=True).to_csv(fixdoc/'summary.csv',index=False,encoding='utf-8-sig')
    records.extend({k:d.get(k) for k in ['demand','scenario','traffic_seed','method',*METRICS,'route_sha256']}
                   for d in protected)
    # For 1x, route identity comes from all compact test controllers plus fixed reference.
    frame=pd.DataFrame(records)
    for (demand,scenario,seed),g in frame.groupby(['demand','scenario','traffic_seed']):
        if g.route_sha256.nunique()!=1: raise RuntimeError(f'route hash mismatch {demand} {scenario} {seed}')
        if set(g.method)!=set(MODELS): raise RuntimeError(f'missing controller {demand} {scenario} {seed}: {set(MODELS)-set(g.method)}')
    paired=frame.groupby(['demand','scenario','traffic_seed','method'],as_index=False)[METRICS+['route_sha256']].first()
    summary=[]
    for (demand,scenario,method),g in paired.groupby(['demand','scenario','method']):
        row=dict(demand=demand,scenario=scenario,method=method,n=len(g))
        for m in METRICS:
            row[m+'_mean']=g[m].mean(); row[m+'_sd']=g[m].std()
        summary.append(row)
    DOC.joinpath('demand-3x/paired.csv').write_text(paired.to_csv(index=False),encoding='utf-8-sig')
    DOC.joinpath('demand-3x/summary.csv').write_text(pd.DataFrame(summary).to_csv(index=False),encoding='utf-8-sig')
    # The 4 demand comparison charts use 10 complete paired traffic seeds.
    out=DOC/'demand-3x'; display=dict(zip(MODELS,LABELS))
    chart_metrics=[('average_delay_s','Average delay (s)'),('priority_wait_s','Priority wait (s)'),
      ('car_wait_s','Car wait (s)'),('motorcycle_wait_s','Motorcycle wait (s)'),
      ('pedestrian_wait_s','Pedestrian wait (s)'),('mean_total_queue','Mean queue'),
      ('phase_switches','Phase switches'),('composite_cost','Composite cost'),('unfinished_vehicles','Unfinished vehicles')]
    for demand in ['1x','3x']:
      for scenario in ['morning','noon']:
        g=paired[(paired.demand==demand)&(paired.scenario==scenario)]
        if g.traffic_seed.nunique()!=10: raise RuntimeError(f'Incomplete chart panel {demand}/{scenario}')
        means=g.groupby('method')[METRICS].mean().reindex(MODELS); sd=g.groupby('method')[METRICS].std().reindex(MODELS).fillna(0)
        fig,axes=plt.subplots(3,3,figsize=(14,9),facecolor='#f5f8fb')
        fig.suptitle(f'{scenario.title()} demand {demand}  |  10 paired traffic seeds',x=.07,ha='left',fontsize=20,color='#16334b')
        for ax,(metric,title) in zip(axes.flat,chart_metrics):
          vals=means[metric]; errs=sd[metric]
          ax.barh(LABELS,vals,xerr=errs,color=COLORS,height=.62,error_kw={'capsize':2,'elinewidth':1,'ecolor':'#263746'})
          ax.set_title(title,loc='left',fontsize=11); ax.invert_yaxis(); ax.grid(axis='x',alpha=.2); ax.set_axisbelow(True)
          ax.spines[['top','right','left']].set_visible(False); ax.tick_params(length=0,labelsize=8)
        fig.text(.07,.015,'Fixed observed is a field-timing reference (1s yellow / 0s all-red). Matched-clearance controllers: fixed protected, priority actuated, DQN, PPO. DQN/PPO average 3 model seeds per traffic seed. Synthetic demand; unfinished cases retained.',fontsize=8,color='#415a70')
        fig.tight_layout(rect=(0,.045,1,.94)); fig.savefig(out/f'{scenario}_{demand}.png',dpi=160); plt.close(fig)
    print('paired rows',len(paired),'summary rows',len(summary))
if __name__=='__main__': main()
