"""Replay the two observed vehicle schedules on the archived paired test demand."""
import csv
import gzip
import json
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from nchu_quality import quality_errors
from nchu_signal_plan import SafetyTransitions, is_through
from time_aware_env import TimeEnv

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT.parent / 'SUMO_P9_Compact_20261217_033532/results/formal_compact'
SRC = ARCHIVE if ARCHIVE.exists() else ROOT / 'results/formal_compact'
OUT = ROOT / 'results/fixed_observed'
NS = {'morning':30, 'noon':70}


def phase_at(second, ns):
    t = second % (32 + ns)
    if t < 31:
        return 0 if t < 25 else 1 if t < 30 else 2
    return 4 if t < 31 + ns - 5 else 5 if t < 31 + ns else 6


class Clock:
    def __init__(self, signal, ns):
        self.states, self.arms = signal.states, signal.arms
        self.phase = self.elapsed = self.second = 0
        self.ns = ns

    def advance(self, action, occupied):
        phase = phase_at(self.second, self.ns)
        self.elapsed = self.elapsed + 1 if phase == self.phase else 1
        self.phase = phase
        self.second += 1


def run(case):
    scene, seed = case
    dest = OUT / f'{scene}_{seed}'
    dest.mkdir()
    cfg = json.loads((SRC/'protocol.json').read_text())['config']
    folder = SRC/'data'/scene
    env = TimeEnv(folder/'counts.csv', folder/'directions.json', scene,
                  cfg['scenarios'][scene], cfg['reward'])
    env.record_trace = True
    try:
        env.reset(seed=seed)
        env.signal = Clock(env.signal, NS[scene])
        env.safe_transitions = SafetyTransitions(env.links, yellow_s=1, red_s=0)
        for _ in range(540):
            _, _, _, done, info = env.step(0)
        assert done and info['seconds']==2700
        indices = {c.get('from')[0]:int(c.get('linkIndex')) for c in env.links.links
                   if c.get('from').endswith('_in') and is_through(c)}
        assert set(indices)==set('NESW')
        mismatch = {a:0 for a in indices}
        with (env.directory/'signal_trace.csv').open() as f:
            for i,row in enumerate(csv.DictReader(f)):
                req,actual = row['requested_tls'],row['actual_tls']
                assert req==env.signal.states[phase_at(i//5,NS[scene])]
                for a,k in indices.items():
                    mismatch[a]+=req[k].lower()!=actual[k].lower()
        assert i==13499
        for a,total in mismatch.items():
            info[a+'_deviation_s']=total/5
        for file in ['signal_trace.csv','cost_trace.csv','sumo.log']:
            with (env.directory/file).open('rb') as f,gzip.open(dest/(file+'.gz'),'wb') as g:
                shutil.copyfileobj(f,g)
        info.update(method='fixed_observed',scenario=scene,cycle_s=32+NS[scene],
                    quality_errors=quality_errors(info))
        (dest/'info.json').write_text(json.dumps(info,indent=2))
        print(scene,seed,info['quality_errors'],mismatch,flush=True)
    finally:
        env.close()


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    assert '1.29.0' in subprocess.check_output(['sumo','--version'],text=True).splitlines()[0]
    cases=[(s,t) for t in range(2001,2011) for s in NS]
    with ProcessPoolExecutor(6) as pool:
        list(pool.map(run,cases))
