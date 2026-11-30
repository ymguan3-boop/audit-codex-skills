"""一般審核通知 Word 草稿；非正式機關範本。"""
import argparse
import json
from pathlib import Path
from docx import Document

def build(data, output):
    for key in ("case_id", "agency", "items"):
        if not data.get(key):
            raise ValueError("缺少欄位: " + key)
    if not isinstance(data["items"], list):
        raise ValueError("items 須為陣列")
    for item in data["items"]:
        for key in ("id", "title", "text", "source"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError("通知事項缺少 " + key)
    if len({x["id"] for x in data["items"]}) != len(data["items"]):
        raise ValueError("事項 ID 重複")
    doc = Document()
    doc.add_heading("審核通知（草稿，未核定）", 0)
    doc.add_paragraph("案件識別：" + str(data["case_id"]))
    doc.add_paragraph("受通知機關：" + str(data["agency"]))
    for key, label in (("issuer","發文機關"),("deadline","期限"),("number","文號")):
        doc.add_paragraph(label + "：" + str(data.get(key) or "待確認"))
    for item in data["items"]:
        doc.add_heading(item["id"] + "、" + item["title"], level=1)
        doc.add_paragraph(item["text"])
    doc.add_page_break()
    doc.add_heading("內部來源核對（正式通知前移除）", level=1)
    for item in data["items"]:
        doc.add_paragraph(item["id"] + "：" + item["source"])
    output = Path(output)
    if output.suffix.lower() != ".docx" or output.exists():
        raise ValueError("須指定尚不存在的 DOCX")
    doc.save(output)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--content", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    build(json.loads(a.content.read_text(encoding="utf-8")), a.output)
