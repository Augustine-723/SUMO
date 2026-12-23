"""Evaluate sw001 checkpoints on the immutable v1 threefold demand routes."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import torch
from fixed_observed import NS
from time_aware_study import ALGS, make, priority_action, quality_errors

ROOT=Path(__file__).resolve().parents[1]
V1=ROOT/'results/demand_3x'
OUT=ROOT/'results/demand_3x_sw001'
CONFIG=json.loads((ROOT/'configs/time_aware_compact_sw001.json').read_text())
MODELS=[f'{algorithm}-{seed}' for algorithm in ALGS for seed in CONFIG['training_seeds']]

def run(case):
    scene,traffic_seed,name=case
    dest=OUT/scene/str(traffic_seed)/name
    target=dest/'info.json'
    if target.exists():
        return json.loads(target.read_text())
    reference=V1/scene/str(traffic_seed)/'fixed_observed'/'info.json'
    if not reference.exists():
        raise FileNotFoundError(reference)
    expected=json.loads(reference.read_text())['route_sha256']
    dest.mkdir(parents=True,exist_ok=True)
    model=ALGS[name.split('-')[0]].load(ROOT/'results/ablation_sw001/models'/name/'best.zip',device='cpu')
    env=make(V1,CONFIG,scene)
    env.record_trace=False
    try:
        obs,_=env.reset(seed=traffic_seed)
        if env.route_hash!=expected:
            raise RuntimeError(f'route mismatch {scene} {traffic_seed} {name}: {env.route_hash} != {expected}')
        info=None
        for _ in range(CONFIG['horizon_s']//CONFIG['decision_interval_s']):
            action=int(model.predict(obs,deterministic=True)[0])
            obs,_,term,trunc,info=env.step(action)
            if term or trunc: break
        assert term or trunc,(scene,traffic_seed,name,'no terminal state')
        errors=quality_errors(info)
        info.update(scenario=scene,traffic_seed=traffic_seed,controller=name,
                    method=name.split('-')[0],model_seed=int(name.split('-')[1]),
                    switching_weight=CONFIG['reward']['switching'],quality_errors=errors)
        pending=dest/'info.tmp'; pending.write_text(json.dumps(info,indent=2)); pending.replace(target)
        print(scene,traffic_seed,name,errors,flush=True)
        return info
    finally:
        env.close()

if __name__=='__main__':
    if not V1.exists(): raise SystemExit(f'missing v1 routes: {V1}')
    OUT.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    cases=[(scene,seed,model) for seed in CONFIG['test_traffic_seeds'] for scene in NS for model in MODELS]
    with ProcessPoolExecutor(6) as pool:
        list(pool.map(run,cases))
