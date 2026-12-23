# 審計第二大腦 2.0 — Codex
唯一第二大腦版本；安裝完整資料夾（含 references、scripts），舊版已由目前分支移除，Git 歷史可回復。
- [SKILL.md](SKILL.md)：安裝、更新、檢查、修復及日常分流
- [建置與個人化](references/bootstrap.md)：人員、資料夾、模板、依賴
- [審計業務規則](references/audit-workflow.md)：轉換、分類、索引、排程
- [OCR 引擎分流](references/ocr-routing.md)：技能安裝時驗證 PP-OCRv6 繁中模型；PaddleOCR 一般掃描、MinerU 複雜版面；每批動態估算安全工數
- [新舊功能對照](references/parity.md)：靜態盤點及限制
- [法規 PCode 工具](scripts/get_pcode.py)
新版規格 2.7。完整保留舊版業務能力，按需載入，減少重複安裝與過時 MCP 設定。尚未在使用者電腦完成完整端到端安裝驗收；安裝依 Agent 執行，並非獨立的一鍵安裝程式。

- [審計技能白名單及調度](references/routing.md)：非審計技能獨立，按需使用。
- 審核通知為草稿，正式樣板及本機端到端驗收尚待確認。

- [NOCA 選用安裝與驗收](../audit-noca-setup/SKILL.md)：第二大腦更新時按需盤點、授權後增量安裝官方 CLI/Skill 及 Lite 測試；既有 PCIC Playwright 保留。尚未在正式 Windows 環境實測；結果與核心驗收分列。
