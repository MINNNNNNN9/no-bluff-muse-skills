# Evidence Code Review（證據導向程式碼審查）

## 審查變更本身，而非作者

- 先讀 diff，再看周圍程式碼。逐個 hunk 對照宣稱的變更目的，把範圍外改動（scope creep）與程式缺陷分開標記。

- 判斷正確性前先讀涵蓋該改動的測試；新行為缺乏測試本身就是一項發現。

- 比對前後版本實際執行了哪些測試，檢查消失或新跳過的案例是否為改名、篩選條件變動或遺失覆蓋；若斷言被修改，要求提出對應的需求證據。

- 比較兩版 Python 測試檔時，從本 skill 目錄執行 `python3 scripts/review_tests.py before.py after.py`，將輸出的檔案與行號視為待查證問題，重現行為後再認定缺陷（限制見 `references/test-review.md`）。

- 檢查每個被修改函式的呼叫端，而不只看函式本體；多數審查遺漏都發生在已改動與未改動程式碼的邊界。

## 每個發現都必須有證據

- 回報疑似 bug 前，先用最小觸發輸入重現問題，並附上輸入與實際觀察到的輸出。

- 無法重現的疑慮一律降級為「問題」，並說明需要什麼證據才能定案，不可把猜測寫成既定事實。

- 任何關於函式庫或 API 行為的說法都必須對照已安裝版本或官方文件查證，記憶只是假設而非來源。

## 依使用者後果排序

- 依對使用者的破壞程度排序：資料遺失 → 安全漏洞 → 崩潰 → 結果錯誤 → 效能 → 風格（詳見 `references/severity-guide.md`）。

- 每項發現都必須附上檔案與行號、觸發條件與最小修正方向；沒有位置的發現只是意見。

- 若某個類別檢查完沒有問題，明確寫出「已檢查且無發現」（例如「新增行未發現安全問題」）；留白會被解讀為沒檢查。

## 追查常見失效模式

- 檢查錯誤路徑是否吞掉例外、忽略回傳值，或部分寫入導致狀態不一致。

- 檢查所有新輸入邊界的驗證、大小上限與編碼假設，在證明安全前將檔名、URL 與使用者輸入視為不可信。

- 只要出現共享狀態、callback 或重試邏輯，檢查併發與順序假設，並確認同一操作執行兩次會發生什麼事。

- 檢查失敗路徑的資源釋放，包括檔案 handle、連線、鎖與暫存檔。

## Pull Request 模式

- 審查 PR 時遵循 `references/pull-request-mode.md`：鎖定 head commit SHA、抓取該 SHA 的 diff、依同樣證據規則審查，並先在本地撰寫完整草稿。

- 在使用者看過確切草稿並明確核准張貼至該特定 PR 前，不得發佈任何留言；若審查後 head SHA 已移動，張貼前必須重新核對所有發現，且不得在審查時順手 approve 或 merge。

## 以明確結論與審查邊界收尾

- 以 approve、approve with comments 或 request changes 作結，並讓結論對應最高優先級的發現。

- 明確列出未審查的部分（例如自動生成檔案、第三方 vendored 程式碼或需領域專家審核的區塊）。

## 可用連接器

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) 用於審查時讀取儲存庫、diff、Issue 與 Pull Request。

- 使用 `muse.connector_search` 尋找其他連接器，並用 `muse.skill_search` 尋找相關 skills。

- 若現有連接器不敷使用，可搜尋維護良好的 API 或 MCP 伺服器並透過 [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md) 設定，或自建連接器。
