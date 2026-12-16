"""Evidence-only report: no synthetic performance numbers."""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def report(root):
    root=Path(root)
    rows=list(csv.DictReader((root/"test.csv").open()))
    lines=["# Independent evaluation","", "|Scenario|Method|Delay mean ± SD (s)|Priority wait mean ± SD (s)|Composite cost mean ± SD|","|---|---|---|---|---|"]
    for n in ("morning","noon"):
        fig,ax=plt.subplots()
        for method in ("priority_actuated","DQN","PPO"):
            group=[r for r in rows if r["scenario"]==n and r["method"]==method]
            vals=[np.array([float(r[k]) for r in group]) for k in ("average_delay_s","priority_wait_s","composite_cost")]
            lines.append("|"+n+"|"+method+"|"+"|".join(f"{v.mean():.3f} ± {v.std(ddof=1):.3f}" for v in vals)+"|")
            ax.scatter(vals[0].mean(),vals[1].mean(),label=method)
        ax.set(xlabel="Average speed-loss delay (s)",ylabel="Priority waiting (s)",title=n);ax.legend();fig.savefig(root/f"pareto_{n}.png");plt.close(fig)
    for metric in ("episode_reward","online_relative_change","actor_relative_change","critic_relative_change","online_cosine","actor_cosine","critic_cosine","morning_policy_change","noon_policy_change"):
        fig,ax=plt.subplots()
        for f in sorted((root/"models").glob("*/learning.csv")):
            data=list(csv.DictReader(f.open()))
            pairs=[(int(r["environment_steps"]),float(r[metric])) for r in data if r.get(metric)]
            if pairs:ax.plot(*zip(*pairs),label=f.parent.name)
        ax.set(xlabel="Environment steps",ylabel=metric);ax.legend();fig.savefig(root/(metric+".png"));plt.close(fig)
    lines+=["","SD is descriptive across evaluation cases, not an independent-seed confidence interval. Parameter changes are within-network diagnostics. Synthetic demand; no field deployment claim."]
    (root/"REPORT.md").write_text("\n".join(lines),encoding="utf-8")
