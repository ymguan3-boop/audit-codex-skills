# audit-codex-skills

個人 Codex 技能集合，主要用於政府審計、地方情資、資料蒐集、第二大腦維護、簡報、3D 與影音製作。

> **完整安裝包預設規則（適用 ZIP 下載、git clone 及 Agent 批次安裝）：審計第二大腦一律優先且只啟用 2.0（`audit-secondbrain-setup-2-0`）。** 舊版 `audit-secondbrain-setup` 留在原始倉庫，供歷史相容及參考文件／腳本使用，不列入全新安裝的啟用清單；其他技能照常安裝。既有使用者先用 2.0 檢查並增量升級，驗證成功後才在使用者授權下停用舊版入口，保留原 Vault、設定、腳本及必要 MCP 備援。不得重複安裝或重建資料庫。

## 目錄

- `skills/`：Codex 個人技能，共 43 個（已清理：移除頂層重複 `3d-builder/` 與舊版 `審計輔助技能 for Codex/`，僅保留 `skills/` 內最新版）。
- `.github/`：GitHub 設定。

## 審計第二大腦 2.0（2026-11-30 新增）

新版：[audit-secondbrain-setup-2-0](skills/audit-secondbrain-setup-2-0/SKILL.md)；舊版：[audit-secondbrain-setup](skills/audit-secondbrain-setup/SKILL.md) 保留不變。2.0 是整套技能安裝包的預設且唯一啟用的第二大腦版本；舊版僅供相容及參考，不會自動覆蓋既有安裝。

| 項目 | 舊版 | 2.0 |
|---|---|---|
| Obsidian 操作 | mcpvault MCP | 官方 Skills + CLI 優先；授權本機檔案及舊 MCP 備援 |
| 安裝 | 舊版流程 | 先偵測；缺少才安裝、必要才更新 |
| 既有 Vault | 原有資料結構 | 保留原路徑、筆記、附件、分類、索引與個人設定 |
| 驗證 | MCP 連線檢查 | 實際讀寫、相容性及重複執行測試 |

