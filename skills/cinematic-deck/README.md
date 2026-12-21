# Cinematic Deck｜電影感故事簡報技能

**2026-12-21 新增**　|　[SKILL.md](SKILL.md)　|　[旁白、影片、限時版與 PDF](references/narration-video-pdf.md)

把演講大綱、教材或工具介紹做成有主角、有劇情的 3D 故事簡報。成品是一個可離線播放的 HTML，每幕最後有一張重點投影片；可以自動播放，也可以一頁一頁講。

## 可以做什麼

| 功能 | 來源 |
|---|---|
| 故事分幕、3D 紙雕場景、重點投影片、目錄、配樂與音效 | 原技能 v1.5.1 |
| 中文旁白（播放時配樂自動降低） | 本倉庫加值 |
| 簡報內嵌影片播放器 | 本倉庫加值 |
| 依報告時間精簡，並實測總長 | 本倉庫加值 |
| 輸出 PDF，並壓縮到指定大小 | 本倉庫加值 |

## 使用方式

1. 把整個 `cinematic-deck/` 資料夾複製到 Codex 的技能目錄（含 `references/`、`assets/`、`agents/`）。
2. 在 Codex 輸入，例如：
   - `使用 cinematic-deck 技能，把這份大綱做成故事簡報，主角是初任審計人員`
   - `在簡報中插入這支介紹影片，總長 5 分鐘以內`
   - `把簡報另存成 PDF，1 MB 以內`

## 播放操作

→ 或點擊：下一步｜A：自動播放｜空白鍵：播放／暫停影片｜S：本幕重點投影片｜K：暫停｜T：目錄

## 需求與限制

- 需要 Node 20 以上、Python 3.10 以上、FFmpeg，以及 Chrome 或 Chromium。製作時須連網下載原作者的範本與字型。
- 旁白文字會送到 Microsoft 線上語音服務，非公開審計資料不可使用。
- 已在 Windows 11 與 Chrome 實測；加值功能尚未在 macOS、Linux 測試。

## 授權

原技能由 Gary Hsieh 製作，採 MIT License：<https://github.com/romanticamaj/cinematic-deck>。詳見 [LICENSE](LICENSE) 與 [NOTICE.md](NOTICE.md)。
