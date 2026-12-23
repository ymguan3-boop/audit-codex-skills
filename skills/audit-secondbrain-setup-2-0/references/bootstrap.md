# 建置與個人化（僅安裝／修復缺項時載入）
## 1. 確認使用者與 Vault
先讀取經授權的既有 CLAUDE.md、AGENTS.md 及本機設定；只詢問未填且使用者願提供的姓名、職系、單位、職稱、語言（預設繁體中文）、回答偏好（預設專業簡潔、邏輯清楚、白話、提供接續建議及適時提醒 /資料處理）。可略過個資，不用 OS 帳號推定姓名。新使用者確認 Vault 路徑（Windows 可建議使用者家目錄下 secondbrain），多個候選時確認正確位置；不得搬動、重建既有 Vault。既有設定以使用者確認為準。
## 2. 建置清單
在確認的 Vault 內僅建立不存在的目錄：
- 資料蒐集/
- 資料處理/1.基本資料分析/
- 資料處理/2.法規或函示/
- 資料處理/3.查核意見/
- 資料庫建置及產出/調查計畫/
- 資料庫建置及產出/工作底稿/
- 資料庫建置及產出/分析報告/
- 工作日誌/
- Templates/
不得另建舊指南中不一致的「創作庫」「知識庫」等平行結構；既有自訂目錄保留。新 Vault 用 Obsidian 開啟（必要時引導 UI）。既有 Vault 先確認已登錄。
在根目錄建立或補齊 CLAUDE.md（供既有審計技能讀取）及宿主支援的 AGENTS.md 入口；若已存在，備份後僅合併必要缺項／版本受管區塊，不能覆寫原有個人內容。AGENTS.md 指向 CLAUDE.md 並要求實際讀取，不假定任何宿主會自動載入；在 Vault 外啟動時先指定 Vault。CLAUDE.md 須包含使用者確認的資料、語言、三層結構、分類、/資料處理、四層意見、索引及文件生成規則；把本技能 references/audit-workflow.md 的業務規則及現有 audit-investigation-plan、audit-working-paper 的入口/必要規則以本機可讀的相對路徑連接（必要時複製業務規則至 Vault 非公開受管檔）；不得硬編碼舊 MCP 呼叫。用戶拒絕提供個資時仍可建置。
於 Vault 根目錄檢查 get_pcode.py；已有且能正確查詢／驗證法規名稱者保留，否則經同意部署本技能 scripts/get_pcode.py（備份原檔）。不得把未知 PCode 當成正確；逐一確認正式法規頁及名稱。檢查 convert_all_to_md.py 或現有轉換工具（有就重用），若無，可由 Agent 按 audit-workflow.md 執行各格式轉換或建立並測試本機腳本；舊 OpenCode 指南只有轉換腳本摘要，不能假裝已附完整程式。未通過轉換測試標示未完成。
## 3. 依賴及相容性
- Obsidian 及 CLI：官方版本與 CLI help 實測；未安裝才用經核實的官方套件或安裝程式，必要時使用者操作 Settings > General 啟用 CLI。Windows 查登錄、LOCALAPPDATA、ProgramFiles、PATH；macOS /Applications；Linux PATH/套件。不可繞過 UAC、機關政策、sandbox。
- Python：依腳本支援版本檢查；Pandoc（docx）、pandas + openpyxl（xlsx）、PyMuPDF（pdf）、PaddlePaddle + PaddleOCR（技能安裝／更新時檢查最新相容繁中模型，預設 PP-OCRv6/chinese_cht；依 ocr-routing.md 驗證模型與快取）、Selenium + webdriver-manager（PCode），另檢查 tabulate（pandas to_markdown 如需）。`pytesseract` 僅在選用其 Python API 的腳本時需要。MinerU 是複雜版面／表格的選用工具，獨立安裝於 uv tool 環境並把模型保留在使用者模型快取；不複製執行檔、套件或模型到技能資料夾。以已核准環境/venv 安裝缺項，使用實際 interpreter 檢查 import，勿無條件 pip upgrade。`/資料處理` 的 OCR 引擎和本機檢查依 ocr-routing.md；技能安裝／更新時檢查並驗證 PP-OCRv6 繁中模型；批次確含掃描件且缺少所需引擎或模型時，按需自動安裝並驗證後接續處理；非掃描件不安裝 OCR 工具。Node/npm/npx 只在官方技能安裝方式或其他必要功能依賴時檢查；Windows Git Bash PATH 不等於未安裝，先找實際路徑。網路只在安裝、更新、法規查詢等需要時測試。Pandoc 找不到先查實際位置；瀏覽器 driver 需相容且經授權下載。
- 安裝官方 obsidian-cli、obsidian-markdown；Bases/Canvas 保留支援但使用時才安裝 obsidian-bases、json-canvas；defuddle、knap、headless 等按需，查官方當前 README 及宿主支援。記錄來源 SHA，不盲跑腳本。官方 CLI 不是 MCP；舊 mcpvault 只作選配，無需強制 npm 全域安裝或修改三份 Claude 設定。
- NOCA 為選用項目。由 [audit-noca-setup](../../audit-noca-setup/SKILL.md) 負責唯讀盤點及已授權的增量安裝。若只同步第二大腦主資料夾，先從本倉庫同一可信 commit 同步 `skills/audit-noca-setup/` 全目錄；不在 Vault 內安裝。安裝需確認宿主/WSL、Docker、控制器、官方 Skill、版本及隔離測試；拒絕、失敗或不適用皆獨立記錄，不重建或阻斷原系統。實際 NOCA 版本與啟用狀態保存在機關核准的本機非同步位置，不寫入公開 GitHub。
## 4. 初始檔案與模板
在 Templates/ 建立下列三個模板（僅缺少才建立）。若 Templater 已啟用且獲准，沿用原語法；未啟用則不得讓未渲染的 <% ... %> 進入正式筆記：由 Agent 按日期及欄位填入實值，或經使用者同意設定 Templater。不得強制安裝第三方插件。

