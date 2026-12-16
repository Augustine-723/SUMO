"""Single entry point: pilot, paired training, frozen validation, test, report."""
import argparse
import csv
import hashlib
import json
import random
import subprocess
from pathlib import Path
import numpy as np
import torch
from stable_baselines3 import DQN,PPO
from gymnasium import Env
from nchu_quality import quality_errors
from time_aware_demand import generate
from time_aware_env import TimeEnv,priority_action,SCALES

ROOT=Path(__file__).resolve().parents[1]
class FixedProgress:
    def _update_current_progress_remaining(self,num_timesteps,total_timesteps):
        self._current_progress_remaining=max(0.,1-num_timesteps/self.study_budget)
class StudyDQN(FixedProgress,DQN):pass
class StudyPPO(FixedProgress,PPO):pass
ALGS={"DQN":StudyDQN,"PPO":StudyPPO}
PARAMS={"DQN":dict(learning_rate=0.0005,gamma=.98,buffer_size=20000,learning_starts=180,batch_size=64,train_freq=4,gradient_steps=1,target_update_interval=540,exploration_fraction=.55,exploration_final_eps=.05),
"PPO":dict(learning_rate=.0003,gamma=.98,n_steps=180,batch_size=60,n_epochs=5,gae_lambda=.95,clip_range=.2)}

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,allow_nan=False),encoding="utf-8")

def csvout(path,rows):
    if not rows:return
    fields=sorted(set().union(*(r.keys() for r in rows)))
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def check(info,path):
    errors=quality_errors(info)
    if errors:
        write(path,info)
        raise RuntimeError("quality gate: "+str(errors))

def make(root,cfg,name):
    p=root/"data"/name
    return TimeEnv(p/"counts.csv",p/"directions.json",name,cfg["scenarios"][name],cfg["reward"],cfg["horizon_s"])

