# 審計技能白名單與單一職責（2.2）
只依當前任務按需載入；不要求一次安裝、掃描或執行所有技能。缺少專用技能時明確回報，不假裝成功。
| 意圖 | 主要負責者 |
|---|---|
| 安裝、升級、個人化、/資料處理、歷史意見抽取、四層分類、去重、索引及週重整 | 第二大腦 2.0 |
| 法規名稱、PCode、官方網址 | Vault/get_pcode.py |
| 標案、決標公告、廠商歷史 | pccsearch |
| 投標廠商名單批次查詢 | ezbid-bidders |
| 機關端工程資料匯出 | pcic-export（固定條件 Playwright、人工登入）；自訂條件或頁面變動才按需委派已驗收的 audit-noca-setup |
| NOCA 安裝、更新、檢查、修復、隔離驗收 | audit-noca-setup（選配；不取代核心工具） |
| 司法裁判 | fjudsearch |
| 不動產實價 | lvrlandmoigov |
| 地方情資及風險 | gov-intelligence |
| 調查計畫、矩陣、法規、調閱清單、問卷 | audit-investigation-plan |
| 工作底稿、對外查核意見 | audit-working-paper |
| 調查報告、審核通知草稿、核復追蹤 | audit-report-builder（Codex 目錄 build_reportskill） |
| 總決算審核意見 | final-accounts-audit-opinion |
| 重要政府審計資訊 | audit-info-publish |
| 採購申訴判斷書簽文 | audit-judgment-draft |
| /資料處理掃描件 OCR | audit-workflow.md → ocr-routing.md；PaddleOCR PP-OCRv6/chinese_cht 為一般掃描預設，複雜版面／表格用 MinerU；技能安裝時驗證模型，每批依硬體動態估算 worker 並等待使用者決定 |
工作底稿只讀案例；需要整理時才委派第二大腦。新生成未核定稿不可當歷史正式案例。各文件依案件識別、機關、來源、版本連接；保留歷史證據。法規與決標為不同查詢，禁止互相誤觸。
排除 Blender、一般3D、簡報、影音、圖像動畫、遊戲、寵物、語音助理、通用 GitHub／開發：不納入第二大腦安裝依賴、健康檢查、調度、重整。GIS/QGIS/GeoLibre 獨立使用，僅匯入經授權的查核成果。開收工及初始化仍屬宿主獨立功能，審計筆記只按授權同步；非公開資料不得推送。
