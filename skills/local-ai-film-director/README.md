# 本機 AI 電影導演（local-ai-film-director）

本技能以「先當導演，再當製片」為原則，讓 Dot 或可操作本機的 AI Agent 先與使用者確定需求，再交由已核准的本機 AI 工作站實際生成、剪輯與驗收。獨立於審計第二大腦。不是模型、不是雲端生成服務，也不會因為安裝此技能便自動取得使用者電腦的控制權。

## 安裝及啟用

1. 從本倉庫下載完整 `skills/local-ai-film-director/`（包含 scripts、tests、templates）。
2. 複製至目前 Codex 或相容 Agent 的技能搜尋資料夾；先備份已有版本。GitHub 更新不會自動部署到本機，也不會更新 GPU 驅動。
3. 本機需 Python 3.10+（標準庫即可）、可用的 ComfyUI localhost API、FFmpeg / FFprobe。GPU、模型、節點及授權依工作站實際情況盤點；Dot 需已連線到使用者允許操作的電腦。不可直接借用雲端電腦運算私人影片。
4. 在對話中輸入「啟用本機 AI 電影導演」或 `local-ai-film-director`。先訪談故事與素材，無須一開始就提供完整提示詞。

## 七階段

| 階段 | 產物、關卡 |
|---|---|
| 1. 故事訪談 | 一題一答，每題推薦及可選答案；確認故事大綱 |
| 2. 素材訪談 | 主角、服裝、場景、道具、聲音、使用權及不可變項；使用者確認 |
| 3. 劇本分鏡 | 逐鏡表、鏡長、鏡位、音效、旁白、字幕、連貫性資料；使用者確認 |
| 4. 環境盤點 | 實際硬體、空間、ComfyUI、已裝模型及 SHA/版本/授權；核准安裝更新與環境 |
| 5. 試拍 | 真實本機小型生成，代表性關鍵圖及片段供使用者確認 |
| 6. 批次工作 | 每個鏡頭核對本地 workflow，依序派送，保留 prompt ID 與輸出校驗資訊 |
| 7. 後製驗收 | 逐鏡視覺檢查、聲畫字幕同步、FFmpeg 後製、FFprobe 技術驗證、私人交付 |

### 訪談方式

參考 [Grill Me / Grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md) 的依賴關係訪談方法。問一題、給具體選項及推薦、不問可憑檔案確認的事。範例：「你希望觀眾最後是笑出來（推薦，符合日常喜劇）、感動、還是留下懸念？」先處理這項決策，再問結尾如何安排。此處為獨立實作，沒有嵌入上游技能。

## 本機工具使用

以下命令在已授權工作站執行，路徑依實際位置調整。可直接使用 portable Python 的完整執行檔。請先打開本機 ComfyUI，切勿公開 API 或關閉安全機制；若服務不在運行，先報明，不偷偷啟動或安裝。

### 唯讀環境檢查

```sh
python scripts/film_local.py inspect --root /path/to/workstation --model-dir /path/to/models --manifest /path/to/model-manifest.json --hash
```

