# OCR 引擎、模型與動態多工規則

## 引擎路由

- 一般掃描文字、單欄文件：本機 PaddleOCR，預設使用目前官方最新且支援繁體中文的 PP-OCR 模型；本版以 PP-OCRv6、`lang="chinese_cht"` 為預設基準。每次技能安裝／更新時檢查官方穩定版、API 相容性及可用模型；若之後推出相容的新模型，安裝／更新時確認後再切換。
- 多欄、表格密集、表單、圖文混排、閱讀順序不明：本機 MinerU；依硬體及版面選 Basic 或 Standard。Standard 含 VLM，只有資源足夠時使用。
- 按文件分流；一般不在同一文件上連續執行兩個引擎。原始 PDF 保留，OCR Markdown 輸出另行品管。

## 引擎方案選擇、時間估算與品質證據

- Tesseract 重新列為可選的本機 OCR 引擎，繁體中文預設語言組合為 `chi_tra+chi_sim+eng`。一般清晰、單欄文字文件可選 Tesseract；表格密集、多欄、表單或閱讀順序複雜者可把 MinerU 配為該類文件的引擎。
- 每批開始前，先依頁數、版面、掃描品質、硬體與本機樣本試跑，整理適用的引擎方案。常見方案至少包含：① Tesseract 全批；② Tesseract 處理一般文件、MinerU 處理複雜版面；③ PP-OCRv6 PaddleOCR 處理一般文件、MinerU 處理複雜版面。若資料型態不需要某引擎，可省略不適用方案；不可把方案名稱寫成固定品質保證。
- 在一般聊天中以編號列出各方案及建議，使用者選定方案後才開始正式 OCR。每個方案均列：預估總完成時間（分鐘或時分，給合理區間）、估時計算依據（各引擎代表頁實測秒／頁、同機同類歷史批次、預計頁數及工數）、預期資源用量、版面／表格保留能力，以及品質證據與限制。估時以各引擎分流頁數乘同機代表頁吞吐量，再除以預定工數並加上模型啟動及 I/O 時間；以頁面難度和樣本波動形成時間區間，採同機、同類、最新且可核對紀錄優先，並標註假設與不確定性。
- **不可捏造整批「OCR 精確度百分比」。** 只有在有人工校訂的逐字參考稿時，才可計算代表樣本的 CER（字元錯誤率）／WER，並以「人工校訂樣本」標示樣本頁數、文件類型和測法；不可把樣本數字宣稱為全批正確率。PaddleOCR 信心分數、Tesseract 信心分數、字元數或兩引擎輸出相似度都不是正確率。沒有人工參考稿時，明列「未取得可量化精確度」，改報樣本人工核對結果、金額／日期／案號等關鍵欄位命中情形；另將表格欄列與閱讀順序品質獨立評估。
- 使用者選擇前不得啟動正式批次。若對話中已明確選定方案，沿用該選擇，不重複詢問。方案選定後再依下節提供工數選項；工數已選定時沿用，不重問。

### 聊天方案卡片格式

每個可行方案用一個可直接回覆的編號呈現，例如：

1. **Tesseract 全批**｜預估 `X–Y 分鐘`｜品質證據：`人工樣本 CER/WER xx%（n 頁）`，或 `未取得可量化精確度`｜資源：低｜適用：清晰單欄文件。
2. **Tesseract + MinerU**｜預估 `X–Y 分鐘`｜品質證據與限制：同上；複雜表格由 MinerU 處理｜資源：低至中｜適用：一般文件及表格混合。
3. **PaddleOCR + MinerU**｜預估 `X–Y 分鐘`｜品質證據與限制：同上｜資源：中至高｜適用：希望比較新模型及版面解析者。

省略不適用方案，並依本批資料給出建議方案及原因。範例的 X/Y 必須用本機實測代入，不得照抄或把預估時間寫成保證。

## Tesseract 安裝與驗證

使用者選擇含 Tesseract 的方案時，先檢查 `tesseract --version` 及 `tesseract --list-langs`。若缺少引擎或 `chi_tra`、`chi_sim`、`eng` 語言資料，依作業系統使用官方文件列出的可信套件來源／套件管理器或已驗證發行來源自動下載、安裝與設定；安裝前驗證來源與簽章／雜湊可得性，不覆蓋使用者自訂設定。安裝後再次檢查版本、語言清單，並以一頁繁中樣本驗證 OCR，記錄版本與語言組合。遇到需系統管理員權限或無法驗證來源時，停止安裝並清楚說明原因。

