# audit-report-builder — 審計機關調查報告自動彙整工具（v2）

依審計機關聯合稽察調查報告格式，將調查成果彙整為正式調查報告（.docx）。v2 以**設定檔模式**為主：以 JSON／YAML 描述章節、四段式查明處理事項與表格，先輸出骨架確認，再一次產出符合版式、表號連續、已完成清稿與 QA 檢核的報告。

## 特色

- **設定檔模式（JSON／YAML）**：章節、文字、法規引文、表格、表號全部由設定檔決定，不硬寫他案內容
- **兩段式流程**：`--skeleton` 先出章節骨架 markdown 供確認，再 `--config` 產 DOCX
- **版式對齊定稿**：A4、頁邊距/縮排/行高、標楷體、16/14/12/10pt、頁尾「- N -」、表1三欄懸掛縮排、表4分節式表格
- **表號自動管理**：自動連號、支援子表 `5-1`／`5-2`，正文以 `{{tbl:key}}` 引用，出稿檢查重號與漏號
- **事項四段式**：問題式標題→法規引文（`[附件P#]`）→事實→「擬通知……」
- **出稿前清稿與 QA**：強制標楷體、清除紅字／醒目提示／殘留繪圖；檢核表號、表題空格、字型、錯字、括號體例、附件頁碼、句末標點、表格細欄等，並輸出檢核報告
- **舊版後備模式**：保留 `--plan`／`--workpapers` 由調查計畫與工作底稿萃取初稿（`.docx`；`.doc` 需 pywin32）

## 檔案

| 檔案 | 說明 |
|---|---|
| `SKILL.md` | 技能規範：章節骨架、版式規格、設定檔欄位、工作流程與 QA 檢核清單 |
| `build_report.py` | 主程式 |
| `template/調查報告.docx` | 樣板（僅沿用頁面與樣式容器，內文清空重排） |
| `examples/調查報告範例設定.json` | 完整範例設定（宜蘭縣國土保育案節錄，可直接複製改寫） |

## 安裝

```powershell
# OpenCode
Copy-Item -Recurse -Force ".\*" "$env:USERPROFILE\.config\opencode\skills\audit-report-builder\"

# Codex（資料夾名 build_reportskill）
Copy-Item -Recurse -Force ".\*" "$env:USERPROFILE\.codex\skills\build_reportskill\"
```

相依套件：

```powershell
pip install python-docx lxml pywin32 pyyaml
```

## 使用方式

### 1. 先輸出骨架確認

```powershell
$sk = "$env:USERPROFILE\.config\opencode\skills\audit-report-builder"
python "$sk\build_report.py" --config ".\report_config.json" --skeleton ".\骨架.md"
```

### 2. 產出 DOCX 並執行 QA

```powershell
python "$sk\build_report.py" `
  --config ".\report_config.json" `
  --output ".\調查報告_YYYYMMDD.docx" `
  --qa `
  --lint-report ".\調查報告_YYYYMMDD_檢核報告.md" `
  --attachments ".\附件.pdf"    # 選用，可重複，用於核對 [附件P#] 頁碼上限
```

### 3. 舊版後備模式（僅供無設定檔之初稿）

```powershell
python "$sk\build_report.py" --plan ".\調查計畫.docx" --workpapers ".\工作底稿.docx" --output ".\調查報告_初稿.docx" --qa
```

## 主要參數

| 參數 | 說明 |
|---|---|
| `--config` | 設定檔路徑（JSON／YAML） |
| `--skeleton` | 輸出章節骨架 markdown |
| `--output` | 輸出 DOCX |
| `--qa` | 出稿前檢核（有錯誤時結束碼非 0） |
| `--lint-report` | 輸出檢核報告 markdown |
| `--attachments` | 附件 PDF，可重複，用於 `[附件P#]` 頁碼核對 |
| `--no-clean` | 不做清稿（保留紅字／醒目提示等，僅除錯用） |
| `--plan`／`--workpapers`／`--template` | 舊版後備萃取模式參數 |

## 注意事項

- 不覆蓋既有成果檔；新產出一律另存新檔。
- 設定檔欄位、版式規格與 QA 項目詳見 `SKILL.md`；完整範例見 `examples/調查報告範例設定.json`。
- 所有案件內容（機關名稱、數據、法規引文、附件頁碼）須由當次資料提供，不得杜撰。
