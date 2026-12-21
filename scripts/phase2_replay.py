"""Replay recorded policy requests without loading or training an RL model."""
from concurrent.futures import ProcessPoolExecutor
from time_aware_env import TimeEnv


import hashlib
import json
import math
from pathlib import Path
import random
import shutil
from xml.etree import ElementTree as ET

from nchu_control import baseline_action
from nchu_env import GateEnv
from nchu_quality import quality_errors

# Adapted from Augustine-723/final_SUMO@93fb5e8, scripts/nchu_safety_validation.py.
class CandidateEnv(GateEnv):
    simulation_options = TimeEnv.simulation_options


ACCEPTANCE_CASES = [('recorded',1220001), ('recorded',42), ('recorded',101),
                    ('fixed',1220001), ('actuated',1220001), ('replay',1220001),
                    ('alternate',101), ('random',101), ('hold_ew',42), ('hold_ns',42)]


def verify_route_reference(actual, reference, position_tolerance_m=0.02):
    """Compare all demand events, allowing only centimetric endpoint rounding.

    netconvert builds on Windows/Linux may round lane-derived pedestrian
    endpoints differently. Departures, IDs, types, routes and directions must
    still be identical; a platform-specific XML byte hash cannot express this.
    """
    differences=[]
    def compare(a,b,path):
        if a.tag!=b.tag or set(a.attrib)!=set(b.attrib) or len(a)!=len(b):
            raise ValueError(f'Route structure differs at {path}')
        for key,value in a.attrib.items():
            expected=b.get(key)
            if key in ('departPos','arrivalPos'):
                delta=abs(float(value)-float(expected))
                if not math.isfinite(delta) or delta>position_tolerance_m+1e-9:
                    raise ValueError(f'Route position differs at {path}/{key}: {value} vs {expected}')
                if delta:
                    differences.append(delta)
            elif value!=expected:
                raise ValueError(f'Route event differs at {path}/{key}: {value} vs {expected}')
        for index,(aa,bb) in enumerate(zip(a,b)):
            compare(aa,bb,f'{path}/{index}:{aa.tag}')
    compare(ET.parse(actual).getroot(),ET.parse(reference).getroot(),'routes')
    return {'verified':True,'position_tolerance_m':position_tolerance_m,
            'rounded_endpoints':len(differences),'maximum_endpoint_delta_m':max(differences,default=0)}


def run(fixture, out, *, controller='recorded', seed=None, layout=None, trace=False, candidate=True):
    fixture, out = Path(fixture), Path(out)
    if out.exists() and any(out.iterdir()):
        raise ValueError('Choose an empty output directory')
    record = json.loads((fixture/'actions.json').read_text(encoding='utf-8'))
    if len(record['actions']) != record['horizon_s']//record['decision_interval_s'] or any(type(a) is not int or a not in (0,1) for a in record['actions']):
        raise ValueError('Recorded requests must cover the complete finite horizon')
    for name, expected in record['input_sha256'].items():
        if hashlib.sha256((fixture/name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Fixture input changed: {name}')
    seed = record['traffic_seed'] if seed is None else seed
    options = {'reward_profile':'balanced_wait', 'observation_version':'research_v1',
               'pedestrian_directions':fixture/'pedestrian_directions.json',
               'record_trace':trace, 'layout':layout}
    options['signal_plan' if controller=='replay' else 'pedestrian_plan'] = fixture/'signal_plan.json'
    env = (CandidateEnv if candidate else GateEnv)(fixture/'counts.csv', **options)
    rng = random.Random(seed)
    try:
        env.reset(seed=seed)
        reference_check=(verify_route_reference(env.directory/'gate.rou.xml',fixture/'reference.rou.xml')
                         if seed==record['traffic_seed'] else None)
        for index, request in enumerate(record['actions']):
            if controller=='recorded':
                action=request
            elif controller=='random':
                action=rng.randrange(2)
            elif controller=='alternate':
                action=index%2
            elif controller in ('hold_ew','hold_ns'):
                action=int(controller=='hold_ns')
            else:
                action=baseline_action(env,controller)
            _, _, terminated, truncated, info = env.step(action)
            if terminated or truncated:
                break
        if not (terminated or truncated):
            raise RuntimeError('Recorded requests did not reach the episode end')
        out.mkdir(parents=True,exist_ok=True)
        for path in env.directory.iterdir():
            if path.is_file():
                shutil.copy2(path,out/path.name)
        info.update(simulation_options=env.simulation_options(), experiment_controller=controller, training_performed=False,
                    route_reference=reference_check,
                    recorded_actions_sha256=hashlib.sha256((fixture/'actions.json').read_bytes()).hexdigest())
        info['validation_errors']=quality_errors(info)
        info['valid']=not info['validation_errors']
        (out/'summary.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
        return info
    finally:
        env.close()


def replay(case):
    fixture, controller, seed, candidate, out = case
    result = run(fixture, out, controller=controller, seed=seed, candidate=candidate)
    print(out.name, result['validation_errors'], flush=True)
    return result['valid']


if __name__ == '__main__':
    import sys
    root = Path(sys.argv[1])
    fixtures = Path(__file__).resolve().parents[1] / 'data/nchu/regressions'
    morning = fixtures / 'dqn11-morning-1110018'
    cases = [(morning, 'recorded', None, False, root/'legacy-morning'),
             (morning, 'recorded', None, True, root/'candidate-morning'),
             (fixtures/'dqn11-evening-1110003', 'recorded', None, True, root/'candidate-evening')]
    cases.extend((fixtures/'ppo22-evening-1220001', controller, seed, True,
                  root/f'{controller}-{seed}') for controller, seed in ACCEPTANCE_CASES)
    with ProcessPoolExecutor(max_workers=5) as pool:
        passed = list(pool.map(replay, cases))
    # The legacy control is diagnostic and may reproduce the known jam.
    sys.exit(0 if all(passed[1:]) else 1)
