# 原創歌曲聲線選擇與 HTDemucs（選用）

本流程是本機原創音樂的聲線管理及錄音品質驗收，不是歌手仿製服務。新歌曲不得預設套用先前專案的聲線或旋律。任何參考音源都留在使用者授權的電腦；公開技能不含音檔、聲紋參考、權重、帳密、私人路徑。

## 1. 開始製作前，請使用者選擇聲線

在已確認的歌曲需求中逐一確認女主唱、男主唱／Rap、和聲等聲部；每個聲部可獨立選擇。提示範例：

> 請選擇本曲男聲（例如：A. 全新男聲，指定明亮年輕男高音；B. 沿用先前你核准的某首原創 AI 男聲，僅作音色參考）。女聲及和聲亦可分別選擇。

- **A｜全新聲線（未選 B 時的預設）**：依本次風格描述音色、音域、情緒、國語口音等，重新生成；不要傳入舊的 `--voice`、已保存的聲音參考或舊歌曲樣本。若有參考一般曲風，只取非辨識性的風格特徵，不複製商業曲調或歌手聲紋。
- **B｜沿用已核准聲線（明確選用）**：先提醒這會嘗試重現指定的聲線／音色，而非新聲線。核對使用者指定的合法原創 AI 音源、聲部及使用權；不把過往某首核准歌曲等同本次核准聲線。使用者可改選 A，也可以只沿用男聲而重新生成女聲。先短測，量測及試聽後再決定是否錄製完整版。禁止用外部受保護歌曲重建旋律或模仿歌手、不上傳參考。對真人聲音須有對應權利與同意。
- 和聲不等同變聲或重複主唱：分清楚主旋律、和聲音程、男／女角色，量測實際演唱及拍點。若要作舞曲，以實際節拍和八拍編舞段落及容易跟唱的副歌為優先，不只追求數值高音。

保存本地的選擇紀錄（各角色 A／B、若 B 則參考素材名稱、批准範圍、取得日期與本機 SHA256）。不要把真人素材或私人樣本提交 GitHub。

## 2. HTDemucs 安裝與檢測（需要時才裝）

HTDemucs 可分離歌曲為 drums、bass、other、vocals。ACE Music V1 Flash 的聲線參考功能需要相容的 audio.cpp 專用音源分離模型；已安裝 PyTorch／torchaudio 的分離模型不等於 Flash 能取用。新聲線生成不一定需要此模組；若已核准原音只做 MV，也不必額外下載。

