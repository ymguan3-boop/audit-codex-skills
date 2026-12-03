# OCR 引擎分流與缺項自動安裝

## 執行原則

僅在 PDF 無可用文字層或圖片需要辨識時啟動 OCR。一般掃描文字採本機 PaddleOCR；多欄、表格密集、圖文混排或閱讀順序不明時採 MinerU Standard。按文件分流，一般不對同一份文件連續跑兩個引擎。缺少當次需要的套件或模型時，依可信來源自動下載、安裝、設定、驗證後續跑。

安裝前辨識 OS、Python、CPU 架構、可用磁碟空間、套件管理器及權限。沿用已安裝且相容的版本，不升級、不重裝。PaddlePaddle/PaddleOCR 放在使用者資料目錄的隔離 Python 環境；MinerU 放在 uv 隔離環境；模型只放各引擎的使用者快取。執行檔、套件與模型不放技能目錄或 GitHub。使用者已授權 OCR 引擎在處理時按需安裝，不必逐次重問；遇到 UAC／系統管理員核准、磁碟空間不足或來源驗證失敗，停下並清楚說明，不繞過權限。

## 多工建議與使用者決定

開始 OCR 前先盤點待處理檔案數、總頁數、掃描品質、文件版面複雜度，以及可用 CPU／記憶體。依資料量與性質，先向使用者提出單工或受控多工建議，簡要說明預期速度、CPU／記憶體占用及對版面還原／辨識品質的影響，再讓使用者決定；未取得選擇前不啟動 OCR。

- 少量文件、頁數少或版面複雜時，建議單工以降低資源占用並便於逐份檢查；MinerU Standard 預設維持單一解析工作。
- 大量、版面單純的掃描件，可建議有限度多工以縮短總耗時，但需說明會提高 CPU／記憶體使用量，且不保證線性加速。只在執行器及進度紀錄已支援安全多工時採用。
- 若使用者選擇多工但目前腳本不支援安全 worker 或共享紀錄保護，先說明此限制，提供可行的單工方案或安全多工實作方案；不得直接多開程序共寫同一 JSON，也不得把不支援的方式當成已執行。
- 可提供「依建議單工」「有限度多工（需支援安全並行）」「先暫停」等選項；引擎分流規則仍依文件版面執行。
## 引擎選擇

| 文件型態 | 引擎 | 工作方式 |
|---|---|---|
| 一般掃描文字、單欄、一般印刷文件 | PaddleOCR（本機 CPU 推論，使用該環境驗證過的繁中辨識模型） | 使用共用模型實例處理批次；舊版 `ocr_scanned_files.py` 逐份處理，不得重複啟動多個程序共寫同一處理紀錄 |
| 表格密集、多欄、表單、圖文交錯、閱讀順序不明，或 PaddleOCR 抽樣後版面結構不足 | MinerU 本機 Standard tier | 同時只跑 1 個解析工作 |
| 選定引擎無法安裝或樣本品質不合格 | 記錄原因；先檢查另一引擎是否適合文件，再回報阻礙 | 不得把失敗標為成功 |

MinerU Basic 適用 OCR、公式與表格；Standard 加入 VLM 以處理更複雜版面。模型下載前先告知預估容量並檢查快取磁碟空間。複雜文件使用 MinerU Standard，避免與 PaddleOCR 同時載入多個大型模型。私人文件只在本機 CLI 解析，不使用雲端 OCR、遠端 API 或線上 Demo。

## PaddleOCR 缺項處理（CPU 優先）

