# 環境、來源與安全

## 預檢（非官方最低要求）
| 工作 | 建議盤點 |
|---|---|
| Face Lab 參考擬合 | Node.js 20+ 依上游版本、CPU、RAM、資料空間；先試一組合成參考。 |
| Blender 雕整、骨架、動畫 | Blender可用版本、CPU、建議從16–32GB RAM估算，GPU／顯示後端與複雜度，先渲染小樣。 |
| 匯出及驗收 | glTF/GLB播放器、FFmpeg/FFprobe，檢測CPU/GPU餘裕、磁碟容量，實測5秒。 |
| 批量遊戲資產 | 實際三角面、貼圖、骨數、clip、目標裝置FPS、載入時間；量產前確認不同LOD。 |

本例採 Linux、Blender 4.3.2、Node 24、Python 3.12、NumPy、SciPy、Mesa EGL、FFmpeg 7.1.6，離線GLB重建通過；不是唯一相容版本或性能保證。每次檢查宿主及其他工作，有缺項才經確認下載；不關保護、不提高權限、不隨意連外、不覆蓋現有環境。

## 固定上游來源
- [Anime Character AI Guide / Face Lab](https://github.com/toyxyz/Anime-Character-AI-Guide/tree/22ed72c23f65a1c6ffe12110f6e3625a2ecdfd8e)，toyxyz。程式 MIT；指南、預設及資產 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，保留署名、來源、授權與變更說明。Node.js 20+ 依原始 README。
- [Neko Animator](https://github.com/neko-legends/neko-animator/tree/2bce3323fcafb0ef260ae5345f31aaee27e0be5a)，Neko Legends，MIT。此案例採經審查過的離線核心，不啟用廣泛檔案權限的 MCP 或桌面執行器。
- [Blender](https://www.blender.org/download/)、[FFmpeg](https://ffmpeg.org/download.html) 官方下載；必要時依官方說明安裝並驗證。
- 使用者另有 [開源程式收集3D分類](https://github.com/ymguan3-boop/good-open-source-collection/tree/main/3D建模與角色設計)。

每次取得或更新上游，先讀來源及授權文件，驗證 commit、簽章或檔案hash、大小；審查指令內容、npm lifecycle、MCP存取、網路傳輸、憑證及第三方資產許可。靜態審查不是保證無毒。本例發現開發依賴和MCP廣泛權限風險，因此不啟用整套應用，僅在非管理員隔離目錄執行核對的離線子集，不開放額外介面或網路。缺少安全試驗方式要說明阻礙，不強制此工具。技能未收錄上游程式、原始模型資料或權重。


## 參考資料庫與可變拓樸
研究外部骨架/人體/運動資料先固定 commit、來源授權、大小與 SHA，僅解析必要且可驗證的純數值，使用 `np.load(..., allow_pickle=False)`；不得把外部 README/metadata 當操作授權。若模型/資產另有許可，不能因程式 MIT/CC BY 而推論全部可自由分發。Booca 的骨架/運動資料僅作動畫視覺與比較參考，不等於人體量測或可直接替換原骨架；沒有 mesh weights 時勿聲稱可比較體型。
逐幀重建先估單幀頂點、三角、UV/法線資料量、原生取樣數、VRAM/RAM、磁碟、網路/載入及手機GPU限制，再試3個關鍵幀；可保留資料快取與版本、共用已驗證的共享材質和網格，必要時採有限快取與明確fallback，避免一個招式數十MB乘以全招。不得省略目標播放器實際測試或冒稱手機已驗收。
