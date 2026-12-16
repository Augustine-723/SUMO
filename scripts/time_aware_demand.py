"""Deterministic synthetic demand, exact class totals and complete bins."""
import csv
import json
from pathlib import Path
from nchu_demand import ARMS, FIELDS, KEYS, PARKING_KEYS, load_counts, load_directions

def allocate(total, weights):
    if total < 0 or not weights or sum(weights) <= 0:
        raise ValueError("invalid allocation")
    raw = [total*w/sum(weights) for w in weights]
    result = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: (-(raw[i]-result[i]),i))[:total-sum(result)]:
        result[i] += 1
    return result

def generate(folder, scenario, spec):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    keys = sorted(KEYS | PARKING_KEYS)
    cells = [(slot,key) for slot in (0,900) for key in keys]
    counts = dict.fromkeys(cells,0)
    for mode,total in spec["demand"].items():
        subset = [(slot,key) for slot,key in cells if key[2]==mode]
        weights = []
        for slot,(a,b,m) in subset:
            w = 1 if mode=="pedestrian" else (0.8 if "P" in (a,b) else (2 if (ARMS.index(a)-ARMS.index(b))%4==2 else 1))
            if scenario=="morning" and a in "EW": w *= 1.3
            weights.append(w*(1.1 if slot==900 else 1))
        counts.update(zip(subset,allocate(total,weights)))
    directions=[]
    path=folder/"counts.csv"
    with path.open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerow(FIELDS)
        for (slot,(a,b,mode)),n in counts.items():
            writer.writerow(["nchu_gate","synthetic","time_aware_"+scenario,"",slot,a,b,mode,n])
            if mode=="pedestrian": directions.append(dict(start=slot,arm=a,forward=n//2,reverse=n-n//2))
    p=folder/"directions.json"
    p.write_text(json.dumps(directions),encoding="utf-8")
    load_directions(p,load_counts(path))
    return path,p
