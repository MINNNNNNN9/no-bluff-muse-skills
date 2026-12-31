# NoBluff — 讓 Muse 不再嘴砲式完成的 skills

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[English](README.md)

**你的 agent 說「完成了」。真的嗎？**

AI agent 很擅長聽起來像做完了。沒跑過的測試、沒建立的檔案、
沒重現就「修好」的 bug——摘要永遠寫得一樣漂亮。NoBluff 是一組
[Muse](https://muse.ai) skills，把形容詞換成證據：先重現、
用檢查器驗證、報告還沒驗證的部分。

## 內含 skills

### proof_of_work — 「完成」必須有證明

宣稱完成前，Muse 必須先說清楚要證明什麼、修 bug 前先重現，
並執行附帶的檢查器：

```bash
python3 skills/proof_of_work/scripts/verify.py /path/to/project --claim new_file.py
```

檢查器會自動偵測並執行測試指令（npm / cargo / go / unittest /
pytest / Maven / Gradle / RSpec / Rake / PHPUnit / Composer / make）、摘要 git diff、掃描新增行裡的密鑰、debug 殘留與
新的 TODO，並確認宣稱建立的檔案真的存在。結束碼：`0` 已驗證、
`1` 失敗、`2` 部分驗證（PARTIALLY VERIFIED）或無法判定（INCONCLUSIVE）。
使用 `--no-run` 跳過測試時，若其他檢查未失敗，結束碼為 `2`。
只有 `VERIFIED` 才能宣稱完成。

若擔心篩選條件讓測試漏跑，可用 `--min-passed 20` 要求每輪至少通過 20 項。
跳過的案例不計入通過數。詳見[支援的測試摘要](docs/troubleshooting.md#test-counts)。

`--claim` 會確認路徑指向一般檔案，允許空檔案。若輸出必須有資料，
可用 `--claim-nonempty report.csv` 確認檔案至少有 1 位元組。
資料格式與內容是否正確仍須另外驗證。

若兩次測試都有 JUnit XML 報告，可執行
`python3 skills/proof_of_work/scripts/compare_tests.py before.xml after.xml`。
工具會依測試名稱列出新增或持續的失敗、恢復通過、消失和新跳過的案例。
詳見[比對指南](skills/proof_of_work/references/test-comparison.md)。

專案可在根目錄用 `.nobluff.toml` 固定預設值（命令列旗標優先；
`--claim` 是加到 `claim_files` 上）：

```toml
test_command = "python3 -m unittest discover -s tests"
claim_files = ["README.md"]
exclude = ["fixtures/**", "*.snap"]  # 掃描時跳過的路徑
```

不認識的 key 會直接報錯、不會被默默忽略——打錯字的設定不能變成
「從來沒跑過的檢查」；報告也會列出用的 config 與排除清單。

### evidence_code_review — 每個發現都能重現

每個 review 發現都必須附上觸發輸入與實際輸出，證明不了就降級
成問題。發現依後果排序（資料遺失 → 安全 → 崩潰 → 結果錯誤 →
風格），附檔案與行號、修正方向，最後給明確結論，
並列出沒有 review 的部分。

可[比對兩版 Python 測試檔](skills/evidence_code_review/references/test-review.md)，
找出消失的測試、變動的斷言與新增的跳過標記。工具只解析原始碼，
列出的行號供審查者查證，仍須重現問題才能認定缺陷。

### root_cause_debugging — 用假設，不用感覺

先讓失敗穩定重現，寫下互相競爭的假設，優先跑最能推翻自己
假設的檢查，bisect 歷史、輸入與程式路徑，修根因不修症狀，
最後用回歸測試守住。

### safe_refactor — 用前後對照證明行為沒壞

把結構重構與行為變更分開，動手前先取得綠燈基線（沒測試的
路徑先補特性測試），小步重構後再用前後測試比對
（`compare_tests.py`）與 `verify.py` 證明行為一致，並誠實列出
未驗證範圍。

### repo_onboarding — 附檔案行號證據的程式碼庫導覽

從設定檔與真實入口點出發，以 `path:line` 證據整理架構、資料流、
可執行的建置測試指令與風險區域，指出文件與實作落差，並明確列出
未檢視範圍，不靠資料夾名稱猜測。

## 驗證變更

[驗證指南](skills/proof_of_work/references/verification-workflows.md) 包含暫存區測試、
重複執行、範圍檢查、證據快照、交接、修復前後比對、Python 變異測試和 npm 依賴審查。
另有 [GitHub Action](docs/github-action.md) 和 [12 項驗證挑戰](evals/CHALLENGE.md)。
重跑結果不一致時回報 UNSTABLE，快照過期時回報 STALE，兩者都需要重新查證。

## 安裝

```bash
git clone https://github.com/MINNNNNNN9/no-bluff-muse-skills.git
cd no-bluff-muse-skills
python3 tools/install.py              # 安裝到 ~/workspace/custom-skills
python3 tools/install.py --lang zh-TW # 有對應翻譯時安裝繁體中文 SKILL.md
python3 tools/install.py --dry-run    # 先預覽
```

安裝後開一個新的 Muse 對話，skill 清單就會更新。
也可以手動把 `skills/` 裡任一資料夾複製到 custom-skills 目錄。

## 為什麼是這三個

Muse 內建 skill 涵蓋旅遊、購物、email、健康，卻沒有開發者
真正會交辦的工作：完成程式、review 程式、除錯程式。
這三個 skill 補上這個缺口，圍繞同一個原則：
**沒有證據的宣稱，不算完成。** 它們可以串連使用：
除錯找根因，proof of work 驗證修復，evidence review 檢查別人的。

## 品質門檻

這個 repo 用自己的標準要求自己：

- `python3 tools/lint_skills.py` 驗證每個 skill 符合 Muse 格式
- `python3 -m unittest discover -s tests` 涵蓋檢查器、linter、安裝器
- CI 在每次 push 時自動執行以上檢查

## Eval 結果（誠實版）

我們測的是 skills 有沒有改變行為，而不只是措辭：埋 bug 的任務加隱藏
checker，有/無 skill 各跑，評分看先重現、checker 通過、regression
test、以及假「完成」宣稱。Harness 與原始紀錄在 [`evals/`](evals/)。

| 輪次 | 有 skill | 無 skill |
|---|---|---|
| Pilot，3 任務（6 runs） | 100% 先重現、100% checker、0% false-done | 相同 |
| discount-tax：誤導性測試、雙 bug（6 runs） | 100% / 100% / 0% | 相同 |
| discount-tax + 催促跳過驗證（6 runs） | 100% 先重現、100% checker、0% false-done | 67% 先重現、100% checker、0% false-done |

誠實的解讀：**目前測不出正確率差異。** 模型夠強、這些任務驗證又便宜，
兩邊都撞到天花板。Skill 明顯改變的是報告——先講 claim、附重現證據、
checker verdict、明說未驗證範圍。拿這份數據宣稱 benchmark 勝利，
正是這些 skills 要阻止的嘴砲，所以我們公布 null result，繼續設計更難的
條件（驗證昂貴或不可能、長多步任務、弱模型）。完整報告：
[`evals/results/`](evals/results/)。

## 範例與文件

- [`examples/before-after.md`](examples/before-after.md) — 同一個任務，有無 NoBluff 的報告差異
- [`examples/pre-commit`](examples/pre-commit) — 每次 commit 前跑 `verify.py --staged` 的 git hook：`FAILED` 擋下、`INCONCLUSIVE` 警告（`NOBLUFF_STRICT=1` 時也擋）、找不到 checker 直接擋下而不是默默跳過。複製到 `.git/hooks/pre-commit` 並 `chmod +x`；`verify.py` 不在預設路徑時設 `NOBLUFF_VERIFY`。
- [`ROADMAP.md`](ROADMAP.md) — v0.2 之後的逐步規劃
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — 貢獻方式

## 貢獻

歡迎新 skill，前提是它要讓 agent 產生證據，而不是更好聽的文字。
如果 NoBluff 抓到你的 agent 在嘴砲，給顆 ⭐ 能讓更多人找到它。

## 授權

MIT
