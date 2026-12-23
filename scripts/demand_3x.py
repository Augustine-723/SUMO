"""Paired out-of-distribution evaluation with threefold demand."""
import csv
import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import torch
from fixed_observed import Clock, NS, SRC
from nchu_signal_plan import SafetyTransitions
from time_aware_study import ALGS, make, priority_action, quality_errors

OUT = Path(__file__).resolve().parents[1] / 'results/demand_3x'
CONFIG = json.loads((SRC/'protocol.json').read_text())['config']
MODELS = ['fixed_observed','priority_actuated', *(f'{a}-{s}' for a in ALGS for s in CONFIG['training_seeds'])]
RECORD_TRACE = True


def prepare():
    for scene in NS:
        source = SRC/'data'/scene
        dest = OUT/'data'/scene
        dest.mkdir(parents=True, exist_ok=True)
        directions = json.loads((source/'directions.json').read_text())
        for row in directions:
            row['forward'] *= 3
            row['reverse'] *= 3
        (dest/'directions.json').write_text(json.dumps(directions,indent=2))
        with (source/'counts.csv').open() as original, (dest/'counts.csv').open('w') as scaled:
            reader = csv.DictReader(original)
            writer = csv.DictWriter(scaled, reader.fieldnames)
            writer.writeheader()
            for row in reader:
                row['count'] = 3*int(row['count'])
                writer.writerow(row)
    (OUT/'protocol.json').write_text(json.dumps(dict(original=CONFIG, multiplier=3, controllers=MODELS),indent=2))


def run(case):
    scene, seed, name = case
    dest = OUT/scene/str(seed)/name
    if (dest/'info.json').exists():
        return
    dest.mkdir(parents=True,exist_ok=True)
    model = ALGS[name.split('-')[0]].load(SRC/'models'/name/'best.zip',device='cpu') if '-' in name else None
    env = make(OUT,CONFIG,scene)
    env.record_trace = RECORD_TRACE
    try:
        obs,_ = env.reset(seed=seed)
        if name == 'fixed_observed':
            env.signal = Clock(env.signal,NS[scene])
            env.safe_transitions = SafetyTransitions(env.links,yellow_s=1,red_s=0)
        for _ in range(540):
            action = int(model.predict(obs,deterministic=True)[0]) if model else priority_action(env) if name=='priority_actuated' else 0
            obs,_,term,trunc,info = env.step(action)
        assert term or trunc
        errors = quality_errors(info)
        if RECORD_TRACE:
            for filename in ['trace.xml.gz','gate.net.xml','signal_trace.csv','sumo.log']:
                shutil.copyfile(env.directory/filename,dest/filename)
        info.update(scenario=scene,controller=name,quality_errors=errors)
        pending=dest/'info.tmp'
        pending.write_text(json.dumps(info,indent=2))
        pending.replace(dest/'info.json')
        print(scene,seed,name,errors,flush=True)
    finally:
        env.close()


if __name__=='__main__':
    RECORD_TRACE = '--metrics-only' not in sys.argv
    prepare()
    torch.set_num_threads(1)
    cases=[(n,s,m) for s in CONFIG['test_traffic_seeds'] for n in NS for m in MODELS]
    with ProcessPoolExecutor(6) as pool:
        list(pool.map(run,cases))