官方來源：[obsidian-skills](https://github.com/obsidianmd/obsidian-skills)、[CLI 文件](https://help.obsidian.md/cli)。Skills 是操作指引，不是 MCP Server。


**2.0.1 功能完整化及精簡（2026-11-30）**：[新版 README](skills/audit-secondbrain-setup-2-0/README.md)｜[新舊功能逐項對照](skills/audit-secondbrain-setup-2-0/references/parity.md)。保留人員資料、標準目錄、三模板、CLAUDE.md 相容及 AGENTS.md、PCode、Web Clipper、每週重整、批次／單檔轉換、四層分類、去重清冊及意見索引；按需載入，不必讀舊版完整指南。既有環境及資料不重建。實機測試仍待執行，不能以靜態對照代替驗收。

**2.7 NOCA 選配（2026-12-23）**：新增 [audit-noca-setup](skills/audit-noca-setup/SKILL.md)。第二大腦「更新」時偵測既有環境，缺項才依授權安裝、註冊官方 noca-cli Skill 並在隔離測試桌面驗收；未啟用可略過，失敗不影響核心技能。固定 PCIC 匯出仍使用原 Playwright，動態條件才按需委派已驗收 NOCA。Lite 不需額外 NOCA 模型 API；不代表 Windows 實機已通過或正式 PCIC 可使用。

### 安裝與升級

1. 依本倉庫既有 Codex 安裝方式，把 `skills/audit-secondbrain-setup-2-0/` 同步至宿主技能目錄；須完整複製新版資料夾（含 references、scripts）；勿同時啟用舊版 SKILL.md，既有使用者須在新版驗證後才停用舊入口。
2. 新使用者輸入「審計第二大腦 2.0 安裝」；既有使用者輸入「審計第二大腦 2.0 更新」。新版先檢查本機、Vault 及官方技能，再提出必要差異，遵循權限及機關資安規範。
3. 其他指令：「審計第二大腦 2.0 檢查」、「審計第二大腦 2.0 修復」、「審計第二大腦 2.0 版本」。原有 `/資料處理`、調查計畫、工作底稿與知識重整規則維持。

**目前狀態：** 2.0.1 已提供精簡主指令、個人化建置、完整審計業務規則、功能對照及 PCode 腳本；尚未完成 Windows 本機端到端測試或獨立自動安裝腳本。安裝/啟用 CLI 可能需使用者授權；不宣稱已通過驗收。GitHub 更新不會自動同步到既有使用者電腦。非公開審計資料不得傳往未核准服務。


## 技能索引

### 審計與第二大腦

| 技能 | 功能 | 快速指令 |
|---|---|---|
| `audit-secondbrain-setup`（舊版，預設不啟用） | 舊版 Obsidian、MCP、CLAUDE.md 設定，供歷史相容及參考。 | `第二大腦安裝`、`審計第二大腦設定` |
| [audit-secondbrain-setup-2-0](skills/audit-secondbrain-setup-2-0/SKILL.md) | 審計第二大腦 2.0：官方 Obsidian Skills／CLI、自動偵測及增量升級（整包預設唯一啟用版）。 | `審計第二大腦 2.0 安裝`、`審計第二大腦 2.0 更新` |
| [audit-monthly-report](skills/audit-monthly-report/SKILL.md) | 審計彙報系統（審計室作業）月報查填：人工登入、選定項目並確認載入上月資料後，逐筆核對、補件、協作及存檔；支援第9/10項公共建設表，正式傳送另行確認。 | `審計彙報月報查填`、`audit-monthly-report` |
| `audit-working-paper` | 依查核事實及案例產出四階段審計工作底稿，含法規版本認定、金額認定與罰則取捨、查核事實總數明細表（表號、5 欄限制、項次引用）、無異常取捨及交稿檢核，並產出 MD 與 Word。 | `生成工作底稿`、`working-paper` |
| `audit-investigation-plan` | 依調查主題產出調查計畫，並可接續產出法規、調閱資料清單及缺失評估問卷。 | `生成調查計畫`、`investigation-plan` |
| `audit-info-publish` | 參考審計部近 2 年類似案例，撰寫正式重要審計資訊發布稿。 | `寫審計資訊`、`audit-info-publish` |
| `audit-report-builder`（資料夾：`build_reportskill`） | 調查報告彙整 v2：設定檔模式（JSON／YAML）先出骨架再產 DOCX，自動表號、版式、清稿與 QA；保留舊版萃取後備模式。 | `彙整調查報告`、`audit-report` |
| `gov-intelligence` | 蒐集地方政府與公共議題資訊，分析事件脈絡、風險及審計切入點。 | `情資分析`、`地方情資`、`gov-intelligence` |

#### 審計彙報系統｜月報協作查填助手

[技能指令](skills/audit-monthly-report/SKILL.md)｜[第9／10項公共建設報表欄位及例外](skills/audit-monthly-report/references/public-construction.md)

![審計彙報系統月報查填六步驟：登入選項、載入上月資料、提供查填項目及來源、比對、逐筆填報與驗收](skills/audit-monthly-report/references/workflow.svg)

*流程示意圖，不包含真實公務資料或登入資訊。*

**必做前置作業：** 使用者先登入「審計機關內部資訊網 → 審計彙報系統（審計室作業）」，選擇填報年度、縣市、月份以及項目，載入上月資料並確認所有應續列管計畫都已載入，AI 才能接手代操作。

**啟動時的提問範例（可直接照填）：**

> 請告知填報項目（例如：9. 審計室列管縣市重要公共建設計畫執行情形彙總表）。
>
> 請告知查填依據來源位置（例如：`D:\月報資料\本月申報\縣府`，亦可提供機關核准共享資料夾路徑）。
>
> 請確認是否已登入、選定填報項目、載入上月資料並核對完整（例如：已完成）。

**使用者回答範例：**

```text
使用 audit-monthly-report 技能。
前置作業：已完成，並確認上月計畫完整載入。
填報項目：9. 審計室列管縣市重要公共建設計畫執行情形彙總表
查填依據：D:\月報資料\本月申報\縣府
```

第10項可改為「10. 審計室列管鄉鎮市重要公共建設計畫執行情形彙總表」，並指定各公所來源資料。AI 先確認報表月份、來源月份及計畫對應，逐筆存檔並讀回檢查；遇補件、新增案、缺漏案或驗證拒絕逐案協作，最後彙整差異清冊。已填報存檔不代表已正式傳送，傳送須另經授權。

### 採購、司法與資料蒐集

| 技能 | 功能 | 快速指令 |
|---|---|---|
| `pccsearch` | 查詢政府電子採購網標案資料。 | `搜標案`、`查標案`、`pccsearch` |
| `ezbid-bidders` | 從 ezbid.tw 抓取標案投標廠商列表。 | `抓投標廠商`、`ezbid-bidders` |
| `pcic-export` | 從公共工程雲端服務網匯出宜蘭縣所屬機關標案 Excel，保留人工登入及 Playwright；NOCA 動態查詢選配。 | `匯出標案`、`pcic-export` |
| [audit-noca-setup](skills/audit-noca-setup/SKILL.md) | 選用 NOCA 環境盤點、官方 Skill 註冊、隔離驗收、PCIC 動態查詢備援。 | `NOCA 安裝`、`NOCA 檢查`、`NOCA 測試` |
| `fjudsearch` | 查詢司法院裁判書系統判決。 | `查判決`、`fjudsearch` |
| `lvrlandmoigov` | 查詢內政部不動產交易實價登錄資料。 | `實價登錄`、`查房價`、`lvrlandmoigov` |

### 地圖、3D 與互動場景

| 技能 | 功能 | 快速指令 |
|---|---|---|
| `qgisskill` | 自動化 QGIS 安裝、臺灣行政區圖資下載、圖層設定及地址資料載入。 | `QGIS 技能`、`qgisskill` |
| `geolibre-analysis` | **GeoLibre 一般版（預設）**：免使用者 GitHub，分析後上傳官方 Share，以官方 Web Viewer 顯示；Excel/CSV/report/summary 以附件交付。 | `使用 GeoLibre 技能` |
| `geolibre-github-analysis` | **GeoLibre GitHub 版（進階）**：GitHub Pages/Actions 自架、長期公開網址、完整 Git 留痕與大型成果託管。 | `使用 GeoLibre GitHub 版技能` |
| [geoscene-3d](skills/geoscene-3d/SKILL.md) | GeoScene 3D：實景地景重建、四向近遠景查證、基地與街廓建模、電影式互動導覽及驗收。 | `使用 GeoScene 3D 技能` |

### GeoScene 3D（2026-12-15 新增）

[完整介紹、跨技能搭配及提示詞範例](skills/geoscene-3d/README.md)｜[技能指令](skills/geoscene-3d/SKILL.md)。以 GeoLibre / QGIS / GIS 3D 建立可靠資料骨架、GeoScene 3D 完成真實地景與四向驗收、3D Builder / 影音技能支援呈現。僅使用合法可建模來源；地圖分享網址用於指定地點，不擷取 Google 內容作模型。

### GeoLibre 兩版本快速比較

| 比較項目 | 一般版 | GitHub 版 |
|---|---|---|
| 使用指令 | `使用 GeoLibre 技能` | `使用 GeoLibre GitHub 版技能` |
| 是否為預設 | **是** | 否，需明確指定 |
| 使用者 GitHub | 不需要 | 需要 |
| 地圖呈現 | 官方 Share / Web Viewer | GitHub Pages 自架 |
| GeoLibre 程式版本 | 官方 Web／Share 由官方維護更新 | **自架副本不會自動更新，需手動／主動同步官方上游** |
| 成果檔案 | 對話附件／工作區 | GitHub 長期公開 |
| 適合 | 一般使用者、快速分析、省 token | 稽核留存、大型成果、版本追蹤 |


| `gis-3d-model-builder` | 整合正射影像、地形、道路、工程及 GIS 資料，建立可追溯 3D 模型。 | `GIS 3D 建模`、`gis-3d-model-builder` |
| `3d-builder` | 使用 Blender、AI 3D 或 Three.js 建立、驗證及交付 3D 資產與互動場景。 | `做 3D 模型`、`Blender 建模`、`3d-builder` |
| [3d-character-motion-studio](skills/3d-character-motion-studio/SKILL.md) | 3D人物參考圖、Face Lab擬合、Neko動畫、骨架／表情／衣髮連動、真實GLB驗收與電影試演。 | `使用 3D 角色建模與全身連動動畫技能` |

**3D 角色建模與全身連動動畫（2027-01-01 更新）**：[技能說明、實際案例、流程與真實渲染對照](skills/3d-character-motion-studio/README.md)。保留多視圖擬合及全身連動，新增紅線輪廓、腰臀腿一體修復、骨軸截面、動態保形及布料逐幀驗收，清楚區分候選與已通過範圍。僅改3D質感圖片而不需要網格時請走圖像／影音技能。

### 簡報與教學教材

| 技能 | 功能 | 快速指令 |
|---|---|---|
| `html-slide-builder` | 將教材、講義、PDF 或主題轉成 Reveal.js HTML 互動簡報（含 Firebase 互動）。 | `做 HTML 簡報`、`html-slide-builder` |
| [cinematic-deck](skills/cinematic-deck/README.md) | 電影感 3D 故事簡報：主角劇情＋重點投影片，單一離線 HTML；支援中文旁白、內嵌影片、限時版與 PDF 輸出（原作 Gary Hsieh，MIT）。 | `做故事簡報`、`cinematic-deck` |
| `soil-html-deck` | SOIL 風格單檔可攜式 HTML 簡報（HTML 變體）。 | `SOIL HTML 簡報`、`soil-html-deck` |
| `soil-image-deck` | SOIL 風格圖片式投影片（全頁點陣圖→PPTX，視覺衝擊變體）。 | `圖片簡報`、`soil-image-deck` |
| `soil-teaching-deck` | SOIL 風格可編輯教學型 PowerPoint（可編輯文字、認知負荷分析變體）。 | `教學簡報`、`soil-teaching-deck` |

> `soil-*` 三款為同 SOIL 設計系統不同輸出變體（HTML / 圖片 / 教學），非重複，依輸出需求擇一。

### 影音剪輯（基礎）

| 技能 | 功能 | 快速指令 |
|---|---|---|
| `video-use` | 對話式通用影片編輯（轉錄、剪輯、調色、疊圖、字幕；含 `manim-video`）。 | `編輯影片`、`加字幕`、`video-use` |
| `chatgpt-short-video-editor` | 垂直短影音專用剪輯（Reel/Short/TikTok 垂直流程，依賴 `video-use`）。 | `剪短影音`、`做 Reel` |
| `chatgpt-video-editing-setup` | 短影音環境安裝/修復/驗證（FFmpeg、字型、ElevenLabs）。 | `設定短影音環境`、`video editing setup` |
| `separate2allmakevideos` | 多段分鏡合成為完整旁白影片（逐場旁白、SRT、混音、YouTube 描述）。 | `多段影片合成`、`separate2allmakevideos` |

> 基礎四款為同域分工（通用 vs 垂直 vs 環境 vs 多段合成），非重複，依任務擇一；`video-use` 為最通用（33 檔/738KB）。

### 影片生成（依風格）

| 技能 | 功能 | 快速指令 |
|---|---|---|
| [local-ai-film-director](skills/local-ai-film-director/README.md)（本機 AI 電影導演） | 劇情／素材訪談、分鏡確認、本機模型盤點與實際試拍、逐鏡排程續作、A/B 速度品質測試及影片驗收；獨立於審計第二大腦，不將私人素材送外部生成服務。 | `啟用本機 AI 電影導演`、`local-ai-film-director` |
| [local-ai-music-video](skills/local-ai-music-video/SKILL.md)（本機 AI MV 製作） | 本機硬體／授權與模型檢測、原創或已授權音樂、選擇全新／沿用核准聲線、分鏡、角色一致性、演唱對嘴、跨鏡穩定的動態歌詞與自然片尾；包含唯讀 probe 和字幕時間驗證。 | `啟用本機 AI MV 製作`、`local-ai-music-video` |
| `3d-animation-short-generator` | 從故事概念規劃角色、場景、分鏡及聲音，製作 3D 動畫短片。 | `做 3D 動畫短片` |
| `brand-promo-video-generator` | 將品牌、產品、網站或 App 資料整理成宣傳短片流程。 | `做品牌宣傳片` |
| `co-op-game-intro-generator` | 製作雙人合作遊戲選單或開場動畫。 | `做合作遊戲開場` |
| `handdrawn-live-video-generator` | 製作手繪發光動畫與實景融合的單場景短片。 | `做手繪風格實景影片` |
| `minimalist-product-ad-generator` | 將產品照片與賣點轉成極簡電商廣告短片。 | `做極簡產品廣告` |
| `music-video-subtitle-generator` | 規劃 MV、歌詞字幕、節拍文字及鏡頭提示詞。 | `做 MV 字幕` |
| `paper-collage-explainer-generator` | 將知識或觀點轉成紙張拼貼風格解說影片。 | `做拼貼畫解說影片` |
| `papercraft-stop-motion-explainer` | 以紙藝、立體紙景及定格動畫解釋知識主題。 | `做紙藝定格解說動畫` |

#### 本機 AI MV 製作：流程範例

```mermaid
flowchart TD
  A[確認歌曲／素材與本機製作需求] --> B[唯讀檢查硬體、模型、授權及安裝狀態]
  B --> C{符合條件且使用範圍有授權？}
  C -->|否| D[停止有問題的步驟／選擇合法相容方案]
  C -->|是| E[經同意安裝缺項並短樣本實測]
  E --> F[確認歌曲與角色／分鏡]
  F --> G[逐鏡圖像／影片生成及演唱對嘴]
  G --> H[剪輯、節拍同步與跨鏡穩定歌詞]
  H --> I[片尾、音畫及字幕驗收]
  I --> J[交付經使用者核准的本機成品]
```

使用範例：`啟用 local-ai-music-video。使用我已確認的原創歌曲及本機角色參考圖製作完整 MV，先檢測硬體及相容性，列出需安裝的合法軟體與模型。風格為演唱穿插故事，歌詞採手寫動態效果，最後逐段驗收。`

**新聲線／沿用聲線：** 原創歌曲先逐一選擇聲線（例如 A. 全新男聲／B. 沿用指定已核准的原創 AI 男聲，僅取音色）。B 必須提醒會嘗試重複音色，HTDemucs 僅按需求及同意安裝；見 [選擇聲線及分離模型實測](skills/local-ai-music-video/references/voice-workflow.md)。

安裝時只複製 [技能目錄](skills/local-ai-music-video)，不含模型權重、大型程式、歌曲或影像。詳細見 [環境及安裝](skills/local-ai-music-video/references/setup.md)、[模型來源與授權](skills/local-ai-music-video/references/model-manifest.md)、[製作流程](skills/local-ai-music-video/references/production.md) 及 [驗收](skills/local-ai-music-video/references/acceptance.md)。個別模型可能有地區或用途限制，非所有模型都屬無限制開源。

### AI 與軟體整合

| 技能 | 功能 | 快速指令 |
|---|---|---|
| `gemini-live-app-assistant` | 將 Gemini Live 即時語音接入網頁程式，支援授權狀態／畫面、宿主功能工具呼叫及語音回覆，含短效權杖與設定故障驗證程序。 | `Gemini Live 語音助理`、`串接 Gemini Live` |
| `github-mcp-setup` | 設定 GitHub 遠端 MCP、gh 登入及推送驗證，含瀏覽器 PAT 建立與完整疑難排解。 | `連接 GitHub`、`github-mcp-setup` |

### 互動寵物

| 技能 | 功能 | 快速指令 |
|---|---|---|
| `hatch-pet` | 製作、修復、驗證及封裝 Codex v2 動態寵物或品牌吉祥物。 | `做 Codex pet`、`hatch-pet` |

## 使用方式


### 完整安裝包的版本選擇（必讀）

- 全新安裝：安裝其他所有所需技能時，只將 `skills/audit-secondbrain-setup-2-0/` 註冊至 Codex 的技能搜尋目錄；排除 `skills/audit-secondbrain-setup/` 作為可觸發技能。2.0.1 已內建分流參考文件與 PCode 工具；須完整複製 2.0 資料夾（含 references、scripts），不必載入舊版完整指南。保留舊版 GitHub 資料夾。
- 既有安裝：先同步 2.0，執行「審計第二大腦 2.0 更新」，成功驗證後，經使用者授權將舊版入口移出技能搜尋範圍或以宿主權限停用；失敗則保留舊版可用。禁止覆蓋原有 Vault、重複安裝依賴或重複建立排程。
- AI Agent 依 README 安裝整包時必須按本規則篩選，不得無差別複製所有技能或執行舊版 mcpvault 強制安裝流程。舊版必要參考檔案仍可供 2.0 讀取；其他相依技能的舊 MCP 呼叫須先驗證相容性。
- 下載 ZIP 或 clone 只取得檔案，並不會自動執行安裝。本規則適用人工及 Agent 安裝；未驗證獨立安裝包腳本，不宣稱下載即已啟用。

1. 將本倉庫需要啟用的 `skills/<技能名稱>/` 複製到 Codex 的個人技能目錄，整包安裝須排除舊版第二大腦入口。
2. 在 Codex 輸入快速指令，或直接描述工作目標與輸入資料。
3. 審計第二大腦的原始資料請放在 `資料蒐集/`；使用 `/資料處理` 批次轉換、分類、去重並更新查核意見索引。
4. 需要工作底稿、調查計畫或分析報告時，應讓技能將生成文件存入第二大腦的對應產出目錄。\n5. 串接 Gemini Live 語音助理時，依技能契約接入宿主狀態、功能及權限；分享畫面須由使用者明確啟用。

## 同步範圍與清理紀要

本次同步來源為使用者本機 Codex 個人技能目錄，包含每個技能的 `SKILL.md`、參考資料、腳本、模板及必要資產。排除 `.system`、`.git`、`.venv`、`node_modules`、快取、編譯輸出及其他可由環境重新產生的檔案，不包含本機密碼或 API 金鑰。

**清理（2026-08-30）：**
- 刪除頂層重複 `3d-builder/`（與 `skills/3d-builder/` 內容重複，保留 `skills/` 內最新版 3d-builder）。
- 刪除舊版 `審計輔助技能 for Codex/`（內含 `audit-investigation-plan.md` 等 3 檔舊版文件，已由 `skills/audit-investigation-plan`、`skills/audit-working-paper`、`skills/audit-secondbrain-setup` 取代）。
- `skills/` 內 35 個技能經比對 `name` 皆唯一，無功能完全重複；`soil-*` 三款與 `video-use` 系列為同域不同輸出/流程的變體，予以保留並重新分類如下。

最後同步日期：2026-09-26（GeoLibre 改為一般版預設 + GitHub 進階版雙版本）
最後同步日期：2026-10-07（新增 `github-mcp-setup`；`audit-secondbrain-setup` 加入步驟零強制檢查）
最後同步日期：2026-12-21（新增 `cinematic-deck`）

## 技能驗證與資料整理（2026-10-05）

- `gemini-live-app-assistant` 已加入 [瀏覽器短效權杖及設定診斷](skills/gemini-live-app-assistant/references/live-connection-validation.md)，區分權杖申請成功、連線成功與真實語音成功。
- `public/geolibre/yilan-short-trip-20260926` 是單次宜蘭分析成果，未被README或技能引用，不屬於技能安裝內容；已從目前分支移除其成果與專用產生／發布流程，歷史提交可回復。GeoLibre兩種技能保留。

最後同步日期：2026-12-23（審計第二大腦 2.7 增加 NOCA 選配；診斷 7 項合成回歸通過，正式 Windows 及 PCIC 尚未驗收）。

最後同步日期：2026-12-28（新增本機 AI 電影導演、12 項回歸通過；使用者 GPU 與實際 ComfyUI 工作流須在本機試拍驗收）。

2026-12-28：本機 AI 電影導演 v1.0.1 修補 Windows ComfyUI 回傳路徑相容性，維持安全相對路徑限制；15 項回歸通過。

2026-12-31：新增審計彙報系統月報協作查填技能 `audit-monthly-report`，歸於「審計與第二大腦」。技能格式及 6 項合成資料檢核通過；第9項實務流程已完成，第10項依介面欄位建立指引、正式端到端尚未驗收。僅公開通用流程與唯讀工具，不包含實際公務資料。
