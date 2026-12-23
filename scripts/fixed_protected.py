"""Evaluate a matched-clearance fixed-time controller on 1x and 3x routes."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fixed_observed import NS, SRC
from nchu_signal_plan import SafetyTransitions
from time_aware_study import make, quality_errors

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((SRC / 'protocol.json').read_text())['config']
OUT = ROOT / 'results' / 'fixed_protected'

def protected_phase_at(second, ns):
    t = second % (ns + 40)
    if t < 30:
        return 0 if t < 25 else 1
    if t < 35:
        return 2 if t < 33 else 3
    t -= 35
    if t < ns:
        return 4 if t < ns - 5 else 5
    t -= ns
    return 6 if t < 3 else 7

class ProtectedClock:
    def __init__(self, signal, ns):
        self.states, self.arms = signal.states, signal.arms
        self.phase = self.elapsed = self.second = 0
        self.ns = ns
    def advance(self, action, occupied):
        phase = protected_phase_at(self.second, self.ns)
        self.elapsed = self.elapsed + 1 if phase == self.phase else 1
        self.phase = phase
        self.second += 1


def run(case):
    demand, scene, seed = case
    route_root = SRC if demand == '1x' else ROOT / 'results' / 'demand_3x'
    dest = OUT / demand / scene / str(seed)
    target = dest / 'info.json'
    if target.exists():
        info = json.loads(target.read_text())
        if info.get('method') == 'fixed_protected':
            return info
    dest.mkdir(parents=True, exist_ok=True)
    env = make(route_root, CONFIG, scene)
    env.record_trace = False
    try:
        env.reset(seed=seed)
        env.signal = ProtectedClock(env.signal, NS[scene])
        env.safe_transitions = SafetyTransitions(env.links)
        info = None
        for _ in range(CONFIG['horizon_s'] // CONFIG['decision_interval_s']):
            _, _, term, trunc, info = env.step(0)
            if term or trunc:
                break
        assert term or trunc, (demand, scene, seed, 'no terminal state')
        errors = quality_errors(info)
        info.update(method='fixed_protected', controller='fixed_protected', scenario=scene,
                    demand=demand, traffic_seed=seed, quality_errors=errors)
        pending = dest / 'info.tmp'
        pending.write_text(json.dumps(info, indent=2))
        pending.replace(target)
        print(demand, scene, seed, info['route_sha256'], errors, flush=True)
        return info
    finally:
        env.close()


if __name__ == '__main__':
    cases = [(d, s, seed) for d in ('1x', '3x') for s in NS for seed in CONFIG['test_traffic_seeds']]
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(run, cases))
