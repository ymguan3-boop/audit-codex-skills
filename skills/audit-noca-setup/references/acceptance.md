# NOCA 安裝與操作驗收

只在已明確授權的隔離測試環境執行；不得進入正式 PCIC、正式帳號或私密瀏覽器。所有目標名稱都來自真實 `noca vm list` / `noca sandbox list` 和使用者確認；下列 `audit-lite-test` 為範例名稱。

## 分層查核

| 檢查 | PASS 證據 |
|---|---|
| CLI | `noca version` 符合官方已驗證 release |
| 環境 | Docker/Linux engine、Cosign、憑證後端、systemd/launchd 實際正常 |
| Skill | 官方 noca-cli 已在正確的 Codex 宿主被載入；Windows 原生須實測 WSL 接頭 |
| Gateway | `noca gateway status` 確認已連接，不僅 exit 0 |
| Target | 使用核准隔離帳號、控制器 TLS/授權、target 狀態實測；拒絕未核准網路、檔案及帳號 |
| Lite | 真實畫面截圖、讀取公開測試頁及驗證內容，依實際 allowlist 請求 |
| 回復 | 測試中止後可關閉測試工作，原設定與資料不變；第二次更新不重複安裝、建 VM 或覆寫既有 Skill |
| 正式 PCIC | 需要另行機關授權、瀏覽器安全驗收及人工登入；預設 SKIP，絕不可用煙霧測試宣告正式系統 PASS |

## 實際 Lite 煙霧測試（已安裝且核准後）

官方：https://docs.nvidia.com/noca/docs/docs/managed#lite

1. 檢查目標、sandbox 是否存在、是否已被使用，僅缺少時依實際 CLI help:
   ```bash
   noca sandbox create --name audit-lite-test --lite
   noca sandbox link audit-lite-test <核准的測試target>
   noca sandbox tools audit-lite-test
   noca task session start audit-lite-test --session-id <新的測試ID>
   noca task view audit-lite-test
   ```
2. 檢查 screenshot 是本次測試桌面且有可辨識內容；確認沒有登入憑證或其他敏感資訊。實測 terminal 唯讀：
   ```bash
   noca task send audit-lite-test --service terminal --method GET --path /command/working-directory
   ```
   HTTP status、body 和 CLI exit code 必須成功，不能僅驗證指令已送出。
3. 透過 `noca sandbox tools` 的實際 browser 請求合約，使用隔離 profile 開啟使用者核准的公開測試網址（例如 example.com）；核對頁面文字與網址，必要時以頁面觀察及結果讀回確認，不使用固定座標。若需測試實際下載，只使用無敏感內容的公開測試檔或專用本機 fixture，核對檔名、位元組大小與 SHA256；不得任意執行下載內容。
4. 用 `noca task session status` 檢查結果；關閉此測試建立的瀏覽 session、再用 `noca task session terminate audit-lite-test --status succeeded`。失敗時使用對應狀態，明確標注失敗項；若操作結果不明先讀回狀態，不盲目重送。測試環境可停用或保留，既有 sandbox 不刪。
5. 回報 PASS/FAIL/SKIP/未驗及各層時間、版本、證據（僅核准本機保存），重跑確認不新增重複資源。退出碼成功不代表畫面或政府網站驗證成功；僅有模擬或靜態資料需標明。預設 NOCA 選用，失敗不鎖住核心第二大腦。