def evaluate(root,cfg,name,seed,model=None,probe=None):
    e=make(root,cfg,name)
    try:
        obs,_=e.reset(seed=seed)
        for i in range(cfg["horizon_s"]//cfg["decision_interval_s"]):
            if probe is not None and i%10==0:probe.append(obs.copy())
            act=priority_action(e) if model is None else int(model.predict(obs,deterministic=True)[0])
            obs,_,term,trunc,info=e.step(act)
            if term or trunc:
                check(info,root/"failure.json")
                keys=["average_delay_s","priority_wait_s","car_wait_s","motorcycle_wait_s","pedestrian_wait_s","composite_cost","episode_reward","mean_total_queue","phase_switches","car_arrivals","motorcycle_arrivals","pedestrian_arrivals","route_sha256","collisions","vehicle_teleports","pedestrian_teleports","jammed_pedestrians","unfinished_vehicles","unfinished_pedestrians"]
                return dict(scenario=name,traffic_seed=seed,**{k:info[k] for k in keys})
        raise RuntimeError("no terminal state")
    finally:e.close()

class ScheduleEnv(Env):
    def __init__(self,root,cfg,seed,episodes):
        self.root,self.cfg=root,cfg
        rng=random.Random(seed);self.schedule=[]
        for i in range(episodes//2+2):
            names=["morning","noon"];rng.shuffle(names);self.schedule.extend(names)
        self.seed=seed;self.index=0;self.active_index=None;self.inner=make(root,cfg,"morning")
        self.observation_space=self.inner.observation_space;self.action_space=self.inner.action_space
        self.history=[]
    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed)
        self.inner.close()
        self.active_index=len(self.history)
        name=self.schedule[self.active_index]
        self.inner=make(self.root,self.cfg,name)
        obs,info=self.inner.reset(seed=1_000_000+self.seed*10000+self.active_index)
        return obs,info
    def step(self,a):
        obs,r,term,trunc,info=self.inner.step(a)
        if term or trunc:
            check(info,self.root/"failure.json")
            self.history.append(dict(scenario=self.inner.scenario,episode_reward=info["episode_reward"],average_delay_s=info["average_delay_s"]))
            return obs,r,True,False,info
        return obs,r,term,trunc,info
    def close(self):self.inner.close()

def vectors(model,alg):
    groups={"online":model.q_net} if alg=="DQN" else {"actor":model.policy.mlp_extractor.policy_net,"critic":model.policy.mlp_extractor.value_net,"actor_head":model.policy.action_net,"critic_head":model.policy.value_net}
    return {k:torch.cat([p.detach().cpu().flatten() for p in module.parameters()]).numpy().copy() for k,module in groups.items()}

def train(root,cfg,alg,seed,episodes,probes,pilot=False):
    folder=root/("pilot" if pilot else "models")/f"{alg}-{seed}"
    folder.mkdir(parents=True)
    e=ScheduleEnv(root,cfg,seed,episodes)
    model=ALGS[alg]("MlpPolicy",e,seed=seed,device="cpu",policy_kwargs={"net_arch":[64,64]},**PARAMS[alg])
    last=vectors(model,alg);prev_delta={};old_actions={};rows=[];vals=[];best=None
    steps=cfg["horizon_s"]//cfg["decision_interval_s"]
    model.study_budget=steps*episodes
    try:
        for ep in range(1,episodes+1):
            # Keep SB3 schedule tied to full budget; automatic resets do not consume a scenario.
            model.learn(total_timesteps=steps,reset_num_timesteps=False)
            if model.num_timesteps!=ep*steps or len(e.history)!=ep:raise RuntimeError("budget mismatch")
            current=vectors(model,alg)
            row=dict(algorithm=alg,model_seed=seed,episode=ep,environment_steps=ep*steps,**e.history[-1])
            for k,v in current.items():
                if not np.isfinite(v).all():raise RuntimeError("nonfinite parameters")
                d=v-last[k];row[k+"_relative_change"]=float(np.linalg.norm(d)/(np.linalg.norm(last[k])+1e-12))
                if k in prev_delta:
                    denom=np.linalg.norm(d)*np.linalg.norm(prev_delta[k])
                    row[k+"_cosine"]=float(d@prev_delta[k]/denom) if denom>0 else None
                prev_delta[k]=d
            last=current
            for name,p in probes.items():
                a=model.predict(p,deterministic=True)[0]
                row[name+"_policy_change"]=float(np.mean(a!=old_actions[name])) if name in old_actions else None
                old_actions[name]=a
            model.save(folder/f"episode_{ep:04d}")
            rows.append(row);csvout(folder/"learning.csv",rows)
            print(f"{'PILOT' if pilot else 'TRAIN'} {alg}-{seed} {ep}/{episodes} reward={row['episode_reward']:.3f}",flush=True)
            if ep%cfg["checkpoint_validation_interval_episodes"]==0 or ep==episodes:
                results=[]
                for n in probes:
                    for s in cfg["validation_traffic_seeds"]:
                        results.append(evaluate(root,cfg,n,s,model))
                        print(f"VALIDATE {alg}-{seed} ep={ep} {len(results)}/{len(probes)*len(cfg['validation_traffic_seeds'])}",flush=True)
                cost=float(np.mean([x["composite_cost"] for x in results]))
                vals.extend(dict(episode=ep,**x) for x in results);csvout(folder/"validation.csv",vals)
                if best is None or cost<best["cost"]:
                    best=dict(episode=ep,cost=cost);model.save(folder/"best");write(folder/"selection.json",best)
        return folder
    finally:e.close()

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--pilot-only",action="store_true");p.add_argument("--config",type=Path,default=ROOT/"configs/time_aware_compact.json");a=p.parse_args()
    root=a.output
    if root.exists() and any(root.iterdir()):raise SystemExit("output must be empty")
    root.mkdir(parents=True,exist_ok=True)
    cfg=json.loads(a.config.read_text())
    assert cfg["reward"]["normalizers"]==SCALES
    assert cfg["episodes"]%2==0
    torch.set_num_threads(1)
    write(root/"protocol.json",dict(config=cfg,source_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),sumo=subprocess.check_output(["sumo","--version"],text=True).splitlines()[0],hyperparameters=PARAMS))
    for name,spec in cfg["scenarios"].items():generate(root/"data"/name,name,spec)
    probes={}
    for name in cfg["scenarios"]:
        states=[];evaluate(root,cfg,name,901,None,states);probes[name]=np.asarray(states)
    np.savez(root/"probes.npz",**probes)
    for alg in ALGS:train(root,cfg,alg,11,2,probes,True)
    write(root/"pilot_passed.json",{"status":"passed"})
    if a.pilot_only:return
    folders={(alg,seed):train(root,cfg,alg,seed,cfg["episodes"],probes) for alg in ALGS for seed in cfg["training_seeds"]}
    rows=[]
    for name in probes:
        for s in cfg["test_traffic_seeds"]:
            rows.append(dict(method="priority_actuated",model_seed=None,**evaluate(root,cfg,name,s)))
            for (alg,seed),folder in folders.items():
                model=ALGS[alg].load(folder/"best",device="cpu")
                rows.append(dict(method=alg,model_seed=seed,**evaluate(root,cfg,name,s,model)))
            csvout(root/"test.csv",rows)
            print(f"TEST {len(rows)}/{(1+len(folders))*len(probes)*len(cfg['test_traffic_seeds'])}",flush=True)
    expected=(1+len(folders))*len(probes)*len(cfg["test_traffic_seeds"])
    assert len(rows)==expected
    from time_aware_report import report
    report(root)
    write(root/"acceptance.json",{"status":"passed","test_cases":len(rows),"expected":expected,"models":len(folders)})

if __name__=="__main__":main()
