---
name: audit-secondbrain-setup-2-0
description: 審計第二大腦 2.0（Codex）— 官方 Obsidian Skills 與 CLI、自動偵測安裝、既有使用者增量升級及修復。明確輸入「審計第二大腦 2.0 安裝」「審計第二大腦 2.0 更新」「審計第二大腦 2.0 檢查」「審計第二大腦 2.0 修復」「審計第二大腦 2.0 版本」時使用。
---

# 審計第二大腦 2.0 — Codex

## 強制執行契約（2.0，優先於任何舊版指引）
本技能為官方 Obsidian Skills + CLI 遷移入口，不是 MCP Server。僅在明確要求 2.0 時載入，避免與舊版同時執行。以實際工具結果為準，不得宣稱尚未執行的檢查已通過。
官方來源：https://github.com/obsidianmd/obsidian-skills
CLI 文件：https://help.obsidian.md/cli

### 0. 偵測與計畫
先辨識宿主 Agent、OS、shell、權限及網路；讀取既有安裝設定、Vault、排程、原始技能與其 references/scripts，不得盲目執行舊版安裝流程。以唯讀方式檢查 Obsidian 主程式（Windows 安裝登錄、常見路徑及 PATH；macOS Applications；Linux PATH/套件）、版本、CLI（obsidian version/help）、官方技能實際載入位置、Python/Pandoc/OCR/Node 等既有依賴及版本、舊 mcpvault 設定。辨識既有 Vault 路徑及資料夾結構；多個候選時詢問，不自行猜測。無權限或遠端環境無法碰本機時明確停止，不假裝成功。
模式：install（自動辨識全新或遷移）、update（檢查可信上游版本）、check（只讀）、repair（僅修復失敗項）、version（只讀）。先列出差異及操作計畫；安裝軟體、更新、權限提升及排程變更遵守宿主授權與機關政策。

### 1. 缺少才安裝
若 Obsidian 已存在且版本支援 CLI，不重裝；缺少或不相容時依官方下載頁及當前 OS 套件管理器查證套件識別碼、來源與簽章後協助安裝或更新。不得繞過 UAC、沙箱、代理或資安管制。首次 CLI 啟用若需 UI 操作，引導使用者在 Settings > General 啟用；實測 obsidian version/help。既有依賴功能正常則跳過，不無條件更新。
從官方 repo 讀取當前 README 與對應 SKILL.md，依宿主官方安裝方式安裝 obsidian-cli、obsidian-markdown、obsidian-bases、json-canvas；其他按需求。記錄來源 commit SHA，驗證技能可載入；已安裝且相容則跳過。不得把 Skills 誤作 MCP 設定。更新先比對上游版本與差異，保留使用者修改，衝突時停止並報告；不要自動執行上游任意腳本。

### 2. 遷移與操作
保留既有 Vault、原始檔、Markdown、附件、四層查核意見分類、索引、日誌、Templates、Web Clipper、個人規則及排程。先備份待修改的設定和腳本（本機，不上傳）；只補齊缺項。原有 /資料處理、調查計畫、工作底稿、法規 PCode、每週重整、開工收工同步及其他依賴技能維持原有語義。
優先用官方 CLI（明確指定經確認的 Vault，按本機 help 核實參數），未開啟 Obsidian 或 CLI 不可用時用已授權本機檔案操作；舊 mcpvault 只作相容備援，若已正常可保留，不強制新安裝。禁止因 CLI 不可用而繞過權限。寫入前先查目標及內容，失敗時先確認是否已部分寫入，再決定備援；避免重複追加。使用 UTF-8、保留 frontmatter、wikilink、附件及換行；原子寫入與必要備份，避免同時寫入同一檔案。以解析後實際路徑檢查 Vault 邊界及符號連結，不允許越界、任意 eval、刪除或發布。非公開審計資料不得送往未核准 AI 或 GitHub。
舊指引內 MCP 強制安裝、三處 Claude 設定、MCP 必須通過、舊工具名稱等均由本契約取代；不得清除其他 MCP。只更新經授權的宿主設定與已確認的工作規則段落，避免覆寫個人內容；舊排程須按識別碼檢查後更新，不得重複建立。Bases/Canvas 僅按需新增，不改既有分類。

### 3. 冪等性及版本
在本機非同步公開位置保存版本狀態（version.json：schema、skill_version=2.0、官方來源 SHA、宿主、Vault 路徑、backend、已完成 migration IDs、測試結果）；不得記錄憑證或筆記正文。若無狀態檔，從真實環境辨識舊版，勿視為全新安裝。每次重新檢查實際狀態，已成功且仍健康的項目不動；更新只修正必要差異。禁止無條件重建 Vault、覆蓋 CLAUDE.md/AGENTS.md、重跑已處理文件或複製排程。記錄本次變更、備份位置、未完成項；失敗回復本次修改的設定，不刪除使用者新資料。先完成驗證再切換預設 backend。舊技能本身不會因 GitHub 更新而自動更新；首次須安裝本 2.0 技能，後續明確執行更新時檢查上游。

### 4. 驗收
使用獨立測試 Vault 或經授權的隔離測試目錄，實際測試指定 Vault 讀取、中文檔名搜尋、建立、追加、frontmatter、連結、關閉 Obsidian 時備援、重複執行不重裝/不重複寫入、越界拒絕、既有批次轉換及排程相容性。不得用正式資料做破壞測試。分別回報 PASS/FAIL/SKIP 與證據；必要功能未通過則標示未完成、保留舊 backend。不得偽造結果。

## 宿主及舊版業務規則
宿主為 Codex。查證當前 Codex 官方技能安裝目錄及權限設定；不得套用其他宿主的設定格式。保留舊技能 `audit-secondbrain-setup`，僅讀取其 SKILL.md、參考文件及腳本作業務規則來源；若本機缺少，從同一 repo 可信版本取得，先檢查內容再使用。原始來源：https://github.com/ymguan3-boop/audit-codex-skills/tree/main/skills/audit-secondbrain-setup 。舊版的 MCP 強制規定不適用於 2.0。調查計畫與工作底稿仍交由 audit-investigation-plan 與 audit-working-paper；其他相依技能先檢查是否硬編碼 MCP，經授權才局部調整本機設定或相容介面，不任意修改 GitHub 原版。
