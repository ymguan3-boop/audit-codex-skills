# 專案輸出與機械驗收契約

建議在獨立工作區保存：
- project.json：AOI、模式、座標與垂直基準、日期、精度、輸出範圍
- asset-registry / manifest.json：來源、目標、四向近遠景、模型資產、QA、導覽驗證；使用 assets/manifest.example.json 的結構
- geometry/：.blend、.glb，區域可有切磚與LOD；保留原始碼／生成腳本
- previews/：四向／俯視渲染供核對
- web/：index.html、必要依賴、asset manifest、互動程式
- video/：（要求時）MP4、字幕及原創音樂
- qa/：問題清冊（ID、位置、證據、嚴重度、修正、再測、是否結案）、現況與模型對照、效能、實機/模擬差異
- report.md：來源、資料年分、各項覆蓋率、推估與未知、未結案項目、測試範圍、成果連結

四向狀態 observed/estimated/unknown/not_applicable，理由不可空；observed 必須列獨立核准使用的來源 ID。source.usage 是允許使用範圍；模型及發布來源明確不同。assets[].source_ids 必須可追溯且允許 model；公開輸出須許可 publish，記錄 attribution。

manifest 的每一個目標應有四個方向的 near/far，qa 包含 qa.md 的12個項目。每站 tour.stops 記錄目標 ID、必要資產 ID、每項資產成功時間、有效首幀時間 first_frame_at、ready_at、approach_at（同一時鐘的毫秒）。無實測列 pending，不能編造時間。recorded result 不是證明資料真實，需保存實際證據。

以 Python 3.9+ 執行（無第三方依賴）：
```sh
python scripts/check_manifest.py /path/to/manifest.json
python scripts/check_manifest.py /path/to/manifest.json --root /path/to/output
```
退出碼：0 契約記錄完整且無明列待核；2 結構錯誤／已有 FAIL；3 有待核事項。root 檢查資產檔案存在，無 root 不檢查檔案。它僅驗證紀錄一致性，不解析GLB、不驗證照片內容、授權真實性、道路拓撲、畫質或實機效能。務必另執行實際工具／人工檢驗。使用範本的例示資料必須替換，不可將合成樣本當成真實成果。
