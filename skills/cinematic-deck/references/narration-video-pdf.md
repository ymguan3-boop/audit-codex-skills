# 旁白、內嵌影片、限時版與 PDF

以 `assets/narration-video-pdf.patch` 擴充原範本。補丁只對應 **v1.5.1**；其他版本若套用失敗，逐段手動合併，不要強制覆蓋。

## 安裝

```bash
npx degit romanticamaj/cinematic-deck#v1.5.1 my-talk && cd my-talk
git init                       # 必要：在別的 git 倉庫的子資料夾內，git apply 會略過檔案而不報錯
git apply --ignore-whitespace <本技能路徑>/assets/narration-video-pdf.patch
npm i -D msedge-tts            # 只有旁白需要
pip install pymupdf pillow playwright fonttools brotli numpy
```

字型、FFmpeg 與其他需求見 [setup.md](setup.md)。只能使用已安裝的 Chrome 時，設環境變數 `PW_CHANNEL=chrome`；Windows 執行 Python 請加 `-X utf8`。

## 旁白

1. `deck/script.js` 每拍的 `captions` 就是旁白，字幕與語音同一份文字。某拍不要旁白時，在該幕加 `narr: [true, false, …]`。
2. `node tools/tts-narr.mjs` 合成 `deck/narration/`（預設台灣女聲曉臻，可用 `TTS_VOICE`、`TTS_RATE` 更換），並印出每段實際秒數；文字沒變的段落沿用快取。
3. 拍長 `dur` 要大於語音秒數約 0.5–1 秒，也要大於該拍動畫的結束時間。再 `npm run build`，旁白會嵌入 HTML，播放時配樂自動降低。

**資安：** 旁白文字會送到 Microsoft 線上語音服務。非公開的審計資料、個資不可使用，請改用離線語音或不加旁白。

## 內嵌影片

- 影片放 `deck/video/intro.mp4`（H.264 + AAC），封面放 `deck/assets/vid_cover.webp`，在要播放的那一拍加 `video: true`，並設 `narr` 為 `false`。
- 手動：點中央按鈕或空白鍵播放／暫停，→ 略過。自動播放（A）會播完整支影片再往下。整支影片以 base64 嵌入，HTML 約增加影片大小的 1.33 倍。
- 位置在 `engine/src/engine/video.js` 的 `VIDEO_RECT`。3D 場景若有螢幕，鏡頭應對齊這個範圍。
- 檢查：`python -X utf8 -I tools/video-check.py docs/index.html`。

## 限時版（例如 5 分鐘）

1. 先問清楚時間是否包含影片與口頭說明。目標總長抓上限的 85–90%。
2. 影片長度固定，剩下的時間才分給故事。每張重點投影片（3 點）約 15 秒，所以**先減幕數，再減每幕的拍數，最後才縮短句子**；影片已示範過的內容不必另開一幕。
3. 另複製一份專案來改，保留完整版。刪拍時，場景檔裡引用該拍的 `s.k(n, …)` 與鏡頭 `rig` 的第 n 個位置要一起移除，否則會在投影片那一拍誤觸發。同步更新 `deck.json` 的 `music.loops`、`sfx.json` 的 `scenes`、終章的幕數文字。
4. `python -X utf8 -I tools/deck-time.py docs/index.html` 實測總長並列出每拍開始時間，回報實測值，不用估算值。

## 輸出 PDF

```bash
python -X utf8 -I tools/pdf.py docs/index.html out.pdf               # 片名＋每拍完成畫面，含書籤與可搜尋文字
python -X utf8 -I tools/pdf-small.py out.pdf small.pdf 980000        # 壓到指定位元組以內
```

PDF 不能播放影片：建立 `deck/video/stills.json`，內容如 `[[7, "開場"], [30, "開始分析"]]`（秒數與說明，最多 6 張），就會多一頁影片重點畫面。說明要與該秒畫面相符。壓縮後檢查 `verify-out/pdf/sheet.jpg` 與最小的字是否仍可讀。

## 內容原則（審計簡報）

- 照片、框選位置、缺失名稱與數字只用實際輸出或查證資料，不得編造；人物與場景等示意畫面標「示意」。
- 畫面說法要與程式行為一致。例如程式以不同顏色框出每項缺失，就不要寫「紅框」。
- AI 辨識是線索，簡報須說明仍由人員現場複核並對照契約與規範。
- API 金鑰、個資與未公開案件資料不得寫進 `script.js`、截圖或輸出檔；單一 HTML 會包含全部內容。

## 交付檢查

`npm run lint`、`npm test`、`npm run e2e`、`npm run verify`、`npm run audio`、`npm run perf`，加上 `video-check.py`（有影片時）與 `deck-time.py`（有時限時）。最後在會場電腦完整播一次。
