# 實作案例：原創青年張三豐

原創虛構遊戲角色建模和動畫美術。以下均為實際生成參考及模型渲染，不是示意圖。V8 已由角色作者確認單段動畫，尚不代表遊戲內全部招式已完成。

## 一、原創八視圖
![ImageGen 實際參考八視圖](../assets/concept-eight-views.jpg)

## 二、參考擬合與 Blender 真實模型四視角
![實際四角度模型渲染](../assets/fitted-four-views.jpg)

Face Lab 臉部像素標記與 Body Wrap（包含估計點），擬合後由 Blender 雕整臉、人體比例、衣物、頭髮、眼部、骨架、蒙皮及材質。原擬合 RMS 4.01 像素僅是標點誤差，不能代表最終相似度。高模、中模、低模三種曾達433,934／192,696／70,274三角面；依用途決定，而非機械要求所有模型相同。

## 三、眼神與表情逐格驗收
![實際表情樣本](../assets/expression-study.jpg)

離線 Neko Animator 基礎承接 IK、釘腳、曲線及可編輯格式；Blender 烘焙骨架與形狀鍵。真實動畫回讀並分別檢查足部、眼神、表情、姿勢末端、全身連續動作與衣料跟隨。

## 四、V8 連續回擺與方向性衣料
![實際 V8 GLB 逐格全身及衣擺特寫](../assets/directional-cloth-sequence.jpg)

V7較長停頓及明顯上下起伏遭否決，V8 刪除長定格，使動作立即續上；衣袍與袖褶由方向性後曳形狀鍵、左右部位延遲復位替代垂直跳動。用相同骨架時間點開關 morph 量測，避免根骨移動混入服飾量測。這是藝術化烘焙動畫，不是真正即時布料物理。

V8 中模 192,696三角面、56骨、90動畫通道、35 weights 通道、4.4秒與60Hz含首末265樣本。Blender GLB實際回讀 265幀×34指定表面組＝9010組離散檢測，零指定交線；實際骨架座標與原曲線最大差約0.0021mm，獨立重建GLB逐位元一致。只代表這段指定範圍，不保證全部未測動作、任意玩法或裝置。原遊戲沒有在這個獨立驗收階段被修改。

## 來源及授權
- 原創角色與製作案例：《太極・風雷擂》官毅明。概念圖由 ImageGen 生成，四視角／表情／動作均為實際生成模型的渲染，按照作者要求展示；文件用圖片經縮放與JPEG壓縮，未另行授權整套角色模型公開分發。
- 臉身擬合：[Anime Character AI Guide / Face Lab](https://github.com/toyxyz/Anime-Character-AI-Guide/tree/22ed72c23f65a1c6ffe12110f6e3625a2ecdfd8e)，toyxyz。程式 MIT；指南、預設、資產 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。衍生修改包含臉身比例、臉部拓撲、眼部、膚色、髮服、骨架、權重、形狀鍵及動畫，依CC BY標示來源與變更。圖例不是原始資料或模型包。
- 動畫：[Neko Animator](https://github.com/neko-legends/neko-animator/tree/2bce3323fcafb0ef260ae5345f31aaee27e0be5a)，Neko Legends，MIT；核對的離線核心，未開啟桌面／MCP。Three.js／fflate依 MIT。這裡未分發相關上游程式、模型或私人原照。
