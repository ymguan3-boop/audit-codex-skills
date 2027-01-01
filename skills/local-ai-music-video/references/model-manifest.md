# 本機候選工作流（需重新核對）

歷史實績是量化本機工作流；不是無條件必裝清單，不要公開或內建模型本體。以下權重為實際使用的名稱；下載前以官方工作流、檔案版本、實際節點 options 和角色需求確認，留本機清冊（repo/revision/relative file、bytes、hash、license、適用地域、取得日期）。

| 角色 | 文件/實驗工作流權重 | 官方來源及授權要點 |
|---|---|---|
| 音樂 | 使用者指定 ACE-Step 1.5 Turbo（2B DiT，按其官方硬體兼容性決定 LM） | [官方程式及安裝](https://github.com/ACE-Music/ACE-Step-1.5) MIT；[官方權重組織](https://huggingface.co/ACE-Step) 各權重另查，避免假站、未授權音源。 |
| 聲線參考／分離（選用） | audio.cpp HTDemucs F16，84,059,168 bytes；固定版本與 SHA256 見[聲線工作流](voice-workflow.md) | [ACE Music V1 Flash](https://github.com/ACE-Music/ACE-Music-V1-Flash)、[模型 GGUF](https://huggingface.co/audio-cpp/audio.cpp-gguf/tree/main/HTDemucs-GGUF)，原 [Demucs](https://github.com/facebookresearch/demucs) MIT。只在需沿用核准聲線或分離時按需安裝；不自動套用舊聲線。 |
| 圖片 | qwen_image_edit_2511_fp8mixed.safetensors | [Comfy-Org/Qwen-Image-Edit](https://huggingface.co/Comfy-Org/Qwen-Image-Edit) model card Apache-2.0；[官方 workflow](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/image_qwen_image_edit_2511.json)；須確認 FP8 支援、搭配相容 encoder/vae。 |
| 圖片 encoder | qwen_2.5_vl_7b_fp8_scaled.safetensors | Comfy 官方 template 對應檔案，核對 precise repo、版本和授權。 |
| 圖片 VAE | qwen_image_vae.safetensors | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI)；核對授權。 |
| 動態模型 | minimax_h3_ref2va_pruned_int8_convrot.safetensors | [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3) 配套文件；MiniMax H3 Community License **不是無條件開源**，使用/輸出地域等限制見下方。 |
| 動態 encoder | qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors | 同一 H3 配套檔案；需要硬體支援與相容版本。 |
| 動態 VAE | minimax_h3_video_vae_int8_convrot.safetensors、minimax_h3_audio_vae_fp32.safetensors | 同一 H3 配套。 |
| 動態 LoRA | minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors | 同一 H3 配套。 |
| 字幕 | ChenYuluoyan-Thin-Monospaced.ttf，v1.0 等寬 | [辰宇落雁體](https://github.com/Chenyu-otf/chenyuluoyan_thin) OFL1.1。 |

## 必讀授權門檻

- [MiniMax H3 LICENSE](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE)：定義排除地區為美國、歐盟、英國及韓國；Section V.4 的地區限制也涵蓋生成結果，Section III/IV/V 有散布、商業、使用限制；Section VI.4 並不代表允許在排除地區散布。請讀最新版及實際權重配套文件；無符合目標地區與發布用途的許可，停止使用 H3 為該目的生產，改用經實測且權利合適的本機候選模型或另獲授權，不以「開放權重」混淆授權。務必先釐清全球 YouTube/public 平台地域與是否能有效限制，否則保留私人且允許的用途，不直接公開。
- 配套模型本身也可能有額外授權，逐項查核。即便程式免費，不能假設作品權利、商用、衍生或分享地域不受限。
- 若需要其它模型或最新版本，不指定未查證的型號作替換。取得原廠/官方開放源、相容性、地區/輸出/商用規範及確定要使用者同意，再做短片 A/B 真實驗收。

## 正式工作流

Qwen 圖像定裝：UNETLoader、CLIPLoader（type qwen_image）、VAELoader 與官方多參考圖實際節點，按 /object_info 檢查 schema。使用固定角色/參考、實際 prompt、正負提示及 seed。曾使用 1120×640、18–24 steps，普通縮放至 1344×768 給影音工作流使用；對應比例在剪輯時略裁切。不要聲稱超解析。

H3 候選：UNETLoader（INT8）、CLIPLoader（minimax，NVFP4 AWQ）、兩個 VAE、MiniMaxH3ReferenceToVideo、MiniMaxH3AddGuide、LoraLoaderModelOnly、BasicGuider、KSamplerSelect（res_multistep）、BasicScheduler（simple，4 steps）、RandomNoise、SamplerCustomAdvanced、VAEDecode、VAEDecodeAudio、CreateVideo 24fps、SaveVideo；實際候選原生 1344×768，124幀約5.17秒，Turbo LoRA strength 1.0。曾使用 `MiniMaxH3AddGuide` 的 image 參考、LoadAudio＋audio_vae 按照 start=round(shot_start*24)/24 切 master 5.166667s 導引 WAV，32kHz stereo PCM16；必須先證明現有節點支持 audio/clip，不能盲填 schema。

允許依現有官方模型版本調整配置。圖像、影音、音樂推理均序列提交；使用官方 local API `/object_info`、`/queue`、`/prompt`、`/history/{prompt_id}`，保存每鏡 job ID/seed/workflow hash、待完成及輸出雜湊；禁止重複提交、錯誤需保留原輸出，重拍僅替換該鏡。模型載入要查顯存並等待空閒。曾發生 Windows memory access violation，服務及 queue 實際仍正常者不要僅憑 log 文本終止；真正崩潰才依官方 CLI help 試低顯存、停非必要 async offload 的獨立非正式樣本，不關安全機制或重啟電腦，不無限重試。