沒有 manifest 仍可檢查環境；提供清冊才進行指定檔案的比較與 SHA256 驗證。大型模型 hash 會讀磁碟，正在生成時可先省略 `--hash`；未計算的 SHA 不算已驗證。GPU/VRAM 由 nvidia-smi 讀取（不存在則顯示未知）；RAM 透過主機支援方法取得。查詢本機服務節點、模型選項及佇列，非真實推理驗證。清冊中的版本、授權、來源是輸入資料，助理須查官方模型卡核對；例如參考 [ComfyUI](https://github.com/Comfy-Org/ComfyUI)、[Wan](https://github.com/Wan-Video/Wan2.2)、[Z-Image](https://github.com/Tongyi-MAI/Z-Image)、[SAM2](https://github.com/facebookresearch/sam2)，不要假設最新或已安裝。先比對硬體與官方要求、免費開源性、所有相依組件及固定 revision，再取得同意更新。未裝或互斥的版本不強制補裝。

### 試拍與批次

- 複製 `templates/plan.example.json` 至私人專案 `plan.json`，填入故事、秒數與鏡頭，請確定逐項核准狀態是真實的。範例刻意都設為 false。
- 將驗證過的 ComfyUI API 格式 prompt JSON 放入 `workflows/`，素材按已確認工作流置於本機 ComfyUI input；不能將 GUI workflow JSON 直接傳給 API。只允許腳本內列出的本機基礎節點，未列出的節點須先由 Agent 查證不連網、不執行任意程式、再獨立審查擴充；不自動允許外部節點。允許上傳素材至遠端 localhost API 的說法僅指同一台使用者授權設備，絕不使用第三方 API。
- `SaveImage`／`SaveVideo` 的輸出前綴由工具限定，避免覆蓋其他專案；輸出從本機 API /view 下載到專案 renders 並計算 SHA。Windows ComfyUI /history 回傳的 subfolder 採伺服器端專用正規化（反斜線轉斜線）後仍嚴格核對專案／phase／鏡頭前綴；拒絕 UNC、磁碟機、絕對路徑、空白或重複分隔組件、點路徑、穿越與非法檔名，/view 只送安全相對目錄。使用者設定的檔案路徑規則不變。所有相對路徑必須在專案範圍內。

```sh
python scripts/film_local.py run --project /path/to/private-film --phase sample --confirm
# 使用者看完試拍且同意後，再更新計畫的 sample 核准欄位
python scripts/film_local.py run --project /path/to/private-film --phase full --confirm
```

`--confirm` 及計畫核准欄位是技術防呆，不等於使用者真的已同意。正式生成要求對應試拍已驗證且 workflow 未變。每次只執行一個鏡頭，等待其他生成工作先完成；每個專案只啟動一個工作程序。腳本寫 logs/state-*.json。建立專案根目錄的空檔 `PAUSE` 可在當前鏡頭結束後暫停；移除該檔再執行相同指令即可續作。不能按暫停就立刻中止 GPU 中現行工作。逾時則保留 prompt ID，續作繼續查詢；已完成的檔案僅在 SHA 及 workflow 一致時跳過。失敗鏡頭保留紀錄；使用 `--retry-failed` 前先核對錯誤原因，最多 3 次。若中斷在提交請求、尚未取得 prompt ID 的極短時間，腳本拒絕盲目重排，必須人工核對 ComfyUI queue、history 與已輸出檔案。不要刪除狀態或破壞已生成影片。要變更已完成鏡頭則另建版本／專案，保留原始結果。

### 後製驗收

依批准劇本及逐鏡秒數實際剪輯，必要時以 FFmpeg 燒入繁中 ASS/SRT 字幕、旁白、音效、原創配樂；請實看及實聽。自然臺灣繁中者優先使用本機合法 TTS/錄音，不能假稱真人或雲端高品質 TTS。只用原創／明確授權配樂和音效；不能重製受保護音樂。記錄原生解析度及任何後製升頻。

```sh
python scripts/film_local.py qa /path/to/output.mp4 --seconds 90 --width 1920 --height 1080 --fps 24 --require-audio --scan
```

QA 產生 FFprobe 實際結果，並用 FFmpeg 掃描長黑畫面、凍結及音量。黑／凍結旗標是需視覺審核的候選，不等於錯誤；檢查人物五官、走位、物理、字幕大小、音畫同步、對白語意及鏡頭一致性仍須觀察。未通過先修正，不誇大結果。

## 提示詞範例

- 「製作 60 秒奇幻故事短片。先問我故事結局，確認角色設定及我提供的兩張參考照片，之後才做劇本、分鏡、環境檢查與試拍；只在我的電腦本機生成。」
- 「製作 90 秒職場喜劇，臺灣繁中旁白；衣著、固定道具不能變。提供每鏡 4–6 秒的分鏡表，先確認素材，核對實際本機模型安裝與顯存，不升級正在使用的工作站。」
- 「我已有批准的劇本與素材。請從本機盤點開始，不必重問；先做 5 秒代表性試片，等我確認再分鏡生成，保存中斷續作紀錄。」
- 「今天不製片，只檢查本機模型、免費開源替代方案與已裝相依套件；不要安裝、更新或發送外部 API 請求。」
- 「影片已完成一半，請確認現有 prompt ID 與實際輸出檔案，再從未完成鏡頭繼續；不要重跑已驗收鏡頭。最後交付實際 MP4 與 QA 報告。」

## 測試、權限與限制

```sh
python -m unittest discover -s tests -v
```

2026-12-28：Linux Python 3.12.16 的 15 項回歸皆通過（含 Windows 格式輸出路徑及惡意路徑回歸）（詳見 [TEST_REPORT.md](TEST_REPORT.md)）。測試使用本機模擬 HTTP 服務（不需 GPU 或模型）、測試暫存目錄，以及有 FFmpeg 時由 FFmpeg 本機建立的非敏感測試片。模擬測試只證明調度／狀態／API 契約及技術驗證流程，不是 ComfyUI 真實運算或使用者 GPU 實驗。需要實際配對已安裝工作流及試拍驗證。圖生影原生解析度、每鏡耗時、模型輸入格式、支援節點、顯存、顯示卡驅動依實際模型與設備；硬體可能不足、連線可能中斷。允許本機生成不代表允許分享或將檔案上傳 GitHub。此倉庫僅提供通用腳本與流程，沒有私有素材、模型權重或 API 金鑰。

## 本機速度與品質 A/B 測試

影片模型的加速不能直接套用網路宣稱的倍率。先量測目前穩定配置，再比較候選：

1. 使用非敏感參考圖，固定同一工作流、種子、提示詞、解析度、121 幀（24 FPS 約 5 秒）、軟硬體配置；如輸出格式有差異應註明。首輪冷啟動與熱啟動分開記錄，至少各 2 次（同一資源預算的重複測試）。
2. 每組記錄模型 revision、依賴／套件 ABI、取樣步數、注意力模式、開始與結束時間、實際生成秒數、GPU 峰值顯存、CPU/RAM、是否失敗/黑畫面，失敗樣本仍計入。不可把安裝或純預覽計為影片生成。
3. 逐組看首／中／末幀和整段動作；比較人物臉孔與服裝、運動自然度、時間穩定、鏡頭連續性、色彩、物件位置，保存 A/B 實際輸出。將品質問題和運算時間同時交給使用者決定。
4. 候選來源可查 [Wan2.2 TI2V 5B Turbo](https://github.com/quanhaol/Wan2.2-TI2V-5B-Turbo)、[FastWan 2.2 TI2V 5B](https://huggingface.co/FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers)、[SageAttention](https://github.com/thu-ml/SageAttention)。截至 2026-12-28 查核，[Turbo 原作者授權檔](https://github.com/quanhaol/Wan2.2-TI2V-5B-Turbo/blob/main/LICENSE.md) 為 CC BY-NC-SA 4.0（限制商用；Kijai 轉製版仍須逐件核對來源與授權，不能當作不受限商用預設）；[FastWan 原模型卡](https://huggingface.co/FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers) 標示 Apache-2.0 且支援 3 步推理，仍需實測。這些並非保證現有 ComfyUI graph 可直接載入：核對基礎架構、官方固定 revision 與授權、可用硬體與 Windows/Linux／Python/PyTorch/CUDA ABI、依賴版本及支援節點。14B 的 LoRA 不可推定能套到 5B；先檢查相容性。僅執行已取得使用者授權的安裝和試拍，不在正在生成的工作站強行更新。
5. 使用者可選「快速模式」或「品質模式」，但只有實際 A/B 證據支持的最佳配置才可採用；不因步數更少或網路倍數而犧牲驗收。若測試失敗或品質退化明顯，保留原版本；不得聲稱跨裝置、跨模型可達固定倍數。

可複製 templates/benchmark.example.csv 至私人專案後，逐列填實測資料；範例沒有假結果。峰值顯存可用系統的 nvidia-smi 每秒取樣並保留日誌（若硬體／平台不支援，要記未知而非推測）。

以上為可重現測試程序，未附模型、未下載或安裝加速套件，也沒有替使用者宣告任何加速實測結果。