### Templates/工作日誌.md

```markdown
---
date: <% tp.date.now("YYYY-MM-DD") %>
week: <% tp.date.now("YYYY-[W]WW") %>
day: <% tp.date.now("dddd", 0, tp.file.title, "MM/DD（E）") %>
type: 工作日誌
tags:
  - 工作日誌
---

# <% tp.file.title %>

---

## 📋 今日工作

-

**案件進度**：

---

## 💡 今日反思

>

---

## 明日優先事項

1.
2.
3.
```

### Templates/週計畫.md

```markdown
---
week: <% tp.date.now("YYYY-[W]WW") %>
date_start: <% tp.date.now("YYYY-MM-DD", -tp.date.now("d") + 1) %>
date_end: <% tp.date.now("YYYY-MM-DD", 7 - tp.date.now("d")) %>
type: 週計畫
tags:
  - 週計畫
---

# <% tp.date.now("YYYY-[W]WW") %> 週計畫

> <% tp.date.now("MM/DD", -tp.date.now("d") + 1) %> – <% tp.date.now("MM/DD", 7 - tp.date.now("d")) %>

---

## 📋 本週工作重點

| 日期 | 案件/事項 | 進度 |
|------|------|------|
| | | |

---

## 📧 本週重要事項

- [ ]

---

## 本週每日連結

- [[<% tp.date.now("MM/DD", -tp.date.now("d") + 1) %>（一）]]
- [[<% tp.date.now("MM/DD", -tp.date.now("d") + 2) %>（二）]]
- [[<% tp.date.now("MM/DD", -tp.date.now("d") + 3) %>（三）]]
- [[<% tp.date.now("MM/DD", -tp.date.now("d") + 4) %>（四）]]
- [[<% tp.date.now("MM/DD", -tp.date.now("d") + 5) %>（五）]]
```

### Templates/知識庫頁面.md

```markdown
---
title: ""
type: 知識庫
source: ""
created: <% tp.date.now("YYYY-MM-DD") %>
tags: []
related: []
---

#

> 原始資料：
> 整理日期：<% tp.date.now("YYYY-MM-DD") %>

---

## 核心概念



---

## 與我工作的連結



---

## 內容缺口（待補）

- [ ]
```

### 資料庫建置及產出/分析報告/index.md

```markdown
---
title: 知識庫索引
type: index
updated: [今天日期]
---

# 知識庫索引

> 最後更新：[今天日期]
> 這是你的 AI 知識庫目錄。每次知識重整時會自動更新。

---

目前知識庫是空的。當你開始用 Web Clipper 收集法規、案例，
每週知識重整就會把資料消化成知識庫頁面，顯示在這裡。

| 頁面 | 一行摘要 |
|---|---|
| （等待第一次知識重整） | |
```

### 資料庫建置及產出/分析報告/log.md

```markdown
---
title: 知識庫操作紀錄
type: log
---

# 知識庫操作紀錄

---

## [[今天日期]] 初始化 | 建立第二大腦

**操作類型：** 初始化

**建立的結構：**
- 資料蒐集/（原始資料）
- 資料處理/（已轉換分析）
- 資料庫建置及產出/（產出文件）
- 工作日誌/（工作紀錄）
- Templates/（模板）
- CLAUDE.md（工作規則）

**下一步：** 用 Web Clipper 開始收集你的第一份法規或案例！
```

初始 index.md、log.md 僅不存在時建立，替換今天日期占位符；歡迎筆記僅缺少時建立（說明三層目錄、分類、/資料處理、查核意見搜尋、調查計畫／工作底稿、Web Clipper、每週重整及常用指令）。Obsidian Web Clipper 預設 Vault 與 Folder 指向資料蒐集/，如未安裝或設定錯誤，依授權引導瀏覽器官方擴充安裝與設定，驗證剪藏測試，既有設定正確不重做。

## 按需新增審計產出目錄
原資料庫建置及產出/ 下首次需要時才補建調查報告、審核通知、核復及改善追蹤、總決算審核意見、重要政府審計資訊、採購申訴簽文；以案件識別、機關、來源、版本連結。不搬移歷史資料；原個人設定、三模板、排程不變。掃描件依 ocr-routing.md 分流；若無舊 convert_all_to_md.py，按業務規則逐檔處理，不假稱腳本存在。