1. 只在本批次真的含掃描件時檢查 PaddleOCR。先查技能既有 OCR 腳本要求的版本、Python 執行檔與使用者模型快取；已可用就沿用。
2. 缺少 PaddlePaddle/PaddleOCR 時，以 uv 建立使用者層級隔離環境（建議 Python 3.12），不安裝到系統 Python。依 PaddleOCR 官方相容表選 CPU wheel，先從 PaddlePaddle 官方 CPU 套件來源安裝 PaddlePaddle，再從 PyPI 安裝與舊腳本 API 相容的 PaddleOCR 3.x；不要盲目 `upgrade` 現有環境。

   ```powershell
   $env:OCR_ENV = Join-Path $env:LOCALAPPDATA 'audit-secondbrain\paddleocr'
   uv venv --python 3.12 $env:OCR_ENV
   $py = Join-Path $env:OCR_ENV 'Scripts\python.exe'
   uv pip install --python $py --index-url 'https://www.paddlepaddle.org.cn/packages/stable/cpu/' 'paddlepaddle>=3,<4'
   uv pip install --python $py 'paddleocr>=3,<4'
   & $py -c 'import paddle, paddleocr; print(paddle.__version__, paddleocr.__version__)'
   ```

   若安裝器要求不同的 PaddlePaddle/Python 配對，依 PaddlePaddle 官方相容清單改用可用 wheel；不可改用來路不明的 GPU wheel。未驗證 GPU 前維持 CPU 推論，避免 CUDA／驅動衝突。
3. 首次推論由 PaddleOCR 官方模型來源下載所需權重至使用者模型快取。下載後驗證模型可載入，對一頁繁中代表樣本辨識；相容性錯誤先調整隔離環境與腳本版本，不在系統 Python 補裝套件。
4. 舊版批次腳本設定 `enable_mkldnn=False`；更換模型或 PaddlePaddle 版本後，先確認 CPU 推論可用再跑整批。記錄實際模型、版本、執行環境、頁數、耗時與錯誤。

## MinerU 缺項處理

僅在文件符合複雜版面分流時才準備 MinerU。先檢查 `mineru-kit --version` 與模型狀態；已可用就沿用。缺少工具時，使用 Astral 官方 uv 安裝指引建立隔離工具環境，安裝與既有 Python 及 OS 相容的 MinerU 4.x。依安裝版本 CLI help 和官方文件下載 Standard 模型並執行 `models verify`；不得假設不同版本 CLI 參數相同。模型就緒後先解析一份小型代表 PDF，確認 Markdown 頁面、表格與閱讀順序，再接續批次。解析前依官方設定停用遙測（支援時設定 `MINERU_TELEMETRY_DISABLED=1`），確認本機解析且未設定遠端服務。

## 轉 Markdown 與品管

- 對每份 PDF 先確認頁數及文字層；混合型 PDF 僅對缺少文字層的頁面 OCR。
- 使用原始頁序合併結果；每檔完成後更新處理紀錄，留下可續跑進度。未驗證舊腳本支援安全多工前，不得以多個程序同時改寫同一 JSON 紀錄。
- 每份文件產出 UTF-8 Markdown、frontmatter、來源檔名及頁碼界線；檢查頁面覆蓋、空白、亂碼、金額日期、標題層級與表格欄列。
- PaddleOCR 負責一般文字辨識；MinerU 負責複雜結構解析。抽樣品質不合格時依文件特性改用另一引擎並留痕；不能只看程序 exit code。
- 解析機關文件不呼叫遠端模型或雲端服務。來源原檔保留，不把圖片 Base64 塞入 MD。

## 官方來源

- [PaddleOCR 安裝](https://www.paddleocr.ai/latest/en/version3.x/installation.html)；[PaddlePaddle CPU wheel](https://www.paddleocr.ai/latest/en/version3.x/paddlepaddle_installation.html)。
- [PaddleOCR 一般 OCR 流程](https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/OCR.html)。
- [MinerU tiers](https://opendatalab.github.io/MinerU/usage/tiers/)；[MinerU Quick Start](https://opendatalab.github.io/MinerU/quick_start/)；[MinerU 模型設定](https://opendatalab.github.io/MinerU/usage/model_source/)。
- [uv 安裝](https://docs.astral.sh/uv/getting-started/installation/)。