- [Tesseract 官方安裝文件](https://tesseract-ocr.github.io/tessdoc/Installation.html)
- [Tesseract 官方命令列與語言資料文件](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html)

## 安裝／更新技能時確認 PaddleOCR 模型

技能安裝、更新或修復時，檢查隔離環境的 PaddleOCR/PaddlePaddle 版本、`PP-OCRv6` API、`chinese_cht` 語言支援、CPU/GPU 推論相容性及使用者模型快取。依官方穩定版與相容表選版本；使用者已安裝且相容就沿用，不做無條件升級。缺少相容套件時，在使用者層級隔離環境安裝；缺少模型權重時，於技能安裝／更新驗收階段由官方模型來源下載到使用者快取，驗證模型能載入並以一頁繁中樣本完成推論。此驗收通過後，平常資料處理直接使用已驗證模型，不重複查新版本或下載；快取被清除或模型損壞時才按需修復。

PP-OCRv6 不相容時，依官方相容表退回最新可用且支援繁中的模型，明確記錄模型、語言與退回原因；不可只因套件已安裝就宣稱新模型可用。安裝、執行檔、套件及權重只留在本機，不放技能目錄或 GitHub。OCR 依賴按需準備已獲使用者授權；遇 UAC、空間不足或來源驗證失敗才停下說明，不繞過權限。

## 方案選定後估算工數並請使用者決定

開始 OCR 前盤點待處理文件數、總頁數、每份頁數、影像解析度／掃描品質、表格及版面複雜度、CPU 核心／邏輯執行緒、可用記憶體、GPU 型號與可用 VRAM、預計使用的模型，以及是否有其他重負載程序。先依選定方案分別估算其中各 OCR 引擎的時間與資源，再依待處理工作數及硬體給出建議工數，並說明預估速度、資源占用、品質影響及是否需先釋放資源；讓使用者選擇後才開始 OCR。

### 工數選擇必須直接顯示在聊天

完成估算後，必須在一般聊天訊息中明列可回覆的編號選項（例如「1 工：較安全，速度較慢；2 工：較快，需更多 RAM」），標示建議選項與理由，請使用者回覆編號。可搭配互動選擇工具，但不可只依賴工具回傳成功、或只說「已送出選擇題」；使用者看不到的選項不算已詢問。使用者明確回覆前不可啟動正式批次。若使用者已在本任務選定工數，直接遵循，不重複詢問。

### 動態估算原則

工數指同時處理的輸入文件／任務數，不代表引擎內一定只有同數量的作業系統程序。正式批次前要以代表樣本檢查整個程序樹的峰值 RSS、引擎內部頁面／渲染工作程序數及 CPU 執行緒；能設定時依選定工數限制，不能設定時在選項中揭露實際併發與記憶體成本。除非確認，不能把「1 工」描述成「一個程序」。


1. 工數不可固定寫成「永遠 2 工」。先由單一代表頁／小檔初始化模型，量測每個 worker 的峰值記憶體及耗時；未有量測資料時，先以 1 工試跑並量測。
2. PaddleOCR 多程序通常每個 worker 各自初始化模型，按每份模型實際峰值 RSS 計算可用 RAM 上限，並保留作業系統與其他程序需要的空間。每工 CPU 執行緒數乘以工數不可長期超過可用邏輯核心；依此限制工數，避免過度競爭。
3. 估算公式：建議工數不高於待處理工作數、CPU 可承載工數、(可用 RAM－安全保留量)／單工增量峰值 RAM，以及可用 GPU／VRAM 支援工數中的最小值。GPU/模型不支援多裝置時，不把 GPU 工數計入。
4. 文件很多但單份很大時，可改以頁面批次處理；必須保留原頁序、檔案邊界及可續跑檢查點。文件少或複雜版面多時，降低工數；MinerU Standard 因 VLM 記憶體成本，預設一個解析工作，除非實測證明資源充裕且該版本支援安全並行。
5. PaddleOCR 官方支援多裝置及以多程序包裝 Pipeline API；CPU 多工仍須按本機量測配置每工 `cpu_threads`，不可將文件 worker 數與單一推論的 CPU 執行緒數混為一談。
6. 若使用者選擇工數高於安全估算，說明上限及理由並請其選擇較低工數或先釋放資源；執行中監看記憶體，接近安全界線時暫停派發新工作、保留 checkpoint 並回報。

### 並行寫入與引擎互斥

- 多工執行器使用中央主程序統一更新 `資料處理紀錄.json`；worker 只回傳結果或寫入各自唯一的暫存檔，由主程序原子提交 MD 與紀錄。採穩定工作 ID、防重複輸出、錯誤可續跑及可中斷檢查點。
- 不得直接多開目前的 `ocr_scanned_files.py`：它建立單一 OCR pipeline、硬編 PP-OCRv5_mobile 偵測／辨識模型、逐份執行並由同一程序更新 JSON。它既不是 PP-OCRv6 runner，也不是多工 worker-safe；新 runner 必須明確載入技能安裝時驗證過的 PP-OCRv6/chinese_cht 模型，並由主程序集中寫進度。
- 所有選用引擎同時執行都要納入總記憶體估算；Tesseract 單工通常較省記憶體，但仍須依本機實測其 worker 增量。若同時載入的模型會超出安全保留量，分階段執行，不平行啟動不同引擎。
- 需要依文件版面按引擎分類工作佇列，先完成並驗證每個引擎的代表樣本，再擴大批次。

## PaddleOCR 安裝與驗證

缺少相容 PaddleOCR/PaddlePaddle 時，使用 uv 建立使用者層級 Python 隔離環境（依官方安裝頁選相容 Python 與 CPU wheel），不安裝到系統 Python。先安裝 PaddlePaddle 官方 CPU wheel，再由 PyPI 安裝官方穩定版 PaddleOCR；不盲目升級或安裝不相容 GPU 套件。於技能安裝驗收時下載/驗證官方繁中模型到使用者快取，指定 `PP-OCRv6` 與 `chinese_cht`，完成模型載入及樣本辨識後記錄版本、模型來源、快取位置與驗收結果。

- [PaddleOCR 平行推論](https://www.paddleocr.ai/latest/en/version3.x/inference_deployment/local_inference/parallel_inference.html)
- [PaddleOCR OCR API 與 CPU 執行緒參數](https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/OCR.html)
- [PaddleOCR 安裝與 PaddlePaddle wheel](https://www.paddleocr.ai/latest/en/version3.x/installation.html)
- [PaddleOCR 3.7.0 / PP-OCRv6 發布](https://github.com/PaddlePaddle/PaddleOCR/releases)
- [PP-OCRv6 語言支援](https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/pipeline_usage/OCR.md)

## MinerU 安裝與模型


工數之外還要檢查引擎內部併發。MinerU 的 PDF 渲染 worker、ONNX intra-op/inter-op 執行緒依安裝版本的 CLI 說明與環境變數確認（部分版本提供 `MINERU_PDF_RENDER_THREADS`、`MINERU_INTRA_OP_NUM_THREADS`、`MINERU_INTER_OP_NUM_THREADS`）；以程序樹與峰值 RSS 驗證設定確實生效，再列出每方案的文件工數及內部程序／執行緒。不可只記錄外層工數而漏掉引擎內部資源。

僅在複雜版面文件需要 MinerU 時檢查安裝。檢查 CLI、版本、模型快取、硬體能力及該版本官方 tier 建議；相容工具與模型已可用就沿用。缺少工具時使用 uv 隔離環境安裝與 OS/Python 相容的官方穩定版；缺少所需模型時依官方 CLI help 下載並 `models verify`。Basic 適合 OCR、公式與表格；Standard 含 VLM，供複雜版面高品質解析，啟用前先檢查下載空間與實測記憶體。檢查遙測設定，私人文件只使用本機模式，不使用雲端 API 或線上 Demo。

- [MinerU tiers 與硬體建議](https://opendatalab.github.io/MinerU/usage/tiers/)
- [MinerU Quick Start](https://opendatalab.github.io/MinerU/quick_start/)
- [MinerU 模型設定與驗證](https://opendatalab.github.io/MinerU/usage/model_source/)
- [MinerU CLI 環境變數與解析設定](https://opendatalab.github.io/MinerU/usage/cli_tools/)

## Markdown 品管

- PDF 先確認文字層及頁數；混合型 PDF 只對無文字層頁面 OCR。
- 輸出 UTF-8 Markdown、frontmatter、來源檔名與頁碼界線；核對頁面覆蓋、空白、亂碼、金額日期、標題、閱讀順序及表格欄列。
- 原始頁序合併結果。每檔完成後由主程序原子更新處理紀錄；保留失敗清單、每工數、CPU threads、模型版本、耗時與 checkpoint，供續跑及效能比較。
- 抽樣品質不合格時按文件性質改用合適引擎並留痕；不能只看程序 exit code。OCR 文字仍須人工核對金額、日期、姓名、案號及法規。
- 私人文件只在本機處理，不送遠端模型、雲端 OCR 或線上服務；原始檔保留，不將圖片 Base64 塞入 MD。