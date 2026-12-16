"""Time-aware MDP using existing verified topology and paired pedestrian service."""
from collections import Counter
import numpy as np
from gymnasium import spaces
from nchu_env import GateEnv
from nchu_research_metrics import ResearchMetrics
from nchu_simulation_options import pedestrian_options

MODES=("car","motorcycle","pedestrian")
ARMS="NESWP"
# Fixed engineering reference scales per 5-second decision, not fitted to test data.
SCALES={"waiting":500.0,"delay":500.0,"queue":500.0,"throughput":10.0,"switching":1.0}

def composite(cost, priority, weights):
    def score(modes):
        return sum(weights[k]*sum(cost[m,k] for m in modes)/SCALES[k]*( -1 if k=="throughput" else 1)
                   for k in ("waiting","delay","queue","throughput"))
    return weights["overall"]*score(MODES)+weights["priority"]*score((priority,))+weights["switching"]*cost["all","switching"]

class TimeMetrics(ResearchMetrics):
    def __init__(self, net, traffic):
        super().__init__(net,traffic)
        self.extra=Counter()
        self.by_arm=Counter()
        self.by_arm_wait=Counter()
        self.delay_by_id=Counter()
        self.arrived=set()
        self.person_ids=set(self.person_arm)
    def sample(self,conn,channels,dt=0.2):
        old=self.costs.copy()
        super().sample(conn,channels,dt)
        self.by_arm=Counter()
        self.by_arm_wait=Counter()
        pending=self.due-self.inserted
        for v in pending:
            m=self.modes[v]
            self.extra[m,"waiting"]+=dt
            self.extra[m,"delay"]+=dt
            self.extra[m,"queue"]+=dt
            self.delay_by_id[v]+=dt
            self.by_arm[self.origin[v],m]+=1
            self.by_arm_wait[self.origin[v],m]+=self.pending_wait[v]
        for v in conn.vehicle.getIDList():
            m=self.modes[v]
            speed=conn.vehicle.getSpeed(v)
            # Speed-loss delay relative to desired free-flow speed, not cumulative waiting.
            ref=max(0.1,min(conn.vehicle.getMaxSpeed(v),conn.lane.getMaxSpeed(conn.vehicle.getLaneID(v))))
            loss=dt*max(0.,1-speed/ref)
            self.extra[m,"delay"]+=loss
            self.delay_by_id[v]+=loss
            if speed<0.1:
                self.extra[m,"waiting"]+=dt
                self.extra[m,"queue"]+=dt
                self.by_arm[self.origin[v],m]+=1
                self.by_arm_wait[self.origin[v],m]+=self.vehicle_wait[v]+self.pending_wait[v]
        for p in conn.person.getIDList():
            speed=conn.person.getSpeed(p)
            # Explicit pedestrian free-walking-speed proxy (1.39 m/s).
            loss=dt*max(0.,1-speed/1.39)
            self.extra["pedestrian","delay"]+=loss
            self.delay_by_id[p]+=loss
            if p not in self.crossed and speed<0.1:
                self.extra["pedestrian","waiting"]+=dt
                self.extra["pedestrian","queue"]+=dt
                self.by_arm[self.person_arm[p],"pedestrian"]+=1
                self.by_arm_wait[self.person_arm[p],"pedestrian"]+=self.person_wait[p]
        for v in conn.simulation.getArrivedIDList():
            if v not in self.arrived:
                self.extra[self.modes[v],"throughput"]+=1
                self.arrived.add(v)
        for p in conn.simulation.getArrivedPersonIDList():
            if p not in self.arrived:
                self.extra["pedestrian","throughput"]+=1
                self.arrived.add(p)
        self.extra["all","switching"]+=self.costs["actual_switches"]-old["actual_switches"]

class TimeEnv(GateEnv):
    def __init__(self,counts,directions,scenario,spec,weights,horizon=2700):
        self.scenario=scenario
        self.priority=spec["priority"]
        self.clock=int(spec["clock"].split(":")[0])*3600
        self.weights=weights
        self.previous=Counter()
        super().__init__(counts,pedestrian_directions=directions,reward_profile="balanced_wait",
                         observation_version="research_v1",horizon_s=horizon)
        self.observation_space=spaces.Box(0,1,(65+1+2*len(ARMS)*len(MODES),),dtype=np.float32)
    def make_metrics(self,net,traffic):
        self.previous=Counter()
        return TimeMetrics(net,traffic)
    def simulation_options(self):
        return pedestrian_options()+["--pedestrian.striping.reserve-oncoming.junctions","0.5"]
    def compute_reward(self,costs):
        delta=self.research.extra-self.previous
        self.previous=self.research.extra.copy()
        return -float(composite(delta,self.priority,self.weights))
    def observation(self):
        base=super().observation()
        extra=[(self.clock+self.time)/86400]
        for a in ARMS:
            for m in MODES:
                extra.extend((self.research.by_arm[a,m]/40,self.research.by_arm_wait[a,m]/1200))
        return np.clip(np.concatenate((base,extra)).astype(np.float32),0,1)
    def metrics(self):
        out=super().metrics()
        r=self.research
        ids=list(r.due)+list(r.seen_people)
        out["average_delay_s"]=sum(r.delay_by_id[x] for x in ids)/max(1,len(ids))
        out["delay_definition"]="speed-loss delay relative to allowed free-flow vehicle speed / 1.39 m/s pedestrian reference, plus vehicle insertion delay"
        out["motorcycle_wait_s"]=out["effective_vehicle_wait_by_mode"]["motorcycle"]["mean_s"]
        out["car_wait_s"]=out["effective_vehicle_wait_by_mode"]["car"]["mean_s"]
        out["pedestrian_wait_s"]=out["roadside_pedestrian_wait"]["mean_s"]
        out["priority_wait_s"]=out[self.priority+"_wait_s"]
        out["composite_cost"]=-self.reward_total
        out["phase_switches"]=r.extra["all","switching"]
        for m in MODES:
            out[m+"_arrivals"]=r.extra[m,"throughput"]
        return out

def priority_action(env):
    # The existing phase program serves vehicle axis and perpendicular crossings.
    scores=[]
    for group in env.signal.arms:
        value=0.
        for a in ARMS:
            for m in MODES:
                served=(a not in group and a!="P") if m=="pedestrian" else a in group
                if a=="P" and m=="motorcycle": served=True # unsignalized exit, equal credit
                if served:
                    w=env.weights["overall"]+env.weights["priority"]*(m==env.priority)
                    value+=w*(env.research.by_arm[a,m]+env.research.by_arm_wait[a,m]/120)
        scores.append(value)
    current=env.signal.phase//4
    return current if scores[0]==scores[1] else int(scores[1]>scores[0])
