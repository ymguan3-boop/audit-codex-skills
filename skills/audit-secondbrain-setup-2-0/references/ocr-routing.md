# OCR 引擎分流與缺項自動安裝

## 執行原則

僅當 PDF 沒有可用文字層，或圖片需要辨識時才啟動 OCR。先判斷頁面版面，再檢查對應引擎、語系或模型是否可用；缺項時依下列可信來源自動下載、安裝及設定，驗證通過後接續本批次，不要因一般缺項中止整批工作。安裝只發生在使用者電腦／使用者快取，不將執行檔、套件環境、語言模型或 MinerU 權重放入技能目錄或 GitHub。

安裝前先辨識 OS、CPU 架構、可用磁碟空間、套件管理器及權限；只在當次處理需要的引擎缺少時安裝。已存在且版本可用就沿用，不升級、不重裝。回報預計下載大小及安裝來源；使用者已授權按需安裝，不必再逐次詢問。需 UAC／系統管理員核准、機關政策阻擋或套件來源無法驗證時，停在該步驟並說明使用者需完成的動作；不可繞過權限或假稱安裝成功。

## 引擎選擇

| 文件型態 | 引擎 | 併行方式 |
|---|---|---|
| 一般印刷文字、單欄或版面簡單，主要目標為快速轉成 MD | Tesseract CLI，繁中語系 | 同時最多 2 個 OCR 工作 |
| 多欄、表格密集、表單、圖文混排、閱讀順序不明，或 Tesseract 抽查結構不佳 | MinerU 本機解析，優先使用該版本支援的 Standard tier；只有單純辨識需求才用 Basic | 一次 1 個 MinerU 解析工作 |
| 引擎不支援、安裝失敗或指定要用其他引擎 | 先記錄原因，再使用已安裝且可驗證的備援；必要時回報阻礙 | 不得把失敗當作成功 |

MinerU Standard 首次準備模型約需下載 2–3 GB，會使用較多記憶體；先告知下載量並確認本機有足夠空間，再自動下載。不要同時啟動多個 MinerU 工作。解析私人文件時只用本機 CLI，不使用雲端 OCR、遠端 API 或線上 Demo。

## Tesseract 缺項處理（Windows 優先）

1. 先查 PATH、常見安裝路徑與登錄資訊；僅 `Get-Command` 找不到不足以判定未安裝。測試 `tesseract --version` 和 `tesseract --list-langs`。
2. 未安裝且為 Windows 時，確認 `winget` 可用，再使用 Microsoft winget source 的套件 `UB-Mannheim.TesseractOCR` 安裝。此套件來源為 UB Mannheim Windows installer，winget manifest 會驗證安裝檔雜湊：

   ```powershell
   winget install --id UB-Mannheim.TesseractOCR --exact --source winget --accept-source-agreements --accept-package-agreements
   ```

   安裝完成重新查找實際 `tesseract.exe`，把其所在資料夾加入目前處理程序的 PATH；不要為了找得到命令而任意改寫全域 PATH。其他 OS 使用 Tesseract 官方安裝文件所列的套件管理器。
3. 確認繁中 `chi_tra`；若任務需要簡中／英文，也確認 `chi_sim`／`eng`。缺少語系時，從 Tesseract 官方 `tessdata_fast` 儲存庫下載對應 `.traineddata` 至使用者快取目錄，執行時明確傳入 `--tessdata-dir`（或該程式支援的等效設定），不覆寫原安裝資料夾。僅下載模型資料，不執行下載內容。
4. 再跑 `tesseract --version`、`--list-langs` 和一頁繁中樣本辨識；成功後記錄執行檔路徑、版本、語系及模型快取路徑。

## MinerU 缺項處理

僅在檔案符合複雜版面分流時才準備 MinerU。先檢查 `mineru-kit --version`（或該版本 `--help`）與 `uv`。已存在的 MinerU 可直接使用，不升級。缺少 `uv` 時，使用 Astral 官方安裝說明或已驗證的 OS 套件來源安裝；不要執行未檢查的網路安裝腳本。

Windows／Python 3.12 建議使用 uv 隔離工具環境安裝 MinerU 4.x，固定在 4.x 相容範圍，不用系統 Python：

```powershell
uv tool install --python 3.12 --from 'mineru>=4,<5' mineru-kit
mineru-kit --version
```

依安裝版本的官方文件及 `mineru-kit models --help` 選擇本機後端；複雜版面優先 Standard tier。模型未就緒時，自動下載本機模型並驗證，例如：

```powershell
mineru-kit models download --tier standard
mineru-kit models verify --tier standard
mineru-kit models show
```

若版本不支援以上參數，先查該已安裝版本的官方文件及 CLI help，採用相同功能的有效命令，不要直接改裝其他版本。模型驗證成功後，對一份小型代表 PDF 執行本機試解析，確認 Markdown 有頁面內容、表格與閱讀順序可用，再接續整批。模型下載通常約 2–3 GB；下載位置使用 MinerU 使用者模型快取，不放技能目錄。解析前先依該版本官方設定停用遙測（支援時設定 `MINERU_TELEMETRY_DISABLED=1`）；確認 CLI 使用本機路徑且未設定遠端服務，絕不允許文件內容外傳。

## 轉 Markdown 與品管

- 對每份 PDF 先確認頁數與文字層；混合型 PDF 僅對缺少文字層的頁面 OCR，已有正確文字層的頁面不重跑。
- Tesseract 每批最多 2 個工作；MinerU 同時間最多 1 個工作。依原始頁序合併，記錄引擎、版本、語系／tier、模型狀態、頁數、耗時及錯誤。
- 每份文件產出 UTF-8 Markdown、frontmatter、來源檔名及頁碼／段落界線；保存原始檔，不將圖片 Base64 塞入 MD。完成後檢查頁數覆蓋、空白頁、亂碼、數字日期金額、標題層級與表格欄列。
- 引擎安裝與模型驗證 PASS 才可繼續；樣本辨識不佳時切換另一個已準備引擎並留痕。無可用引擎時明確列出待處理檔案，不標示轉換成功。

## 官方來源

- Tesseract Windows 安裝器：[UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki)。
- Tesseract 中文模型：[tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast)。
- uv 安裝：[Astral 官方文件](https://docs.astral.sh/uv/getting-started/installation/)。
- MinerU 安裝：[Quick Start](https://opendatalab.github.io/MinerU/quick_start/)；模型：[Models and Configuration](https://opendatalab.github.io/MinerU/usage/model_source/)。
