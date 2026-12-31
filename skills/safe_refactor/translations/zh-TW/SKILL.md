# Safe Refactor（安全重構）

只要改動大於局部重新命名，編輯前先將 `references/refactor-checklist.md` 複製到任務筆記中邊做邊填；任何無法驗證的不變量都要移到「Unverified」區，不可直接省略。

## 把結構變更與行為變更分開

- 動手改程式碼前，先寫明結構目標與必須維持不變的行為契約（公開介面、回傳值、錯誤型別與副作用）。

- 絕不在同一次變更中混雜重構與修 bug 或新功能；若重構過程中發現 bug，另外記錄或在獨立 commit 修復。

- 列出所有受影響的呼叫端與入口點，包含外部匯出、CLI 旗標、序列化格式與設定鍵，不只看內部輔助函式。

## 先取得綠燈基線

- 編輯前先在未修改的程式碼上跑相關測試套件，記下確切指令、exit code 與通過數；沒有事前基線的重構無法證明行為沒變。

- 若待重構的程式碼缺乏測試，先補上鎖定現行可觀察行為的特性測試（characterization tests），並確認它們在未修改的程式碼上全數通過。

- 若測試工具支援 JUnit XML，保存重構前報告（`before.xml`）以便事後逐一比對測試名稱與結果。

## 小步、可驗證地重構

- 每次只做一項結構轉換（抽函式、搬模組、簡化分支），每一步完成後都重跑基線測試。

- 不可為了讓重構通過而削弱斷言、刪除測試或新增 skip 標記；若測試需要調整 import 路徑，確認它仍驗證相同行為。

- 讓 diff 聚焦在結構目標上，還原無關的格式變動或順手清理，避免干擾行為一致性審查。

## 事後證明行為一致

- 最後一步完成後重跑完全相同的基線測試指令並對照前後輸出，確認通過測試數沒有默默縮水。

- 若有 JUnit XML 且已安裝 `proof_of_work`，執行其 `scripts/compare_tests.py before.xml after.xml`，追查任何消失、新失敗或新跳過的測試。

- 若有動到 Python 測試檔且已安裝 `evidence_code_review`，執行 `scripts/review_tests.py before.py after.py` 確認沒有遺漏斷言或測試案例。

- 執行 `proof_of_work` 的 `scripts/verify.py <project-root>`（必要時搭配 `--min-passed`）確認測試通過且無密鑰、debug 殘留或意外檔案。

## 報告前後對照證據，而非口頭保證

- 報告開頭直接列出重構前後的指令、exit code、通過數，以及事前補上的特性測試。

- 明確列出未驗證的項目（例如效能特性、併發時序、未觸及分支或儲存庫外部的呼叫端）。

- 沒有前後證據不可宣稱「行為未變」或「安全重構完成」；若測試無法執行，請寫明「已重構，行為一致性未驗證」。

## 可用連接器

- 使用 `muse.connector_search` 尋找其他連接器，並用 `muse.skill_search` 尋找相關 skills。

- 若現有連接器不敷使用，可搜尋維護良好的 API 或 MCP 伺服器並透過 [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md) 設定，或自建連接器。
