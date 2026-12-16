# 課堂專題研究規格 v1.0

## 目的
以 DQN 與 PPO 的學習動態比較為主，SUMO 中興大學校門口（興大路 × 學府路）為實驗環境。不預設任何演算法優勝，不要求數學收斂證明。

## 核心實驗
- 上午 08:00：機車需求較高；整體效率與機車優先。
- 中午 12:00：行人需求較高；整體效率與行人優先。
- 合成需求，不宣稱現地實測。每 30 分鐘初始需求：上午機車240、汽車100、行人80；中午機車100、汽車100、行人220。方向與停車場需求分配需驗證，總量包含停車場機車，不額外重複加計。
- 每個演算法與訓練種子使用一個共用模型；兩時段平衡交替，配對交通種子。
- Time-aware state：既有交通資訊加實際模擬時鐘、分車種排隊及等待。依實際 observation schema 推導維度。
- Discrete phase selection：依路網合法車行／行人服務相位設計。不得繞過黃燈、全紅、行人清空及衝突檢查。既有獨立行人時表須改為可由控制器請求的合法服務。
- Priority-aware Queue-actuated baseline：相同觀測、時段、相位及安全限制。固定規則需公開。
- Composite cost: C_g = 0.4 W_hat + 0.3 D_hat + 0.2 Q_hat - 0.1 F_hat；R = -(0.5 C_all + 0.5 C_priority + lambda S_hat)。以上權重為暫定；lambda 與正規化尺度須在前導測試後凍結。等待與延滯不可混稱；按決策區間計增量。
- 主要交通指標：Average Delay、Composite Objective、上午機車等待、中午行人等待；另報告各族群等待、通行量、未完成、排隊、切換與安全診斷。須明確定義不同用路族群延滯及聚合分母。
- 主要學習指標：Reward、相鄰 checkpoint 相對權重更新、更新向量 cosine、固定探針狀態下 deterministic action change rate、上午與中午驗證曲線。DQN 排除 target 同步；PPO 分開 actor/critic，若共享層則另標。權重變動不等同不穩定或因果證據。

## 暫定預算
沿用 0.2 s 模擬步長、5 s 決策、1800 s 注入 + 900 s 清空、每回合540決策。3 training seeds: 11/22/33；50 episodes/model = 27000 steps；正式預算須前導測試確認後固定。每10回合驗證一次（權重與策略仍逐回合分析），並保留逐回合 checkpoint。驗證 seeds 101–102，測試 seeds 2001–2010，兩場景分別使用共同交通種子。驗證選模以兩場景平均固定 composite cost 最低，平手選早期 checkpoint；最後一次獨立測試所有六模型及一個 baseline，共 140 cases。驗證與測試資料不得用於訓練；測試不可用於調參。多 seed 報告平均與標準差，明確標示未完成案例。

## 安全及已知阻擋
舊 v5 DQN/11 episode19 pedestrian jam。候選 reserve-oncoming.junctions=0.5 僅通過三個固定回歸，尚非新研究驗證。先回歸驗證，再確認兩場景及各合法相位；零碰撞、teleport、jam、未完成等品質門檻先保留，變更需新協定及理由。安全約束不可透過 reward 抵換。新研究重新訓練，不續接舊模型。

## 驗收順序
- [ ] 完整移植及依賴 smoke test
- [ ] 行人 jam 回歸及安全矩陣
- [ ] 上午/中午需求生成與時間/分類 observation
- [ ] 合法相位與 priority baseline
- [ ] 正規化 composite reward 及指標單元測試
- [ ] 權重與策略 logger、固定探針集合
- [ ] Pilot、凍結實驗協定
- [ ] 六模型正式訓練及驗證選模
- [ ] 140 案獨立評估、圖表及報告

敏感度分析選做；梯度衝突、多路口、真實部署不納入核心。所有數值為建議初始設計，非既有成果或現地資料。

## 2026-12-16 精簡協定
新預設 `configs/time_aware_compact.json`；舊 `time_aware_v1.json` 不變。因課堂時間及驗證成本縮減預算，不根據演算法表現挑選設定。新 study 從頭訓練，原本 `results/formal` 保存為歷史前導紀錄，不混入正式排名。總計 300 訓練 + 120 驗證 + 140 測試，另 14 pilot/probe。尚未執行新版實驗，不保證收斂。
