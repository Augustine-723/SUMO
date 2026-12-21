# 中興大學校門口號誌研究進度

## 已完成的實驗

- 歷史行人堵塞回歸。舊設定重現一次堵塞，候選設定通過十二案。[回歸結果](phase2.csv)
- Compact 正式實驗。前導通過，六個模型共完成 300 回合訓練、120 次驗證、140 次獨立測試。[測試報告](compact/REPORT.md) · [測試資料](compact/test.csv)
- 原需求模型重播。兩個時段、六個最佳模型與感應式基準共 14 案核對通過。[重播核對表](video-replay.csv)
- 觀察式固定時序。上午 62 秒週期，中午 102 秒週期，20 案與 Compact 測試使用相同路線。[比較圖](fixed/comparison.png) · [固定時序指標](fixed/fixed.csv)

## 三倍需求進度

本次快照已保存 60／160 案個別結果。圖表只納入四種方法、八個案例都有結果且路線雜湊一致的交通種子。DQN 與 PPO 在每組車流內各先平均三個既有訓練模型。圖中的細線是跨交通種子的樣本標準差。

| 場景 | 原需求 | 三倍需求 |
|---|---|---|
| 上午 | [10 組](demand-3x/morning_1x.png) | [3 組](demand-3x/morning_3x.png) |
| 中午 | [10 組](demand-3x/noon_1x.png) | [3 組](demand-3x/noon_3x.png) |

[平均與標準差](demand-3x/summary.csv) · [逐種子對照](demand-3x/paired.csv)

三倍實驗沿用舊權重、超參數和 45 分鐘模擬窗。每個時段、方向與交通類別的需求計數乘三。未完成通行與堵塞案例保留。解讀延滯與等待時需一併查看未完成數。固定組依觀察採 1 秒黃燈並保留衝突保護，其餘控制器採 3 秒黃燈與 2 秒全紅。需求為合成資料。

## 重現

使用 SUMO 1.29.0 及 README 指定的 Python 環境。腳本以同層的 `SUMO_P9_Compact_20261217_033532/results/formal_compact` 讀取原驗證權重與交通需求。固定時序使用 `scripts/fixed_observed.py`。三倍需求使用 `scripts/demand_3x.py`，影片及指標由 `scripts/demand_3x_report.py` 產生，再用 `scripts/demand_comparison_charts.py` 匯出四張比較圖。原始軌跡、MP4 及模型權重保存在本機。
