# Time-Aware Traffic Signal Control: DQN vs PPO

中興大學興大路 × 學府路課堂專題。核心為強化學習演算法比較，而非預設 RL 優於傳統控制。

本 repository 從 [final_SUMO v5](https://github.com/Augustine-723/final_SUMO/tree/93fb5e8c6d70fa40206f116abb7a9765d7cfbfff) 選擇性移植工程基礎。舊實驗與模型不列入新研究結果。

## Research scope
- Morning: motorcycle priority; Noon: pedestrian priority.
- DQN and PPO: one shared policy per algorithm and seed.
- Priority-aware Queue-actuated baseline; common legal phase actions and safety constraints.
- Primary learning analysis: reward, online/actor/critic parameter changes, update cosine, fixed-state policy change, scenario-specific validation.
- Traffic evaluation: average delay, priority waiting, composite cost; independent paired test seeds.

## Status
Migration and implementation in progress. No new formal training or evaluation results are claimed. See `docs/research_spec.md` for design and acceptance gates. Legacy code, when imported, is not evidence that the new MDP is implemented.
