# NOCA 選用式安裝、更新與修復

官方來源（安裝當日重新確認）：
- https://github.com/NVIDIA/NOCA/releases
- https://docs.nvidia.com/noca/docs/quickstart/requirements
- https://docs.nvidia.com/noca/docs/quickstart/installation
- https://docs.nvidia.com/noca/docs/quickstart
- https://docs.nvidia.com/noca/docs/docs/artifacts-and-skills
- https://docs.nvidia.com/noca/docs/docs/managed
- https://docs.nvidia.com/noca/docs/docs/vm-byovm

基線文件查核：2026-12-23。NOCA 尚屬早期研究工具，不假定下一版命令和部署限制不變。使用 Lite，不設推論路由、不下載模型；若日後單獨要求 Native，另行確認模型服務、成本及資安，不把既有 ChatGPT Plus 訂閱當成 API 金鑰。

## 1. 事前盤點及安裝計畫

1. 執行 `probe.py`，記錄狀態，辨識實際 Codex 宿主（WSL、Windows、Linux、macOS）、目前使用者、所需 OS／CPU、磁碟、Docker/Linux container engine 及可用 socket、Cosign、systemd/使用者服務、CLI 與官方 Skill。只收集必要的軟體版本、狀態；不掃描工作資料、憑證或其他人資料。
2. Windows 原生宿主只讀 `wsl --list --verbose`；確認 WSL2 Ubuntu 是否存在及運行，未運行不自動啟動於 check 模式。已獲安裝授權後才進入指定 WSL，再在同一發行版與使用者下做後續動作。Windows PowerShell 必要時由使用者執行 `wsl --install -d Ubuntu` 或安裝必要元件；若要重啟先回報，重啟後沿用紀錄。
3. WSL2 / Linux 需 systemd user manager、Linux Docker Engine、Cosign、curl、tar、sha256sum、lsof、憑證後端；macOS Apple Silicon 依官方指引使用 Docker/Colima、Cosign、登入中的 launchd user session；Multipass 只在本機 provisioning 需要，不為既有 BYOVM 強制安裝。確認硬體及機關 IT 許可。Linux Docker socket 等同高權限，不自行新增 docker 群組、不修改 daemon、防火牆或權限。
4. 顯示差異及來源、風險及更新範圍，先取得使用者明確選擇。現有可用的工具不重裝；需要提升權限、機關內部核准、重啟或對外網路時按政策處理。不得自動接受 Docker 授權或第三方條款。

目前官方 Requirements 明載 Linux 操作主機的 protected VM store 對 Linux target 的受管部署有限制，WSL2 quickstart 不能直接在 WSL 內建立 Multipass VM。若碰到此限制，不關閉憑證後端、不降級安全性，不啟動不明控制器；可另評估官方獨立控制器或另一支援之測試主機，必須驗證後才宣告可用。

## 2. 安裝 CLI 與官方 Skill

在實際 NOCA 操作主機內執行：
- 從 NVIDIA 官方 release 選 CLI、簽署 controllers、agent-image.json 同一相容完整版本，檢查 release tags 與 checksum。記錄 tag/SHA256。下載到暫存目錄，核對官方 checksums.txt；檢視官方安裝腳本或驗證 archive 來源及內容後，以一般使用者安裝至官方支援路徑。禁止直接 pipe 未經檢視的遠端腳本至 shell，禁止自動套用其他人提供的安裝指令。
- `noca version` 與 `noca --help`。未安裝或需更新才變更；先備份原執行檔及受管配置，保留使用者修改。若來源驗證或版本不符停止。
- `noca agent-skill install --agent codex --dry-run` 確認實際寫入目錄。若既有健康且同版跳過；若有自訂修改，先備份及比對，不能覆蓋。確認後執行 `noca agent-skill install --agent codex`，核對該宿主可讀取 noca-cli/SKILL.md。
- **Windows 原生 Codex 與 WSL Codex 是兩種宿主**。官方 CLI 在 WSL 寫入 Linux 家目錄並不等於 Windows 已註冊。若主要從 Windows 原生 Codex 呼叫，需先確認實際 Windows Codex skill 搜尋路徑，再經授權以已驗證官方 skill 副本註冊；保存 Windows 端專用本機 wrapper（不暴露參數，不寫明碼秘密），使用指定發行版的 `wsl.exe -d <distro> --exec <NOCA絕對路徑> <參數>`，禁止任意 shell 拼接。實際重啟 Codex 工作階段並驗證 skill 載入。無 Windows 本機權限或無法跨 Windows、WSL 呼叫則標記未驗；不假稱已註冊。OpenCode／Claude 不在本次 Codex 技能倉庫安裝範圍。

## 3. 建立隔離環境（不是安裝 Skill 就已完成）

- 先核對已存在的 `noca gateway status`；已運行且健康不重啟。獲准配置 Linux/WSL 憑證後端（官方 Secret Service 或受支援 systemd backend），執行 `noca credentials doctor` 再按需要 `noca gateway start`。OpenShell 由 NOCA 依版本管理，保留原服務。
- 使用專用測試目標、低權限帳號、授權本機資料夾及隔離網路。WSL2 只是操作端，Windows target 需要另行配置已登入桌面與 controllers（遠端註冊依官方要求及 IT 授權；不在正式主機擅開 SSH）。若使用現有 target，先核對其識別、作業系統、網路、帳號及用途，避免重複建立。依文件在已核准目標使用 `noca vm add` 或相應支援的註冊方式；不在正式帳號啟動。
- NOCA 控制器本身具桌面、shell 及檔案權限，**不能把 sandbox 隔離誤認為 target 也自動隔離**。只開必要網路路徑（必要控制端口 8000/8001/8002，TLS + token）；不可公開或直接對網際網路轉發，使用專用 profile。按官方 controller config 查核並恢復 Chromium 沙箱、同源政策、CSP、防護；禁止使用預設弱安全配置處理正式網站。
- `noca vm list`、`noca vm test <target>`（只有已核准的 SSH 目標）、`noca vm services status <target>` 驗證。使用實際已核准 target 名稱，無法確認即停止。
- 僅在隔離 target 建立或重用專用 Lite sandbox；現有目標被其他 sandbox 使用時先停止並確認，不踢掉其它工作。依 [acceptance.md](acceptance.md) 檢查及實測。
- 版本與結果保存在本機非同步非公開的 NOCA 選配狀態檔（系統私有設定位置，不進 Vault/Git）；只保存安裝 tag、已核准的測試 target 名稱、宿主、後端狀態、時間與證據位置，不保存 API key、SSH 密碼、Cookies 或畫面正文。失敗後只恢復本次變更的檔案/配置並停止本次新建服務；不刪除既有 sandbox、資料或 Vault，不影響核心第二大腦。
