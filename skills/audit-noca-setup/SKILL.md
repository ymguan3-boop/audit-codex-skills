---
name: audit-noca-setup
description: 審計第二大腦選用的 NVIDIA NOCA 安裝、環境盤點、官方 noca-cli Skill 註冊與隔離驗收。當第二大腦 2.0 更新／檢查／修復或使用者要求 NOCA 智慧匯出 PCIC 時使用；不取代既有 Playwright、Obsidian、OCR 或 GIS 技能。
---

# 審計 NOCA 接頭（v1.0）

NOCA 是選用的桌面／瀏覽器控制後端，不是 AI 模型，也不是 MCP Server。預設使用 Lite：既有本機 AI 選擇操作，NOCA 執行；不另行設定推論 API 或購買額度。仍須遵守主 AI 的額度與資料保護限制。

## 入口與狀態

- 第二大腦「更新」或「安裝」：先唯讀盤點；已有健康實際環境且使用者先前啟用者，僅增量修復或依授權更新。未啟用者列出選配勾選、需求與限制，取得同意才進行 NOCA 安裝。沒有選擇或拒絕即 SKIP，保留核心流程。
- 「檢查」／「版本」：執行唯讀檢查，不啟動 WSL 發行版、gateway 或服務，不下載、不寫入、不註冊、不建 VM；若確認 WSL 已運行且使用者允許進入該發行版，可以在其內再跑檢查。未確認如實標記未驗。
- 「NOCA 安裝／更新／修復」：依 [安裝與增量驗收](references/install.md)，明確列出已存在、需新增、需權限、版本及復原方案。裝完依 [驗收](references/acceptance.md) 實際測試。正式 PCIC 不作安裝煙霧測試。
- 「NOCA 測試」：只使用指定並授權的隔離目標及公開測試頁面。不得用未知 target 或正式桌面。每次實際操作前確認目標、範圍、資料分級。
- 「PCIC 自訂查詢／智慧匯出」：先確認既有 pcic-export 適用範圍；固定查詢走原 Playwright，只有自訂條件或相容故障且可安全操作時，依 [PCIC 路由](references/pcic.md) 使用 NOCA；不得啟動未驗收的 NOCA。

## 執行要點

在宿主允許的 Python 3.10+ 環境執行 `python scripts/probe.py`（路徑相對本技能），輸出不含命令原始輸出及憑證的 JSON；已有本機安裝則由實際 NOCA CLI 的 help 驗證語法。探測結果只是環境就緒證據，不能代替控制器與畫面實測。Linux/WSL 的 NOCA CLI 及 Skill 路徑不能假定與 Windows 原生 Codex 共用。

每次回報核心第二大腦與 NOCA 各自狀態：PASS / FAIL / SKIP / 未驗；只有實際端到端測試成功且機關允許的操作範圍才能標 PASS。NOCA 失敗、停止或未安裝時仍保留既有 Playwright、正式 Vault、其他技能及所有核心驗收；不宣告已安裝或代替政府網站權限。

所有憑證、Cookies、下載資料、畫面及執行紀錄留於已核准的本機或機關隔離環境；不得送到未核准 AI、GitHub 或 GeoLibre 分享。真實 PCIC 帳密、憑證、多因素驗證本人操作，AI 在登入完成前不擷取登入畫面、不讀取密碼、不代登入。安裝不得關閉 UAC、機關防護、TLS、瀏覽器沙箱或同源政策；僅驗證安全配置且授權後開啟控制器；禁止把控制器或 CDP 公開到網際網路。現在的 NOCA 瀏覽器預設部分防護關閉，未確認安全配置不可用於公務系統。
