# HTML 支援：Astra 最終 QA

provided_by_agent: GPT-6-Astra
provided_by_computer: local Windows workspace
processing_skill: superpowers:verification-before-completion
processed_at: 2026-12-01 Asia/Tokyo

## 結論

驗收通過：98/100（嚴格大於 95）。這是針對計畫範圍的工程評分，不是安全保證或完整瀏覽器相容度分數。Terra 使用 gpt-6.1-terra 實作，Astra 主代理獨立檢查程式差異、執行測試及檢視 Qt 截圖。

## 證據與評分

| 項目 | 分數 | 實際驗證 |
|---|---:|---|
| 探索與唯讀 | 19/20 | test_vault_service：大小寫 .md/.html/.htm、UTF-8 BOM、非檔案、dot hidden、Windows hidden、解析越界；UI 測試確認來源 bytes 不變。實際 symlink 因 WinError 1314 跳過，扣 1 分；受控 resolve 越界測試通過，源碼在列出與讀取時均檢查 resolved containment。 |
| HTML 顯示 | 24/25 | test_html_service：Unicode/entities、四欄 QTextTable、清單/pre/code、rowspan/colspan、文件/片段、破損標記；Astra 檢視 .diagnostics/html-preview-synthetic.png，標題、粗斜體、清單與合併儲存格可讀。預設表格沒有明顯邊框，視覺辨識仍可改善，扣 1 分。 |
| 安全與資源 | 25/25 | HTMLParser allowlist、屬性重新逸出、移除 head/script/style/iframe/object/embed 等主動內容，圖片轉 alt；阻擋事件/CSS URL/危險 scheme/帳密 URL；UI 驗證 ImageResource、StyleSheetResource 返回 None，不送 HTML 到 Markdown context。既有連結安全測試在全套通過。 |
| UI／歷史／回歸 | 20/20 | test_html_preview：tree 選取、HTML 不作 Markdown、字級、混合返回前進、重啟/捲動位置、舊 context 拒收、讀取失敗保留預覽與歷史、連結錯誤訊息保留。TaskService 明確只解析 .md。 |
| 文件與驗證 | 10/10 | README 已列出格式、UTF-8、HTML 子集、不執行 JS/不載入圖片、Markdown-only 索引；計畫/狀態紀錄與 RED/GREEN 證據齊備；完整回歸與 diff check 通過。 |

## Astra 獨立測試紀錄

```powershell
$env:QT_QPA_PLATFORM='offscreen'
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider -rs
```

最終含 Windows 隱藏屬性修正：113 passed, 1 skipped in 60.80s，exit 0。跳過原因是 Windows 不授予測試建立 symlink 的權限，並非測試已通過。未更動 ACL。Terra 獨立執行亦回報 113 passed, 1 skipped；Astra 不以此代替自己的結果。

## 審查中退回並修正

1. 超長 colspan 數字造成 Python int 轉換例外：Astra 實際重現 exit 1，Terra 增加長度界限及回歸測試，最終通過。
2. 開檔失敗後連結片段的成功訊息覆蓋錯誤：Astra 與 Terra 測試重現，caller 現檢查 False 並返回，最終通過。
3. HTML 被 Markdown TaskService 當作任務：完整套件重現失敗，新增 .md 過濾，最終通過。
4. 既有 private 開檔介面期待拋例外：依 UI 安全錯誤處理需求改為 bool，測試現明確驗證 False、錯誤訊息、preview/history/current 全部保留，而非刪除保護斷言。
5. Windows hidden 屬性補齊：Terra RED 後加入 hidden/system attribute 檢查；最終全套包含此回歸。

上述均為實作中回饋，未將未完成版本評為通過；最終無未解決的必要驗收失敗。

## 邊界與交付

- 這是 Qt 安全 HTML 子集，不是完整網頁瀏覽器；沒有 JavaScript、完整 CSS、外部圖片或 HTML 全文索引。已按核准計畫與 README 明示。
- 圖片只顯示 alt；相對 HTML 連結不轉換成 wikilink。內部片段導航未列為本版必要功能。
- 真實 symlink 的 OS 整合驗證仍受環境限制；已有實際 pathlib.resolve containment 程式碼與受控邊界測試，未聲稱實際 symlink 測試通過。
- 僅修改本專案。未修改使用者 Vault 文件、啟動 BAT、ACL，未停止正在執行的 app，未 commit/push。
- 重新啟動現有桌面 BAT，刷新所選 Vault 後可在檔案樹選取 .html/.htm 預覽。
