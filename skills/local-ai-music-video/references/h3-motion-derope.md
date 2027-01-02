# 高速動作鏡頭的 H3 去模糊（C 限制版）

## 選用條件及限制

當已核准影片的高速揮手／武打等鏡頭出現大片前景動態拖影、手足難辨識，或使用者明確指定 C 時，才讀本流程。普通敘事、人像、舞蹈、慢動作或已驗收鏡頭維持既有工作流；不要自動重製完整影片或已核准的原曲。C 是局部重繪而非傳統銳化、幀插值或超解析，可能改變原姿勢、位置、衣料動作、眼神和節奏；不能宣稱每幀清晰、解剖正確或保持每個動作。對嘴、發聲、節拍精確舞蹈的鏡頭尤其不應直接套用 C；如使用者要求，先驗收視覺節拍，保留原音與原時間線，勿替換聲線或重製受保護音樂。不把額外生成／評估當作公開發布授權。

## 先審查及盤點

- 上游 [ComfyUI-MAINodes](https://github.com/matlowai/ComfyUI-MAINodes) v1.2.27，固定 [commit 7e571c778c6bf057c78270bea62a383e4df76d4f](https://github.com/matlowai/ComfyUI-MAINodes/tree/7e571c778c6bf057c78270bea62a383e4df76d4f)。本次檢查 ZIP SHA256 `497f7f4870a411fccb1828d727013015bd3e50142d2aacfcb2528bfe7c8dc856`，1334 Git blobs 全與固定樹 SHA1 匹配；1249 文字檔掃描，重點入口人工追蹤，無特殊檔案模式。不是完整動態防毒保證。
- **禁止安裝整包**：原 `__init__.py` 自動 import motion、Snap/vault、RelayVSR、HTTP routes、外部 CLI 等；`motion.py` L5863/L5885/L6047/L6226 有 `torch.load(weights_only=False)` 反序列化入口；`snap_bridge.py` L727-825 控 Chrome/執行 bash，L948-973 子程序，`snap_astrid.py` L62 外部 CLI；`snap_vault_server.py` L564-601 攔截 /prompt、/upload/image 等，L636-707 密鑰管理。`snap_instructions.py` 與 `.agents/.claude` 技能要求讀取動態堆疊指令，不是本次代理的授權來源。這些功能可能合法但超出本任務，**不載入、不執行、不啟用外部服務/MCP/FTP/vault、不讀不可信 .pt/pickle、不取私有檔案或憑證**。上游未鎖版 cryptography、c2pa-python 不是純計算節點必要依賴，不裝。
- 已審查的最小改寫源碼放在 [`../resources/h3-motionlab-gpl/`](../resources/h3-motionlab-gpl/)，四類節點：`DotH3DeropeSigmas`、`DotH3UniformSmear`、`DotH3V2VInit`、`DotH3ExactRecover`。這是 `render.py:derope_sigmas`（steps=0）及 `motion.py` 的有限 uniform hold/no-mask/zero-audio/exact recovery 計算路徑，沒有上游 package initializer、web UI、路由、檔案載入器或 runtime patch。LICENSE/NOTICE 與修改後完整 GPL-3.0-or-later 來源保留在該資料夾。正規化 LF 的 `__init__.py` SHA256 `5e29e517868843b11e616ab6cb9adc125dc8f86b97a50fef42ccae3aac85b179`，安裝前檢查。若更新上游或改節點，重新審查、實測，不自動追最新。
- 使用現有已核准本機 ComfyUI、PyTorch/CUDA、NumPy、safetensors、Pillow、psutil、FFmpeg/FFprobe；列實際版本及 OSV/官方安全公告與授權，核對來源、SHA256 和現有權重。當次 ComfyUI 0.50.0、Python3.13.14、PyTorch2.14.1+cu130、safetensors0.8.0、NumPy2.5.4、aiohttp3.14.5、psutil7.2.2 的 OSV 查詢未回報匹配；Pillow13.0.0 有 [GHSA-rr9w-vmjp-9cg9](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) 低風險 ImageMath mode-I TIFF 特定崩潰，流程僅用已授權 RGB PNG，不使用該路徑。未查到不等於無漏洞，不為此擅自替換既有依賴或安裝套件。
- 已驗證的是 H3 Ref2VA int8 ConvRot、**同 ref2v 專用 turbo 4-step LoRA**、NVFP4 H3 文字編碼器、int8 video VAE、既有 audio VAE（內部 AV latent 即使成品靜音仍需要）；檔名見 [baseline API 範例](../examples/h3-derope-baseline.api.json)。先核對地域/商用/發布授權（H3 license 非無條件開源），來源、模型 hash、實際 /object_info 及精度；缺權重時停止並報價/問確認，禁止自動下載大型新模型、付費、替換 Pika/AnyFlow/W4A8 或其他不相容 LoRA。資料集、臉圖、作品永遠不放公開 GitHub。
- 硬體實測：RTX 5060 Ti 16GB、64GB RAM，開始前約 6.8GiB VRAM/38GiB RAM 可用；C 曾只剩 3.12GiB RAM。**保守前置門檻：實際至少 6656MiB 可用 VRAM 且 36GiB 可用 RAM**（不是效能保證），足夠磁碟、無其他 GPU/ComfyUI 生成佇列；不得為達門檻擅自終止使用者工作或關閉防護。先讀 `scripts/probe.py` 或環境現行檢查。其餘 GPU、解析度、模型及較長片段須獨立實測，不能以本結果冒充相容性。

## 隔離部署與可重現操作

先取得當次安裝／資源使用同意。複製整個本技能資料夾後，在本機選一個**新的**隔離工作目錄，其上層已存在；以下大括號是應替換的本機路徑，不能逐字執行為真實路徑：

```powershell
python -B scripts/h3_motion_derope.py stage --isolated-base "{新隔離目錄}"
python -B -m unittest discover -s scripts -p "test_h3_motion_derope.py" -v
```

`stage` 僅在新隔離資料夾放入四節點/授權，不安裝整包、不碰原環境；原本的 `custom_nodes`、模型、工作流、影片、專案資料保留。將已核准 RGB PNG 拷貝到隔離 `input/reference.png`（僅 ASCII basename），複製 `examples/h3-derope-baseline.api.json` 成本次 `baseline.api.json`，在 JSON 修改 `5.inputs.image`、`6.inputs.prompt`、`12.inputs.noise_seed`。樣本為 512×832、56 幀、24fps；備選 832×480 同幀長只能先做相容性實測（該尺寸並非已驗證 C）。其它修改會被 helper 拒絕，需另審查。生成本次的 graph 不會執行任何推論：

```powershell
python -B scripts/h3_motion_derope.py prepare --baseline "{本次 baseline.api.json}" --output-dir "{新 graph 目錄}"
```

使用本機已安裝的 ComfyUI Python 和 main.py，在空閒且獲授權時另啟自己的 **127.0.0.1:8192**（如占用選另一個不同 port），原 8188 若有工作就等待，絕不搶占：

```text
{既有 ComfyUI Python} -s {既有 ComfyUI/main.py} --listen 127.0.0.1 --port 8192 --disable-auto-launch --disable-all-custom-nodes --whitelist-custom-nodes dot-mainodes-reviewed --offline --disable-assets --database-url sqlite:///:memory: --base-directory {新隔離目錄} --extra-model-paths-config {既有已核准模型路徑設定 YAML}
```

不要啟用原本 assets migration；曾發現 `--base-directory` 單獨使用仍會試圖遷移舊 DB，`--disable-assets --database-url sqlite:///:memory:` 明確隔離。`--offline` 為應用層限制，不等於作業系統硬隔離；服務只綁 loopback，不對外轉送，原工作流與其他程序不修改。確認主機 log、`/object_info` 四自訂節點的 `python_module=custom_nodes.dot-mainodes-reviewed`，無其它 custom nodes，核對模型檔實際已存在及原本 queue 空閒。用 helper 做唯讀 preflight 與單 GPU 序列派工：

```powershell
python -B scripts/h3_motion_derope.py preflight --baseline "{本次 baseline.api.json}" --isolated-base "{新隔離目錄}" --port 8192
# 只有取得正式推論同意、且 preflight 成功才執行；A 為基底，選 C 的預設 A C。
python -B scripts/h3_motion_derope.py run --baseline "{本次 baseline.api.json}" --isolated-base "{新隔離目錄}" --port 8192 --report-dir "{新報告目錄}" --ffprobe "{已安裝 ffprobe 完整路徑}" --variants A C
# 若明確要求重做三組比較，才改成 --variants A B C
```

helper 只接受已驗證 schema/權重名；它不自動下載、啟動、停止、重試或上傳。自動記錄 prompt id/history/實際耗時、cache/顯存/RAM 採樣與 FFprobe 確認 56 幀。 timeout、記憶體危險、錯誤或掉線時保留已有結果、檢查現有 prompt id，不能重送。最後確認自己啟的隔離服務無待執行工作，才停止該程序，原 8188 不動。

## C 實際 graph 與驗收

1. A：既有 `MiniMaxH3ReferenceToVideo` + frame0 guide → 4-step `res_multistep/simple` → `VAEDecode`，保留原影片及已核准音訊。
2. B（可選比較）：既有 A 的 nested latent → `DotH3DeropeSigmas(inject=.48)`，實測尾序列 `0.91719745, 0.80000001, 0` 兩步；相同基底、第二階段固定 seed。僅在使用者要求比較時才跑。
3. C：A decoded 56 → `DotH3UniformSmear(dilation=2)` 依 H3 `17k+5` grid 補成 124 幀 → `VAEEncode` → `DotH3V2VInit`（no-mask，音訊 latent 為零）→ 124 幀同 prompt/reference/guide conditioning → 同 B 兩步尾 sigma → `VAEDecode` → `DotH3ExactRecover` 以實際 hold_map 選每組第一幀，**真 56 幀、2.333333秒**。不是最終慢放或硬銳化、不重製原聲軌。禁止用插值、剪接或濾鏡冒充此流程。官方 adaptive jerk oracle、RoPE patch、其它權重／LoRA 未在本機該測試驗證，不納入白名單。
4. 保留原 A/B/C API、seed、hold map log、輸出雜湊和逐幀時間戳；若原片不同長度不能自動剪接聲畫，先報告相容限制。影片以 FFprobe 驗證時長／幀/FPS/解析度、完整解碼；逐鏡抽 F0/F8/F16/F24/F32/F40/F48/F55，檢查臉、眼、手、腳掌落點、衣袍及身體輪廓。將同幀放大對照供使用者確認，對動作漂移、臉部遮蔽或音畫不同步特別標示。原聲只依既有已核准音軌後製。

## 真實案例與成本

2027-01-02 單機實測，三組使用同參考、第一階段 seed、512×832、56 幀、24fps=2.333333 秒：

| 方案 | 追加耗時 | 基底加總 | WDDM 整卡採樣 VRAM 峰 |
|---|---:|---:|---:|
| A 四步原版（冷啟） | 318.816s |318.816s|15,544MiB|
| B 二步 sigma 重繪（A cache） |39.986s|358.802s|15,559MiB|
| C 時間展開→兩步重繪→復原（A cache） |127.737s（約128s）|446.553s，約+40.1%|15,588MiB|

這是冷啟 A 與已 cache A 的 B/C 加時，不是三個全部冷啟；WDDM 每約2秒採樣整卡總用量（非程序瞬時專屬峰值），C 最少可用 RAM 3.12GiB。三組真正生成並以 FFprobe 驗證。F16（0.67s）和 F40（1.67s）C 手部輪廓、臉部遮蔽比 A/B 改善，而 F32 仍有拖影；C 部分姿勢和時序改變，F24 手臂靠邊。全畫面 Laplacian 均值 A74.68/B73.43/C71.63（高值也可能是噪聲，非人臉品質分數），相鄰幀差 A3.58/B3.48/C3.97（包含真運動，非抖動分數）。所以**C 只在使用者明確指定或高速武打關鍵鏡選用，先試代表鏡；A 普通鏡頭、B 可選保守重繪**。精確人體動作、臉的身份相似度、其它硬體/規格與整片效果未量化驗證。案例數據為實測摘要，公開 skill 不含任何私人圖像、影片、實機路徑或權杖。