1. 盤點本機 Flash 的版本、實際模型根目錄、CPU／GPU、RAM、磁碟與現有 audio.cpp engine（`acemusic --version`、`acemusic ps --json`、`acemusic separate --help`、`acemusic reference --help`）。從已核准原創短樣本的歌曲 ID 執行 `acemusic separate <song-id> --list --json`，若服務未啟動需先確認可使用本機、該命令可能啟動輕量服務；檔案存在不代表 engine 可用。
2. 若缺項，向使用者說明用途、版本、授權、容量、來源、目前是否已有經驗證的 engine、是否需重新啟動該音樂服務，**取得同意才下載**。優先依 [ACE Music 原廠 audio.cpp 安裝指引](https://github.com/ACE-Music/ACE-Music-V1-Flash/blob/main/docs/AUDIOCPP.md)（固定版本的 `src/tools/audiocpp/install.py --add htdemucs`，先審查腳本及版本、不得直接執行不明下載腳本）。若已有相容 engine，亦可依下列已驗收手動權重／recipe 做法，不更新其他模型。
3. [HTDemucs 專用 GGUF 原廠轉檔](https://huggingface.co/audio-cpp/audio.cpp-gguf/tree/4c9a3098d552a0f3d9b2adc11638a11022c07d7e/HTDemucs-GGUF)，原模型 [facebookresearch/demucs](https://github.com/facebookresearch/demucs)，MIT；固定修訂 `4c9a3098d552a0f3d9b2adc11638a11022c07d7e` 的 F16 檔 `htdemucs-f16.gguf` 84,059,168 bytes（約 84.1 MB）。官方 SHA-256：
   `f8c54ba35df95aafea7881eac214b58ec18a73cbcb6ff5a90f4b762631a286b6`。
   先在專案獨立 staging 下載，核對雜湊、大小及 GGUF 標頭；未符合不得載入。需重新核對新版本。不能將此固定 hash 套用不同權重。
4. 既有 ACE Music 0.4.3 示範：將校驗通過模型放在 <實際模型根目錄>/audio.cpp/htdemucs-f16.gguf，新增同目錄 htdemucs.json（若名稱已存在，先核對，不覆蓋）：

```json
{
  "family": "htdemucs",
  "kind": "sep",
  "backend": "cpu",
  "path": "htdemucs-f16.gguf",
  "sample_rate": 44100,
  "license": "MIT",
  "mode": "offline"
}
```

   對已驗證相容的獨立 audio.cpp engine，依 CLI 文件設定 `ACEMUSIC_AUDIOCPP_SERVER` 為該伺服器執行檔的**絕對**路徑；環境變數需由服務啟動時繼承，而不是只在後續 client 設定。如列出 `available:false,reason:engine`，先核對 engine 路徑、版本及相容性；沒有 engine 時重新報告缺項。只在確認原服務無工作、且重啟影響範圍已獲同意時使用 `acemusic service stop` 後正常啟動同一服務。不啟動共用同一曲庫的第二服務、不繞過檔案鎖、不終止其他 AI 或重啟電腦。僅 loopback，無外部音訊傳輸。
5. 真機驗收：以自有 10–20 秒原創短樣本（先有歌曲 ID）執行：

```sh
acemusic separate <song-id> --list --json
acemusic separate <song-id> --model htdemucs -o "<new test directory>" --format wav --json
```

   須驗證 available=true、四軌真實 WAV 可解碼、時長對齊、峰值與 RMS，不能只看權重存在。這次已驗收 Windows／CPU、14 秒原創錄音分離四軌成功，服務回報處理秒數 13.92、輸出 14 秒；**不是聲線轉換或某個男女聲成品已驗收的宣稱**。測試時長與效能因設備及版本不同。

## 3. 聲線參考及品質驗收

若選擇 B，先核對本機 `acemusic reference --help` 與 audio encoder／授權狀態。[官方 CLI](https://github.com/ACE-Music/ACE-Music-V1-Flash/blob/main/docs/CLI.md)；不同版本功能可能不同。

```sh
acemusic reference "<approved original AI voice clip>" --as voice --start 0 --lyrics-file "<exact authorized lyrics>" --json
acemusic run "<new original song description>" --lyrics-file "<new lyrics>" --voice "<prepared reference ID>" --duration 20 --whole-song -o "<new preview.wav>" --json
```

片段最多約 20 秒，使用已核准的聲線、可確定的原詞；不將參考曲的旋律移植到新歌。音色參考不是將原音檔剪貼或不可變的歌手模型。警告：ACE Music 0.4.3 的 `--score` 與 `--voice` 互斥，不能同時使用；不要反覆提交必然失敗的參數。先選精準樂譜或聲線參考策略，以短樣本測試。如果兩者都必要，可合法產生互相配合的新錄音分軌並驗收，不能用舊歌剪接假裝全新作品。

- 完成後實際聽檢：歌詞清晰、自然過渡、女生亮高音與男聲音色有辨識度、Rap 有節奏和抑揚、和聲在正確段落。舞曲須有明確重拍和可編舞的八拍，不以設定 BPM 當成實測。
- 以合法用戶素材／新錄音分離人聲、估計 F0／節拍、核對歌詞時間；語音辨識與聲別分類只作輔助，錯誤／模糊時不得宣稱成功。新錄音分軌相加前須確認拍點、音程、句子與混音自然，不能直接疊兩首速度不同的歌。
- 任一核心聲部未通過，交付可驗證的試聽與限制、修正後再驗收；使用者先確定全曲好聽及聲線、完成指定聲部再凍結 WAV master 並生成 MV。
