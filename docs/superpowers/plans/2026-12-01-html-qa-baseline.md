# HTML 支援：Astra 修改前驗證

provided_by_agent: GPT-6-Astra
provided_by_computer: local Windows workspace
processing_skill: superpowers:verification-before-completion
processed_at: 2026-12-01 Asia/Tokyo

## 基準結果

在尚未出現 HTML 實作變更的工作目錄執行：

```powershell
$env:QT_QPA_PLATFORM='offscreen'
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

結果：98 passed in 51.22s，exit code 0。

這只是原版本回歸基準，不代表 HTML 功能通過。Terra 交付後仍需依 2026-12-01-html-preview.md 完整驗收與重新測試。

## 待驗證

- [ ] 副檔名與安全路徑探索（20 分）
- [ ] 真實 Qt 標題／四欄表格／格式顯示（25 分）
- [ ] 內容安全、外部連結與資源隔離（25 分）
- [ ] 混合格式歷史、重啟與側邊資訊回歸（20 分）
- [ ] 文件、完整測試、差異檢查（10 分）

尚未給最終分數。只有 >95 且必要驗收項目全部通過才可完成。

## Astra 實作中審查：2026-12-01

- 獨立執行檔案服務／閱讀歷史測試：10 passed in 6.73s。
- 發現並重現 HTML sanitizer 的超長 colspan 數字造成 ValueError：`HtmlService.render('<table><tr><td colspan='+('9'*5000)+'>x</td></tr></table>')`，exit 1。原因是先呼叫 int(value)，超出 Python 4300 位數轉換限制。
- 已交回 Terra：先限制數字屬性長度，再轉換；增加對應 RED/GREEN 回歸測試。不允許以提高 Python 的數字上限迴避問題。
- 此為實作中回饋，非最終評分；HTML UI 整合與完整安全測試尚待交付。
