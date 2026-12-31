# Proof of Work（完成證明）

## 先寫清楚宣稱，再開始驗證

- 開始修改任何程式碼前，先寫下這項任務的「完成」定義：具體可觀察的行為、應存在的檔案，以及能證明結果的指令。

- 區分你實際修改的部分與僅閱讀或規劃的部分。只有修改的部分需要證明，也只有已驗證的部分可以宣稱完成。

- 把自己的摘要視為待查證的宣稱，而不是證據。證據必須是指令輸出、測試結果、git diff 或從磁碟讀回的檔案內容。

- 若改動超過單行修正，編輯前先將 `references/claim-checklist.md` 複製到任務筆記中並邊做邊填；填不出來的項目移到「Unverified」區，不要直接刪掉。

## 先重現，再修復

- 處理 bug 時，動手修改前先重現問題，並保留失敗輸出以便修復後直接比對。沒有看過失敗的修復只是猜測。

- 修復後重跑同一道重現步驟並直接對照前後輸出；若兩次皆產出 JUnit XML，執行 `python3 scripts/compare_tests.py before.xml after.xml`（詳見 `references/test-comparison.md`），分別回報新增失敗與既有失敗，並追查消失或新跳過的測試。

- 若專案有測試套件，補上或更新一個「沒修前會失敗、修完會通過」的測試，並在報告中寫出測試名稱。

## 用內建檢查器驗證

- 回報任何程式任務完成前，從本 skill 目錄執行 `python3 scripts/verify.py <project-root>`，並用 `--claim` 列出每一個宣稱建立的檔案；若輸出不得為空，改用 `--claim-nonempty`。

- 照字面解讀判定結果：只有 `VERIFIED`（exit 0）能宣稱完成；`FAILED`（exit 1）必須修復指定項目；`PARTIALLY VERIFIED` 或 `INCONCLUSIVE`（exit 2）必須說明哪些通過、哪些未驗證及原因。

- 善用 diff 模式：預設掃描工作區與未追蹤檔案，commit 前用 `--staged`，review 分支提交用 `--since <ref>`。在非 git 目錄中掃描不完整，結果必為 inconclusive，絕非 verified。

- 若自動偵測挑錯或找不到測試指令，改用 `--test-command` 指定；專案亦可在根目錄 `.nobluff.toml` 固定設定。不可默默跳過測試或宣稱未跑過的測試已通過。

- 優先處理所有機密外洩警訊，並移除或說明保留的 debug 殘留與新增 TODO。更多進階流程（快照、重複執行、範圍檢查）請查閱 `references/verification-workflows.md`。

## 像審查者一樣檢查 diff

- 結束前通讀完整 diff，排查超出任務範圍的修改、意外格式變動與不記得改過的檔案。

- 確認改動已處理隱含邊界情況（空輸入、缺檔、外部呼叫失敗路徑），並還原或說明與宣稱無關的 hunk。

## 報告證據，不用形容詞

- 報告開頭直接列出判定結果、實際執行的指令、測試摘要行與 diff 統計，不要只寫「一切正常」。

- 誠實說明尚未驗證的項目（例如硬體行為、線上服務或無法測試的平台）；未驗證可以接受，隱瞞不行。

- 沒實際跑過的程式碼不可寫「已修復」、「已完成」或「可正常運作」，請改寫「已修改」並說明需要什麼檢查來證明。

## 可用連接器

- 使用 `muse.connector_search` 尋找其他連接器，並用 `muse.skill_search` 尋找相關 skills。

- 若現有連接器不敷使用，可搜尋維護良好的 API 或 MCP 伺服器並透過 [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md) 設定，或自建連接器。
