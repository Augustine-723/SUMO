# Time-aware Traffic Signal Control: DQN vs PPO

Course project: compare DQN and PPO learning dynamics using synthetic morning motorcycle-priority and noon pedestrian-priority NCHU scenarios.

## Run locally (Ubuntu / Python 3.11)
Install SUMO/netconvert 1.29.0 and matching TraCI/sumolib. Example:
```bash
python -m pip install eclipse-sumo==1.29.0 traci==1.29.0 sumolib==1.29.0
python -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-m4-runtime.txt
python -m unittest discover -s tests -p test_time_aware.py
python scripts/time_aware_study.py --output results/pilot --pilot-only
python scripts/time_aware_study.py --output results/formal
```
Use a fresh output directory. Formal run repeats pilot before training. No automatic resumption in the new runner; existing legacy checkpoint utilities are retained separately.

## Status
New implementation candidate, not validated. The two original compatible phase groups jointly serve vehicles and perpendicular pedestrians, with no independent fixed pedestrian timeline. No separate all-pedestrian phase claimed. Candidate pedestrian striping adjustment is enabled only in new environment. Normalizers and switching weight are engineering initial values. Formal results require actual pilot and full independent evaluation; no example data is substituted.

See docs/research_spec.md, configs/time_aware_v1.json, docs/acceptance.md.
