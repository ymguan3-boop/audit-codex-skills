# 安裝與硬體選型：先盤點，再按需安裝

## 性能分級（保守建議，不是模型官方最低要求）

| 用途 | 建議先決條件 | 實際驗收 |
|---|---|---|
| 既有素材剪輯、歌詞、片尾 | Python 3.11–3.13 依套件相容性，8 GiB RAM 起、可用磁碟不少於素材及輸出估算加 10 GiB、FFmpeg+FFprobe、Pillow/NumPy | 合成 5 秒、有聲與透明字幕，核對編解碼及字庫 |
| 原創音樂（如使用者指定 ACE-Step） | NVIDIA CUDA GPU 優先、8–16 GiB VRAM 按官方模型分級；CPU 等可依官方支援但較慢 | 15秒樣本及指定長度、聲線/歌詞核對，不以單句替代全曲 |
| 本機高品質 MV（Qwen Edit + H3 同類工作流） | 獨顯 16 GiB VRAM、64 GiB RAM 參考；先預留約 200 GiB 工作空間，實際按缺少模型+兩份暫存+專案素材動態計算 | 逐張圖與 3–5 秒真實影音生成，記錄峰值、時間、OOM、實際模型與版本 |
| 更低顯存／RAM | 先改低尺寸、短片段、較輕且授權合適的模型或僅剪輯；不承諾相同品質與速度 | 避免無法完成的全量批次；只在小樣本成功後擴大 |

實績：一台 RTX 5060 Ti 16 GiB、64 GiB RAM 的 Windows 設備，採量化本機模型與逐鏡序列生成，完整 1080p 24fps MV，約3分7.5秒、54分鏡、4500幀；H3 原生 1344×768 不是 1080p，最後普通縮放+裁切輸出，不宣稱超解析。完成時需保留系統可用記憶體、模型及快取，顯存仍可能不足。版本、影片長度與畫質影響性能；模型安裝前另對照官方需求。

## 唯讀探測指令

在目標主機以現有可信任的 Python 啟動：

```sh
python scripts/probe.py --profile edit --workspace "<project disk>" --python "<python executable>" --ffmpeg "<ffmpeg executable>" --ffprobe "<ffprobe executable>"
python scripts/probe.py --profile full --workspace "<project disk>" --comfy-root "<ComfyUI root>" --models-root "<optional shared models directory>" --comfy-url http://127.0.0.1:8188 --ace-root "<ACE-Step install>" --python "<actual local Python>"
```

可傳入 `--font` 檢查候選手寫字型存在；`--model-root` 覆蓋模型位置，其他自訂 ComfyUI 路徑由使用者明確提供。探測不搜整顆磁碟，不打開照片、歌詞、模型內容或認證資訊；沒有 NVIDIA 時顯存回報 unknown，不妄判為不可用。若已運行 ComfyUI，讀取真實 /system_stats、/object_info、/queue，只記錄概況、節點類型、候選模型是否存在，避免輸出 prompt 或工作內容。不得用第三方鏡像替代指定模型。結果需由助手針對實際分級解釋、補上官方當前授權及尺寸（不以探測的檔案存在替代 SHA256）。

## 安裝或更新（按需）

1. 選擇單獨工作資料夾與軟體環境，記錄本次版本、CLI help、官方下載 URL、hash、必要權重、bytes、訂閱/費用、license 和發布地區；只對明確缺項且授權相符者提出安裝計畫，取得使用者同意。至少保留已成功環境及回復路徑。
2. ComfyUI 優先官方 [安裝文件](https://github.com/Comfy-Org/ComfyUI/blob/master/docs/installation.md)；可用官方 Windows portable（依 GPU 選正確版本），或遵循官方手動安裝對應 OS/PyTorch/CUDA。官方 Python、uv 與 Git 僅依需求安裝；確認 NVIDIA driver 與實際 PyTorch CUDA 可用，禁止因一個模型不符而全面升級。讀 [PyTorch 安裝](https://pytorch.org/get-started/locally/)；在專用虛擬環境安裝必需相依，對 ComfyUI embedded Python 使用其專用方式，不混用系統環境。
3. 若要本機原創歌曲，依 [ACE-Step 1.5 安裝](https://github.com/ACE-Music/ACE-Step-1.5/blob/main/docs/en/INSTALL.md) 選可支援分級、使用官方 Git/發佈版。程式 MIT 不代表每個模型及輸出可任意分發；逐權重查模型卡。先以非敏感資料生成短原創樣本，管控模型選擇、LM offload、顯存、長度；同時間只跑單一 GPU 任務。不要直接執行來路不明腳本、第三方雲端。
4. 模型只在選定工作流需要時下載，使用 [Comfy 官方 workflow templates](https://github.com/Comfy-Org/workflow_templates)、官方 model card 取得實際模型名稱、子資料夾、固定修訂及 LFS/Xet 容量/雜湊。若下載必要模型缺少官方雜湊，不可宣稱已比對，記錄取得來源、固定 revision、本地 hash 並以模型卡檔案大小檢驗；來源/權利不明則停止。下載模型按實際 ComfyUI models 路徑放置，不是隨便改名字。 
5. FFmpeg+FFprobe 從 [FFmpeg 官方下載](https://ffmpeg.org/download.html) 頁面所列可靠發佈來源安裝，依 CPU/OS、可用授權及 codec 選擇。Pillow、NumPy、SciPy 視需要依官方套件庫、版本相容性選取。台灣繁體字型 [辰宇落雁體](https://github.com/Chenyu-otf/chenyuluoyan_thin)，OFL1.1；v1.0 Monospaced 經實際 Pillow 成功，v2.0 曾遇到 FreeType 問題，先用實際預定全字測試，不盲目更新字型。
6. ComfyUI 僅啟用 loopback 本地 API；核對 /object_info 內節點及選項，不暴露遠端、不使用 Comfy Cloud／伙伴付費 API。既有任務未結束不搶用 GPU、不關程序。以非敏感 sample 先生成圖片、5 秒圖生影和音訊 guide、短片實際解碼與字幕合成，記錄時間/峰值/錯誤。使用者確認代表性樣片後才進入正式批次。

## 選用聲線參考與音源分離（V1.1）

本機 ACE Music V1 Flash 若要沿用指定已核准 AI 聲線，先確認 HTDemucs / audio.cpp 兼容方案，缺項經同意才下載。全新聲線為預設，並非所有專案都需分離模型。已驗收固定 F16 權重及 CPU 四軌分離的方法、版本、SHA256、錯誤處理與使用者詢問範例見 [聲線選擇及 HTDemucs](voice-workflow.md)。既有 Python 分離安裝不能代替 Flash 的真機測試。
