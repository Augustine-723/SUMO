# Time-aware Traffic Signal Control: DQN vs PPO

Course project: compare DQN and PPO learning dynamics using synthetic morning motorcycle-priority and noon pedestrian-priority NCHU scenarios.

## Run locally (Ubuntu / Python 3.11)
Install SUMO/netconvert 1.29.0 and matching TraCI/sumolib. Example:
```bash
python -m pip install eclipse-sumo==1.29.0 traci==1.29.0 sumolib==1.29.0
python -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-m4-runtime.txt
python -m unittest discover -s tests -p test_time_aware.py
python scripts/time_aware_study.py --output results/pilot_compact --pilot-only
python scripts/time_aware_study.py --output results/formal_compact
```
Default compact protocol: 50 episodes per model, 3 training seeds, validation every 10 episodes with 2 traffic seeds per scenario, final test with 10 traffic seeds per scenario (300 training + 120 validation + 140 test = 560 simulations, plus 14 pilot/probe simulations). The original long protocol is retained in `configs/time_aware_v1.json` and can be selected with `--config configs/time_aware_v1.json`. Use a fresh output directory. Formal run repeats pilot before training. No automatic resumption in the new runner; existing legacy checkpoint utilities are retained separately.

## Status
New implementation candidate, not validated. The two original compatible phase groups jointly serve vehicles and perpendicular pedestrians, with no independent fixed pedestrian timeline. No separate all-pedestrian phase claimed. Candidate pedestrian striping adjustment is enabled only in new environment. Normalizers and switching weight are engineering initial values. Formal results require actual pilot and full independent evaluation; no example data is substituted.

See docs/research_spec.md, configs/time_aware_v1.json, docs/acceptance.md.

See [experiment progress and results](docs/experiment-results/README.md) for the completed Compact study, observed fixed-time baseline, and threefold-demand evaluation snapshot.
