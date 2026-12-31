# Repo Onboarding（程式碼庫導覽）

開始探索陌生儲存庫前，先將 `references/onboarding-map.md` 複製到任務筆記中，只根據實際讀過的檔案填寫；沒有打開過的模組一律放到「Uninspected」區，不要靠資料夾名稱猜測。

## 從設定檔與真實入口點出發

- 先檢視頂層目錄、建置設定檔（`pyproject.toml`、`package.json`、`Cargo.toml`、`go.mod`、`Makefile`）與 CI workflow，確認專案實際如何建置與測試。

- 直接在原始碼中追蹤真實執行入口（CLI 腳本、`main` 函式、HTTP 路由、背景 worker、公開 API 匯出），不要只憑 README 描述下結論。

- 若文件（README、註解、架構圖）與磁碟上的程式碼不一致，同時附上兩處位置標示落差。

## 每項宣稱都附檔案行號證據

- 每一個入口點、子系統職責、資料流與設定來源，都必須附上 `path:line`（或實際指令輸出）。

- 絕不摘要自己沒有打開讀過的檔案；看起來相關但尚未閱讀的目錄或模組，直接列在「Uninspected」。

- 區分已觀察事實（程式碼或指令輸出驗證過）與推測意圖，將尚未證實的猜測降級為待確認問題。

## 實測專案如何建置與測試

- 從 CI 設定或專案 manifest 找出建置、lint 與測試指令，在環境允許時執行最安全的本地驗證並原樣引用指令、exit code 與摘要行。

- 若本地無法執行建置或測試（缺少工具鏈、憑證、外部資料庫或硬體），記錄確切阻礙原因，不可假設測試會過。

## 以具體位置指出風險區域

- 檢查近期高變動熱點（如 `git log --stat -n 20`）與關鍵邊界（驗證授權、密鑰處理、資料持久化、外部網路呼叫、併發與缺測試模組）。

- 每個風險點都必須附上 `path:line` 並說明誤改可能造成的後果，避免只寫「需要更多測試」卻不點名哪個模組。

## 以明確邊界作結

- 導覽地圖結尾必須包含「Uninspected」區，列出未閱讀的目錄、自動生成或第三方 vendored 程式碼、執行環境與維運設定。

- 一份附有檔案級證據且誠實標明邊界的部分地圖，遠勝於靠猜測拼湊的全貌總覽。

## 可用連接器

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) 用於導覽時檢視儲存庫、提交紀錄、CI workflow 與 Pull Request。

- 使用 `muse.connector_search` 尋找其他連接器，並用 `muse.skill_search` 尋找相關 skills。

- 若現有連接器不敷使用，可搜尋維護良好的 API 或 MCP 伺服器並透過 [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md) 設定，或自建連接器。
