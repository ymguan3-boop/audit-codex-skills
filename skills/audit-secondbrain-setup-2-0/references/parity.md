# 2.2 功能盤點及驗收對照
原始依據：skills/audit-secondbrain-setup/SKILL.md（blob f5444d2d8530878936b06ee40047affc75ffe1a5）。原檔僅保留於 Git 歷史，已從目前分支移除。
| 舊步驟／功能 | 新版位置 | 處理 |
|---|---|---|
| 0–1 環境、Node、Python、Pandoc、Tesseract、中文語系、Selenium | SKILL §2、bootstrap §3 | 保留，按需且缺少才安裝 |
| 2 姓名、職系、單位、職稱、語言、偏好 | bootstrap §1 | 保留兩版聯集，僅缺項詢問 |
| 3–5 Obsidian、Vault 路徑、目錄、開啟 | bootstrap §1–3 | 保留 |
| 6–7 MCP 串接與重啟 | SKILL §2–4 | 官方 CLI 優先、檔案/舊 MCP 備援 |
| 8 CLAUDE.md 個人規則 | bootstrap §2、audit-workflow | 保留，支援 AGENTS.md |
| 9 PCode 查詢 | scripts/get_pcode.py、bootstrap §2 | 保留，嚴格核對法規標題 |
| 10 三種模板 | bootstrap §4 | 原版模板內容保留 |
| 11 index/log | bootstrap §4 | 原位置及內容保留 |
| 12 Web Clipper | bootstrap §4 | 保留 |
| 13 每週排程 | audit-workflow 每週重整 | 保留 ID、時間、全部工作 |
| 14 歡迎筆記 | bootstrap §4 | 保留 |
| 15 最終驗證及排錯 | SKILL §4、bootstrap | 擴充驗收、依賴/權限失敗回報 |
| 調查計畫及配套文件 | audit-workflow 產出 | 委派原有最新專業技能 |
| 工作底稿 | 同上 | 委派原有最新專業技能 |
| 批次／單檔轉換及四層分類 | audit-workflow /資料處理 | 保留全部格式、掃描邊界及來源 |
| 意見抽取、去重、總整理／明細、清理摘要 | 同上 | 保留日期版、完整欄位；清理改可逆且授權 |
| 開工／收工及同步 | audit-workflow 開工 | 保留既有技能；不得發布非公開資料 |
| 版本、冪等與回復 | SKILL §2–4 | 2.0 新增 |
靜態規則對照不等同本機實測。轉換完整腳本未從所查舊 GitHub 路徑取得，舊指南只有摘要；新版提供完整操作規格並要求重用或建置/驗證本機工具。PCode 腳本尚未對正式網站實測；任何失敗均不可標 PASS。
2.1：以本技能為歷史意見分類唯一來源，審計白名單、採購路由、OCR 共用、通知草稿與核復、總決算及判斷書跨宿主補齊。實機驗收仍須執行。
2.2（2026-12-03）：`/資料處理` 掃描件改為 Tesseract 雙工一般預設、複雜版面／表格優先 MinerU；OCR 引擎及語系需驗證、結果保留引擎紀錄與人工抽查；執行檔與模型不放技能資料夾。PaddleOCR 技能不再由 `/資料處理` 自動委派。


## 規格修訂 2.3（2026-12-03）

- /資料處理遇到 OCR 缺少引擎、語系或模型時，依 references/ocr-routing.md 使用可信來源按需自動下載、安裝、設定、驗證後續跑。一般文件採 Tesseract 最多雙工，複雜表格或版面採本機 MinerU 單工。僅提交技能文件，不提交程式、套件或模型。

## 規格修訂 2.5（2026-12-03）

- /資料處理掃描件改採 PaddleOCR 一般文字、MinerU 複雜版面／表格；依賴按需於本機隔離環境下載安裝及驗證，不上傳執行檔或模型。Tesseract 不作為預設。
- OCR 開始前先依文件數、頁數、版面及可用資源提出單工／受控多工建議，說明速度與資源取捨並等待使用者決定；不安全的腳本不可直接多開。

## 規格修訂 2.6（2026-12-03）

- 技能安裝／更新時確認 PaddleOCR 最新穩定相容版及 PP-OCRv6/chinese_cht 模型權重，下載至使用者快取並做繁中樣本驗證；日常處理沿用已驗證模型。
- 每批 OCR 依資料量、頁數、版面、CPU、可用 RAM、GPU/VRAM 及單工峰值 RSS 動態估算 worker 數，先說明速度／資源取捨並等使用者決定；主程序集中寫 checkpoint，舊腳本不可直接多開。

## 規格修訂 2.7（2026-12-23）

- 新增選用 audit-noca-setup、官方 CLI/Skill 檢查及測試路由；原核心驗收、PCode、OCR、Vault、Playwright 及原排程保留。未實測 Windows NOCA 不可判定 PASS；選配不阻斷第二大腦。
