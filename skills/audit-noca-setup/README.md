# 審計 NOCA 安裝暨智慧操作技能

整合 NVIDIA Open Computer Agent（NOCA）與審計第二大腦 2.0 / Codex。NOCA 不是模型，而是操作桌面、網頁瀏覽器及終端機的工具；本技能協助 AI 按需偵測、安裝官方 NOCA、註冊官方 noca-cli Skill、設定專用測試目標及驗收。採 **Lite 模式**，由既有 AI 判斷流程，不必額外設定 NOCA 推論模型 API；既有 AI 使用額度及其他服務費用仍適用。NOCA 上游為 Apache-2.0，本倉庫提供原創審計調度／唯讀診斷，不附 NOCA 執行檔或模型。

> **現階段成果**：第二大腦規格 2.7、選配安裝路由、公開測試驗收規則及 PCIC 動態操作備援已整合。唯讀診斷腳本通過 7 項模擬單元測試及 Linux 主機實際唯讀盤點；Windows/WSL2 真實安裝、NOCA 控制器與 PCIC 雲端服務網未實測，不能宣告已可操作正式機關系統。上帝之眼與 GeoLibre 的專用自動接頭另待實作。

## 1. 使用前準備

- 使用本機 Codex（Windows 11 可透過 WSL2 Ubuntu）；一般 ChatGPT 網頁對話不會自動取得本機控制權。
- 需 Docker/Linux engine、Cosign、NOCA CLI、已註冊並允許操作的測試桌面；Windows 原生 Codex 與 WSL2 的技能路徑分開。
- 官方 NOCA 目前為早期工具，Linux 管理端與 Linux target 存在受管部署限制，應依 [平台要求](https://docs.nvidia.com/noca/docs/quickstart/requirements) 實測。Windows target 也須另外配置控制器，不在正式公務桌面擅開 SSH、服務或網路端口。
- 優先以專用測試帳號、隔離桌面及公開／虛構資料驗收。NOCA 目前預設瀏覽器配置會關閉部分安全防護，正式 PCIC 必須先通過安全配置與機關授權。

## 2. 從 GitHub 更新到本機

[下載 audit-codex-skills](https://github.com/ymguan3-boop/audit-codex-skills) 或同步已有本機 checkout。先檢查 `git status`，工作區乾淨才用 `git pull --ff-only`；有個人修改先核對、備份或合併，不覆寫。把下列**完整資料夾**同步至你目前 Codex 使用的 Skill 搜尋目錄（包含子目錄；先備份現有版本）：

- `skills/audit-secondbrain-setup-2-0/`
- `skills/audit-noca-setup/`
- `skills/pcic-export/`（既有腳本保留；新版增加動態操作路由）

不要同時啟用歷史第二大腦入口。確認新 Codex 工作階段可載入兩支新/更新技能。若直接使用「審計第二大腦 2.0 更新」，Agent 應先核對安裝位置和目前版本，缺少 NOCA 選配技能時再由同一可信 commit 取完整資料夾，既有 Vault 和資料不重建。

接著使用下方簡短指令：

| 在 Codex 輸入 | 執行內容 |
|---|---|
| 審計第二大腦 2.0 更新 | 更新既有技能及依賴，盤點 NOCA 選配；只有使用者同意才安裝或修復缺項 |
| NOCA 檢查 | 唯讀列出環境缺口，不啟動 WSL、服務、下載或變更設定 |
| NOCA 安裝 | 確認授權、官方 release、環境；按差異裝 CLI 及官方 noca-cli Skill；隔離測試 |
| NOCA 更新 | 比對已裝版本、備份變更項、取得授權後增量更新及重驗 |
| NOCA 測試 | 針對已核准隔離桌面，實際畫面、公開網站、下載檔案驗證 |
| NOCA 修復 | 只修復已診斷缺項，保留原配置及其他技能 |
| 使用 NOCA 自訂匯出標案 | 只有已通過安全驗收且機關核准後才執行；本人登入後查詢及匯出 |

詳細參閱 [安裝與增量更新](references/install.md)、[驗收](references/acceptance.md)、[PCIC 路由](references/pcic.md) 和 [官方 NOCA](https://docs.nvidia.com/noca/docs/overview)。

## 3. 可複製提示詞與應用案例

### A. 第一次安裝與檢核（測試環境）

> 使用 audit-noca-setup 技能，先唯讀檢查我目前的 Windows 11、WSL2、Docker、Cosign、NOCA CLI 與 Codex Skill 安裝狀態。只列缺項、官方來源、預計變更及所需權限；未獲我同意不要安裝。等我同意後只安裝缺少的部分，並以隔離測試桌面執行 Lite 煙霧測試。保留既有第二大腦、Vault、Skill 與 MCP 設定；逐項列 PASS/FAIL/SKIP/未驗和證據。

適用：新電腦或既有第二大腦升級。成功標準為 CLI、Skill、gateway、目標及真實操作各自通過；不是僅看到版本號。

### B. 公開資料蒐集與下載檢查（推薦第一次實際試驗）

> 使用 NOCA Lite，在我核准的隔離測試桌面開啟政府資料開放平台（data.gov.tw），搜尋公開的道路工程資料集。[機關／縣市]、[時間範圍]。若找到符合條件且允許下載的 CSV，將其下載至我指定的測試目錄，不登入或上傳任何公務資料。確認來源網址、資料更新日期、檔案名稱、SHA256、欄位與實際資料列數；找不到則說明，不以其他資料冒充。

適用：資料蒐集或驗證 NOCA 能否正確操作頁面。已有直接公開 API 能完成同一任務時，正式工作優先使用 API；測試時才特別指定 NOCA。保留來源，不宣稱公開資料等於完整查核母體。

### C. PCIC 標案管理自訂匯出（正式使用前先核准）

> 使用 pcic-export 與 audit-noca-setup 技能，依我指定的查詢條件匯出公共工程雲端服務網標案：[機關]、[年度起訖]、[發包預算範圍]、[是否含所屬機關]、[報表與欄位]。先確認機關授權、瀏覽器安全配置和本機 AI 資料處理環境；開啟核准的專用瀏覽器後暫停，讓我本人登入。登入完成並由我確認後才進入查詢介面；依實際欄位填入條件，核對後下載 Excel。留存條件、來源、查詢日期、SHA256、欄位、筆數與缺漏，交由原審計第二大腦依規則歸檔。不得修改標案、送出簽核、存取非授權資料或上傳資料至外部 AI/GitHub。

適用：有權使用的機關端查詢。固定宜蘭縣全額度查詢仍沿用可靠的 `pcic-export --yilan` 流程（即 `run_export.py --yilan`）；自訂條件或頁面改版才考慮 NOCA。前置未驗收時不得執行正式 PCIC，且不以定值或示例說已完成。

### D. Excel 查核與第二大腦交付

> 確認這份我已授權的本機 Excel 與前次匯出檔是否同一報表及篩選範圍；先用既有 Python / Excel 資料工具讀取欄位與筆數，只有資料無法直接取得時才由 NOCA 操作核准的本機測試桌面。列出缺漏、重複、變更與可能異常，保留來源快照及原始檔，不更動原表；經我確認後再交給第二大腦製作工作底稿。不得把初步異常當成正式審計結論。

適用：匯出成果的複核及交付；數值分析維持原確定性程式，NOCA 只是操作備援。

### E. GeoLibre 與上帝之眼跨工具工作流（後續設計範例，非已完成整合）

> 使用既有 GeoLibre 一般版技能，依公開資料分析[地區]的道路開挖點及距離[門檻]內的人孔蓋；先確認資料來源、時間與門檻。對結果產生 map.geolibre.json、result.geojson、result.xlsx、summary.json、report.md 等檔案。以核准的本機操作環境開啟上帝之眼・台灣版，若已有支援的匯入功能，先讓我確認資料格式及目標，利用既有匯入功能載入結果，核對圖層數、圖徵數、座標系統、來源及地圖呈現；針對疑點用既有空間分析程式再次驗證並保存證據。不得將受限資料發布 Share 或 GitHub。任何格式不支援或工具未安裝應明確標示，不假稱已整合。

適用：日後 NOCA 與既有 GIS 工具協作的驗證方案。專用橋接器、上帝之眼 AI 空間助理的新按鈕、自動回饋迴圈尚未加入本次更新；可用人機協同測試驗證可行性。GIS 交由 Python/QGIS/Cesium 原引擎計算，3D 畫面不得替代現勘或直接認定缺失。

### F. 發生問題時，回復並繼續原有工作

> 執行「NOCA 修復」，先判斷是否為 CLI 未註冊、WSL/Docker 尚未運行、控制器未就緒、畫面權限或官方版本相容性。只修該項，禁止為了跑通而關閉安全防護。若無法修復 NOCA，保留原 PCIC Playwright、PCode、OCR 及 Vault 流程，列明哪個功能仍未驗收，讓第二大腦可繼續非 NOCA 任務。

## 4. 排查與測試證據

唯讀診斷（從本技能資料夾內執行，Python 3.10+）：

```bash
python scripts/probe.py
cd scripts
python -m unittest -v test_probe
```

Probe JSON 只代表執行當下的必要條件狀態，刻意不輸出憑證或原始命令內容。Windows 執行僅列 WSL 狀態，不啟動新 WSL；已核准且運行中的 WSL 需在其內重跑。實際操作證據另依 acceptance.md 測試；正式機關資料需經核准。

若測試未通過，NOCA 可標 FAIL/SKIP/未驗；不阻止第二大腦其他必要驗收與功能。不要將單元測試當成正式安裝證明。

## 5. 官方資源

- [NVIDIA NOCA 原始碼與 Releases](https://github.com/NVIDIA/NOCA)
- [官方安裝](https://docs.nvidia.com/noca/docs/quickstart/installation)／[快速啟動](https://docs.nvidia.com/noca/docs/quickstart)
- [CLI Skill 安裝](https://docs.nvidia.com/noca/docs/docs/artifacts-and-skills#local-agent-skill)
- [Lite 操作模式](https://docs.nvidia.com/noca/docs/docs/managed#lite)
- [瀏覽器安全設定](https://docs.nvidia.com/noca/docs/how-it-works/controllers/browser)
