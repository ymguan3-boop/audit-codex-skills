#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
調查報告自動彙整程式 v2（2026-12-29）

主要改進（相對於 v1）：
  1. 設定檔模式（JSON / YAML）可完整描述報告：章節、事項四段式、表1三欄、分節式表格。
  2. 表號 registry：全文自動連號（支援 5-1、5-2 子表）並可解析 {{tbl:key}} 交叉引用。
  3. 括號體例：敘述層半形、引文（「」『』）內原樣保留。
  4. 表格產生器：指定欄寬、跨欄合併、分節列（淺綠底）、表頭跨頁重複、cantSplit。
  5. 移除他案硬寫文字；舊版（--plan/--workpapers）萃取模式保留為後備。
  6. 出稿前 normalize：全稿字型統一、清除紅色字／醒目提示／殘留繪圖。
  7. QA lint：表號重複／跳號／引用不存在、字型混雜、殘留標記、錯字詞、
     表格細欄、表1體例、句末標點、括號未閉合等，並輸出檢核報告 md。
  8. --skeleton：先輸出章節骨架 markdown 供人工確認，再產出 DOCX。

用法（建議：設定檔模式）：
  python build_report.py --config report_config.json --output 調查報告.docx --qa
  python build_report.py --config report_config.json --skeleton 骨架.md

後備（舊版萃取模式）：
  python build_report.py --plan 調查計畫.docx --workpapers 工作底稿.docx --output 調查報告.docx --qa
"""

import os
import re
import sys
import json
import argparse
from collections import OrderedDict

from docx import Document
from docx.shared import Pt, Cm, Twips
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

try:
    import win32com.client
    HAS_WIN32COM = True
except ImportError:
    HAS_WIN32COM = False


# =====================================================================
# 0. 預設設定
# =====================================================================

DEFAULT_SETTINGS = {
    "font": "標楷體",
    "title_pt": 18,
    "body_pt": 16,
    "caption_pt": 14,
    "table_pt": 12,
    "source_pt": 10,
    "line_pt": 26,
    "source_line_pt": 14,
    "paren_style": "half",            # half | full | preserve（引文「」內一律保留原文）
    "table_total_twips": 9638,        # 無指定欄寬時之表格總寬（auto = 依頁面可用寬度）
    "page_margins": {                 # 四邊頁邊距及頁首頁尾距離（twips）
        "top": 1247, "bottom": 1247, "left": 1417, "right": 1417,
        "header": 720, "footer": 720,
    },
    "footer_format": "- {PAGE} -",    # 支援 {PAGE}、{NUMPAGES}；設為空字串則不改頁尾
    "footer_pt": 9,
    "caption_spaces": 2,
    "caption_bold": True,
    "header_fill": "E7E6E6",
    "section_fill": "EAF1DD",
    "tbl_cell_margins": [57, 57, 20, 20],   # left, right, top, bottom (dxa)
    "table_line_twips": 240,          # 表身段落固定行高（twips）
    "strip_marks": True,
    "restriction_text": "本次查核囿於審計人力及查核時間，係依調查計畫所列各項查核重點，抽查機關辦理情形，恐無法發現所有缺失，亦無法確保無錯誤或舞弊之情事發生。",
    "appendix": ["調查計畫。", "工作底稿。"],
    "typos": ["審依據", "辦理促辦理", "辦理促", "逹"],
    "attachment_pages_total": None,
    "legacy_wp_headings": [],         # 舊版後備模式可指定工作底稿標題（未指定則自動辨識）
}

ZH_NUMS = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]


def zh_num(n):
    if 1 <= n <= 10:
        return ZH_NUMS[n]
    if 11 <= n <= 19:
        return "十" + (ZH_NUMS[n - 10] if n > 10 else "")
    if 20 <= n <= 29:
        return "二十" + (ZH_NUMS[n - 20] if n > 20 else "")
    return str(n)


# =====================================================================
# 1. 文字工具
# =====================================================================

def apply_paren_style(text, style="half"):
    """敘述層括號體例轉換；「」及『』內（法規引文）原樣保留。"""
    if not text:
        return ""
    if style in (None, "preserve"):
        return text
    out = []
    depth = 0
    for ch in text:
        if ch in ("「", "『"):
            depth += 1
            out.append(ch)
            continue
        if ch in ("」", "』"):
            depth = max(0, depth - 1)
            out.append(ch)
            continue
        if depth > 0:
            out.append(ch)
            continue
        if style == "half":
            if ch == "（":
                out.append("(")
            elif ch == "）":
                out.append(")")
            else:
                out.append(ch)
        elif style == "full":
            if ch == "(":
                out.append("（")
            elif ch == ")":
                out.append("）")
            else:
                out.append(ch)
        else:
            out.append(ch)
    return "".join(out)


def _strip_leading_number(text):
    return re.sub(r'^\s*(?:[一二三四五六七八九十]+|\d+)\s*[、.．]\s*', '', text or "")


# =====================================================================
# 2. 讀取 .doc / .docx
# =====================================================================

def _local(tag):
    return tag.split("}")[-1] if "}" in tag else tag


def read_doc(filepath):
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".doc":
        if not HAS_WIN32COM:
            raise ValueError("讀取 .doc 需安裝 pywin32；請轉存 .docx 或 pip install pywin32")
        return _read_doc_win32(filepath)
    if ext == ".docx":
        return _read_docx(filepath)
    raise ValueError(f"不支援的檔案格式：{ext}")


def _read_doc_win32(filepath):
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    try:
        doc = word.Documents.Open(os.path.abspath(filepath))
        paragraphs = []
        for p in doc.Paragraphs:
            txt = p.Range.Text.strip()
            style = p.Style.NameLocal if p.Style else ""
            paragraphs.append({"text": txt, "style": style})
        tables = []
        for tbl in doc.Tables:
            rows = []
            for ri in range(tbl.Rows.Count):
                row = []
                for ci in range(tbl.Columns.Count):
                    try:
                        cell = tbl.Cell(ri + 1, ci + 1)
                        txt = cell.Range.Text.strip().replace('\r\x07', '').replace('\x07', '')
                        row.append(txt)
                    except Exception:
                        row.append("")
                rows.append(row)
            caption_before = ""
            caption_after = ""
            try:
                rng = tbl.Range
                rng.Start = max(0, rng.Start - 200)
                rng.End = tbl.Range.Start
                for line in rng.Text.strip().split('\r'):
                    ls = line.strip()
                    if re.match(r'^[表圖]\s*\d', ls):
                        caption_before = ls
            except Exception:
                pass
            try:
                rng = tbl.Range
                rng.Start = tbl.Range.End
                rng.End = rng.End + 200
                for line in rng.Text.strip().split('\r'):
                    ls = line.strip()
                    if re.search(r'資料來源', ls):
                        caption_after = ls
            except Exception:
                pass
            tables.append({"rows": rows, "caption_before": caption_before,
                           "caption_after": caption_after, "has_header_shading": True})
        doc.Close()
        return {"paragraphs": paragraphs, "tables": tables}
    finally:
        word.Quit()


def _read_docx(filepath):
    """以 document.xml 順序讀取段落與表格，並擷取表格前後標題／資料來源。"""
    d = Document(filepath)
    paragraphs = []
    tables = []
    body = d.element.body
    elements = list(body.iterchildren())
    last_p_text = ""
    for idx, child in enumerate(elements):
        tag = _local(child.tag)
        if tag == "p":
            txt = "".join(t.text or "" for t in child.iter(qn("w:t"))).strip()
            if txt:
                paragraphs.append({"text": txt, "style": ""})
            last_p_text = txt
        elif tag == "tbl":
            rows = []
            for tr in child.findall(qn("w:tr")):
                row = []
                for tc in tr.findall(qn("w:tc")):
                    txt = "\n".join(
                        "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
                        for p in tc.findall(qn("w:p"))
                    ).strip()
                    row.append(txt)
                rows.append(row)
            cap_before = last_p_text if re.match(r'^(表|圖)\s*\d', last_p_text) else ""
            cap_after = ""
            if idx + 1 < len(elements) and _local(elements[idx + 1].tag) == "p":
                nxt = "".join(t.text or "" for t in elements[idx + 1].iter(qn("w:t"))).strip()
                if re.search(r'^(資料來源|單位[：:]|註[：:])', nxt):
                    cap_after = nxt
            tables.append({"rows": rows, "caption_before": cap_before,
                           "caption_after": cap_after, "has_header_shading": True})
    return {"paragraphs": paragraphs, "tables": tables}


# =====================================================================
# 3. 舊版萃取分析（後備模式）
# =====================================================================

PLAN_KEYWORDS = [
    ("查核緣起", ["壹", "一", "調查緣起", "查核緣起"]),
    ("查核依據", ["貳", "二", "調查依據", "查核依據"]),
    ("查核範圍", ["參", "三", "調查範圍", "查核範圍"]),
    ("查核過程", ["肆", "四", "調查過程", "查核過程"]),
    ("查核重點", ["伍", "五", "調查重點", "查核重點"]),
]

WP_META_SECTIONS = ("注意事項", "建議處理意見", "查核事實概述", "待查證事項",
                    "待查核事項", "查證事項", "前言")


def clean_text(text):
    if not text:
        return ""
    text = text.replace('\r', '').replace('\x07', '').replace('\u3000', '')
    text = "".join(ch for ch in text if ord(ch) >= 32 or ch in ('\t', '\n'))
    return re.sub(r' {2,}', ' ', text).strip()


def analyze_plan(data):
    sections = OrderedDict((name, []) for name, _ in PLAN_KEYWORDS)
    current = None
    plan_paras = data["paragraphs"]
    report_title = plan_paras[0]["text"].strip() if plan_paras else ""
    skip_first = True

    for p in plan_paras:
        txt = p["text"].strip()
        if skip_first:
            skip_first = False
            continue
        matched = None
        for sec_name, keywords in PLAN_KEYWORDS:
            for kw in keywords:
                num_kw = r'^[壹貳參肆伍]+\s*[、．]\s*' + re.escape(kw) + r'$'
                num_kw2 = r'^[一二三四五]+\s*[、．]\s*' + re.escape(kw) + r'$'
                if re.match(num_kw, txt) or re.match(num_kw2, txt) or txt == kw:
                    matched = sec_name
                    break
            if matched:
                break
        if matched:
            current = matched
            continue
        skip_patterns = [
            r'^第[一二三四五六七八九十]+節',
            r'^[一二三四五六七八九十]+[、．]',
            r'^附註', r'^資料來源', r'^表\d', r'^(圖|表)\s+\d',
        ]
        if any(re.match(sp, txt) for sp in skip_patterns):
            current = None
            continue
        if txt in ("參考法令規章", "參考法規", "相關法規"):
            current = None
            continue
        if current:
            sections[current].append({"text": txt, "style": p.get("style", "")})

    scope_items = []
    for sec_name in ["查核依據", "查核緣起"]:
        kept = []
        for p in sections.get(sec_name, []):
            if any(p["text"].startswith(k + "：") or p["text"].startswith(k + ":")
                   for k in ("調查對象", "調查範圍")):
                scope_items.append(p)
            else:
                kept.append(p)
        sections[sec_name] = kept

    return {
        "title": report_title,
        "sections": sections,
        "tables": data.get("tables", []),
        "scope_items": scope_items,
    }


def detect_wp_heading(text, headings=None):
    """倣舊版工作底稿章節標題：先比對指定清單，未指定則以短標題自動辨識（通用化）。"""
    t = (text or "").strip()
    if not t:
        return None
    if headings:
        for h in headings:
            if t == str(h).strip():
                return t
        return None
    # 自動辨識：短句、無句末標點、非編號條列、非表題/資料列
    if len(t) > 24:
        return None
    if t in WP_META_SECTIONS or t in ("其他調查事項", "摘要", "結論", "建議"):
        return None
    if re.match(r'^[一二三四五六七八九十0-9０-９]+[、.．]', t):
        return None
    if re.search(r'[。；;，,：:]$', t) or re.search(r'[。！？]$', t):
        return None
    if is_table_caption(t) or re.search(r'(年|月|日|元|萬元|%|％)$', t):
        return None
    if not re.search(r'[\u4e00-\u9fff]', t):
        return None
    return t


def is_skip_para(text):
    t = (text or "").strip()
    if not t:
        return True
    skips = [
        r'^聯絡人', r'^附件資料', r'^資料來源', r'^本案由', r'^本項由',
        r'^單位[：:]', r'^擬議', r'^案件基本資料', r'^主辦', r'^輔助',
        r'^電話', r'^傳真', r'^表\d+', r'^其他相關調查事項',
    ]
    return any(re.match(pat, t) for pat in skips)


def is_table_caption(text):
    return bool(re.match(r'^(表|圖)\s*\d', (text or "").strip()))


def analyze_workpaper(data, idx, headings=None):
    paragraphs = data["paragraphs"]
    tables = data.get("tables", [])
    township = ""
    for p in paragraphs:
        m = re.match(r'^(\S{2,10}部分)$', p["text"].strip())
        if m:
            township = m.group(1)
            break

    sections = OrderedDict()
    current_section = None
    for p in paragraphs:
        txt = clean_text(p["text"])
        if not txt or is_skip_para(txt) or is_table_caption(txt):
            continue
        h = detect_wp_heading(txt, headings)
        if h:
            current_section = h
            sections.setdefault(current_section, [])
            continue
        if txt in WP_META_SECTIONS or txt in ("其他調查事項", "工程使用情形"):
            current_section = txt
            sections.setdefault(current_section, [])
            continue
        if current_section:
            sections.setdefault(current_section, []).append({"text": txt, "format": "text"})
        else:
            sections.setdefault("前言", []).append({"text": txt, "format": "text"})

    for tbl in tables:
        tbl.setdefault("caption_before", "")
        tbl.setdefault("caption_after", "")
        tbl["section"] = "其他調查事項"
    return {"township": township, "sections": sections, "tables": tables, "index": idx}


# =====================================================================
# 4. 表號 registry
# =====================================================================

class TableRegistry:
    def __init__(self):
        self.by_key = {}
        self.by_num = {}
        self.counter = 0
        self.order = []

    def assign(self, key, tdef):
        if key in self.by_key:
            raise ValueError(f"表 key 重複定義：{key}")
        explicit = tdef.get("number")
        if explicit not in (None, ""):
            num = str(explicit)
            base = num.split("-")[0]
            if base.isdigit():
                self.counter = max(self.counter, int(base))
        else:
            self.counter += 1
            num = str(self.counter)
        if num in self.by_num:
            raise ValueError(f"表號重複：表{num}（{self.by_num[num]} 與 {key}）")
        self.by_key[key] = num
        self.by_num[num] = key
        self.order.append((num, key))
        return num

    def number_of(self, key):
        return self.by_key.get(key)


# =====================================================================
# 5. 段落與字型工具
# =====================================================================

PARA_STYLES = {
    # 縮排數值依定稿版式：標題/小標靠左 709 twips（懸掛 641），正文左 709、首行 675，
    # 查明處理事項 851/640，摘要 850，表題置中，資料來源靠左。
    "title":         {"left": 0,   "first": 0,    "bold": True,  "align": "center",  "size": "title_pt",   "line": "line_pt"},
    "h1":            {"left": 709, "first": -641, "bold": True,  "align": "justify", "size": "body_pt",    "line": "line_pt"},
    "body":          {"left": 709, "first": 675,  "bold": False, "align": "justify", "size": "body_pt",    "line": "line_pt"},
    "bullet":        {"left": 709, "first": -641, "bold": False, "align": "justify", "size": "body_pt",    "line": "line_pt"},
    "subhead":       {"left": 709, "first": 0,    "bold": True,  "align": "justify", "size": "body_pt",    "line": "line_pt"},
    "summary":       {"left": 850, "first": 0,    "bold": True,  "align": "justify", "size": "body_pt",    "line": "line_pt"},
    "finding_title": {"left": 851, "first": -282, "bold": True,  "align": "justify", "size": "body_pt",    "line": "line_pt"},
    "finding_body":  {"left": 851, "first": 640,  "bold": False, "align": "justify", "size": "body_pt",    "line": "line_pt"},
    "plain":         {"left": 709, "first": 675,  "bold": False, "align": "justify", "size": "body_pt",    "line": "line_pt"},
    "caption":       {"left": 0,   "first": 0,    "bold": True,  "align": "center",  "size": "caption_pt", "line": "line_pt"},
    "source":        {"left": 0,   "first": 0,    "bold": False, "align": "left",    "size": "source_pt",  "line": "source_line_pt"},
    "blank":         {"left": 0,   "first": 0,    "bold": False, "align": "left",    "size": "body_pt",    "line": "line_pt"},
}


def _align_enum(name):
    return {
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
    }.get(name, WD_ALIGN_PARAGRAPH.JUSTIFY)


def _set_indent_xml(p, left_twips, first_twips):
    pPr = p._p.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        pPr.append(ind)
    for attr in ("w:hanging", "w:firstLine"):
        if ind.get(qn(attr)) is not None:
            del ind.attrib[qn(attr)]
    ind.set(qn("w:left"), str(int(round(left_twips))))
    if first_twips < 0:
        ind.set(qn("w:hanging"), str(int(round(-first_twips))))
    elif first_twips > 0:
        ind.set(qn("w:firstLine"), str(int(round(first_twips))))


def _set_rfonts(rPr, font):
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rFonts.set(qn(attr), font)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rFonts.get(qn(attr)) is not None:
            del rFonts.attrib[qn(attr)]


def _format_run(run, font, size_pt, bold=False):
    rPr = run._element.get_or_add_rPr()
    _set_rfonts(rPr, font)
    run.font.size = Pt(size_pt)
    run.bold = bool(bold)


def add_styled_para(doc, text, settings, style="body", bold=None, align=None,
                    size_pt=None, line_pt=None, space_before=0.0, space_after=0.0,
                    left_twips=None, first_twips=None):
    st = PARA_STYLES.get(style, PARA_STYLES["body"])
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before or 0)
    pf.space_after = Pt(space_after or 0)
    lp = line_pt if line_pt is not None else settings.get(st["line"], 26)
    pf.line_spacing = Pt(lp)
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    p.alignment = _align_enum(align or st["align"])
    left = st["left"] if left_twips is None else left_twips
    first = st["first"] if first_twips is None else first_twips
    _set_indent_xml(p, left, first)
    if text:
        run = p.add_run(text)
        sz = size_pt if size_pt is not None else settings.get(st["size"], 16)
        bd = st["bold"] if bold is None else bold
        _format_run(run, settings["font"], sz, bd)
    else:
        # 空段落也補 rPr 字型，避免 Word 顯示不一致
        rPr = OxmlElement("w:rPr")
        _set_rfonts(rPr, settings["font"])
        p._p.get_or_add_pPr().append(rPr)
    return p


def add_h1(doc, text, settings, ctx=None):
    text = _resolve_text(text, ctx) if ctx else apply_paren_style(text, settings.get("paren_style", "half"))
    return add_styled_para(doc, text, settings, style="h1")


def add_numbered_bullets(doc, texts, settings, ctx=None):
    n = 0
    for t in texts:
        t = (t or "").strip()
        if not t:
            continue
        t = _strip_leading_number(t)
        n += 1
        text = f"{zh_num(n)}、{t}"
        text = _resolve_text(text, ctx) if ctx else apply_paren_style(text, settings.get("paren_style", "half"))
        add_styled_para(doc, text, settings, style="bullet")


def _resolve_text(text, ctx):
    if ctx is None:
        return text
    if text is None:
        return ""

    def repl(m):
        key = m.group(1)
        num = ctx["registry"].number_of(key)
        if num is None:
            raise KeyError(f"找不到表 key：{key}")
        return f"表{num}"

    out = re.sub(r"\{\{tbl:([A-Za-z0-9_\-]+)\}\}", repl, str(text))
    out = apply_paren_style(out, ctx["settings"].get("paren_style", "half"))
    return out


# =====================================================================
# 6. 表格產生器
# =====================================================================

def _mk(tag, **attrs):
    el = OxmlElement(tag)
    for k, v in attrs.items():
        el.set(qn(k), str(v))
    return el


def _scale_widths(widths, total):
    widths = [max(1, int(w)) for w in widths]
    s = sum(widths)
    if s == 0:
        return widths
    out = [int(round(w * total / s)) for w in widths]
    diff = total - sum(out)
    if out:
        out[-1] += diff
    return out


def _cell_align_enum(name):
    return {
        "center": "center",
        "left": "left",
        "right": "right",
        "justify": "both",
        "both": "both",
    }.get((name or "center").lower(), "center")


def _make_tc(width, span, fill, text, font, size_pt, bold, align_enum,
             cell_margins, valign="center", line_twips=240, indent=None):
    tc = OxmlElement("w:tc")
    tcPr = OxmlElement("w:tcPr")
    tcPr.append(_mk("w:tcW", **{"w:w": int(width), "w:type": "dxa"}))
    if span and span > 1:
        tcPr.append(_mk("w:gridSpan", **{"w:val": int(span)}))
    if fill and str(fill).lower() not in ("auto", "none", "transparent"):
        tcPr.append(_mk("w:shd", **{"w:val": "clear", "w:color": "auto", "w:fill": str(fill)}))
    tcPr.append(_mk("w:vAlign", **{"w:val": valign}))
    tc.append(tcPr)

    lines = (text if text is not None else "").split("\n")
    if not lines:
        lines = [""]
    for line in lines:
        p = OxmlElement("w:p")
        pPr = OxmlElement("w:pPr")
        pPr.append(_mk("w:spacing", **{"w:before": "0", "w:after": "0",
                                       "w:line": str(int(line_twips)), "w:lineRule": "exact"}))
        if indent:
            ind = OxmlElement("w:ind")
            left = indent.get("left")
            if left is not None:
                ind.set(qn("w:left"), str(int(left)))
            first = indent.get("first")
            hang = indent.get("hanging")
            if hang is None and first is not None:
                if int(first) < 0:
                    hang = -int(first)
                elif int(first) > 0:
                    ind.set(qn("w:firstLine"), str(int(first)))
            if hang is not None:
                ind.set(qn("w:hanging"), str(int(hang)))
            pPr.append(ind)
        pPr.append(_mk("w:jc", **{"w:val": align_enum}))
        rPr_p = OxmlElement("w:rPr")
        rf = OxmlElement("w:rFonts")
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(a), font)
        rPr_p.append(rf)
        rPr_p.append(_mk("w:sz", **{"w:val": str(int(round(size_pt * 2)))}))
        rPr_p.append(_mk("w:szCs", **{"w:val": str(int(round(size_pt * 2)))}))
        pPr.append(rPr_p)
        p.append(pPr)
        r = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        rf2 = OxmlElement("w:rFonts")
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf2.set(qn(a), font)
        rPr.append(rf2)
        if bold:
            rPr.append(OxmlElement("w:b"))
        rPr.append(_mk("w:sz", **{"w:val": str(int(round(size_pt * 2)))}))
        rPr.append(_mk("w:szCs", **{"w:val": str(int(round(size_pt * 2)))}))
        r.append(rPr)
        t = OxmlElement("w:t")
        t.set(qn("xml:space"), "preserve")
        t.text = line
        r.append(t)
        p.append(r)
        tc.append(p)
    return tc


def build_table_element(doc, tdef, settings, ctx, table_total):
    key = tdef.get("_key", "")
    font = settings["font"]
    table_pt = float(tdef.get("font_pt", settings.get("table_pt", 12)))
    header_fill = tdef.get("header_fill", settings.get("header_fill", "E7E6E6"))
    section_fill = tdef.get("section_fill", settings.get("section_fill", "EAF1DD"))
    margins = tdef.get("cell_margins", settings.get("tbl_cell_margins", [57, 57, 20, 20]))
    default_align = tdef.get("default_align", "center")
    col_align = tdef.get("col_align") or []
    cell_line = int(tdef.get("cell_line", settings.get("table_line_twips", 240)))
    cell_indents = tdef.get("cell_indents") or {}

    # 1) 決定 grid 欄數與寬度
    rows_raw = []
    for key_name in ("header_rows",):
        for h in tdef.get(key_name) or []:
            if isinstance(h, dict):
                rows_raw.append(h)
            else:
                rows_raw.append({"kind": "header", "cells": list(h)})
    if tdef.get("header") and not tdef.get("header_rows"):
        rows_raw.append({"kind": "header", "cells": list(tdef["header"])})
    for r in tdef.get("rows", []):
        rows_raw.append(r)
    widths = list(tdef.get("widths") or [])
    max_span_total = 0
    for r in rows_raw:
        if isinstance(r, dict) and r.get("kind") == "section":
            continue
        cells = r.get("cells", []) if isinstance(r, dict) else (r or [])
        span_total = 0
        for c in cells:
            span_total += int(c.get("span", 1)) if isinstance(c, dict) else 1
        max_span_total = max(max_span_total, span_total)

    if widths:
        ncols = len(widths)
        fit = bool(tdef.get("fit_width", False))
        grid = _scale_widths(widths, table_total) if fit else [max(1, int(w)) for w in widths]
    else:
        ncols = max(1, max_span_total)
        grid = _scale_widths([1] * ncols, table_total)

    # 2) tblPr / tblGrid
    twips_sum = sum(grid)
    tbl = OxmlElement("w:tbl")
    tblPr = OxmlElement("w:tblPr")
    tblPr.append(_mk("w:tblW", **{"w:w": twips_sum, "w:type": "dxa"}))
    tblPr.append(_mk("w:jc", **{"w:val": "center"}))
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        borders.append(_mk(f"w:{side}", **{"w:val": "single", "w:sz": "4", "w:space": "0", "w:color": "000000"}))
    tblPr.append(borders)
    tblPr.append(_mk("w:tblLayout", **{"w:type": "fixed"}))
    cm = OxmlElement("w:tblCellMar")
    for name, val in zip(("left", "right", "top", "bottom"), margins):
        cm.append(_mk(f"w:{name}", **{"w:w": int(val), "w:type": "dxa"}))
    tblPr.append(cm)
    tblPr.append(_mk("w:tblLook", **{"w:val": "04A0", "w:firstRow": "1", "w:lastRow": "0",
                                     "w:firstColumn": "1", "w:lastColumn": "0",
                                     "w:noHBand": "0", "w:noVBand": "1"}))
    tbl.append(tblPr)

    tblGrid = OxmlElement("w:tblGrid")
    for w in grid:
        tblGrid.append(_mk("w:gridCol", **{"w:w": int(w)}))
    tbl.append(tblGrid)

    # 3) rows
    for ridx, r in enumerate(rows_raw):
        is_section = isinstance(r, dict) and r.get("kind") == "section"
        row_props = r if isinstance(r, dict) else {}
        is_header = isinstance(r, dict) and r.get("kind") == "header"
        cells_raw = []
        if not is_section:
            cells_raw = r.get("cells", []) if isinstance(r, dict) else (r or [])

        tr = OxmlElement("w:tr")
        trPr = OxmlElement("w:trPr")
        trPr.append(_mk("w:cantSplit"))
        repeat_header = is_header or bool(row_props.get("header"))
        if repeat_header:
            trPr.append(_mk("w:tblHeader"))
        tr.append(trPr)

        if is_section:
            text = _resolve_text(r.get("text", ""), ctx)
            fill = r.get("fill", section_fill)
            bd = bool(r.get("bold", False))
            al = row_props.get("align", "left")
            tc = _make_tc(twips_sum, ncols, fill, text, font, table_pt, bd,
                          _cell_align_enum(al), margins, line_twips=cell_line)
            tr.append(tc)
            tbl.append(tr)
            continue

        # 正規化 cell 清單
        cells = []
        for c in cells_raw:
            if isinstance(c, dict):
                cell = dict(c)
            else:
                cell = {"text": "" if c is None else str(c)}
            cell.setdefault("text", "")
            cell.setdefault("span", 1)
            cells.append(cell)
        if not cells:
            cells = [{"text": "", "span": ncols}]

        used = sum(int(c.get("span", 1)) for c in cells)
        if used < ncols:
            cells[-1]["span"] = int(cells[-1].get("span", 1)) + (ncols - used)
            used = ncols
        if used > ncols:
            raise ValueError(f"表格 {key} 第 {ridx+1} 列跨欄合計 {used} 超過欄數 {ncols}")

        col_cursor = 0
        for ci, cell in enumerate(cells):
            span = int(cell.get("span", 1))
            grid_col = col_cursor
            width = sum(grid[col_cursor:col_cursor + span])
            col_cursor += span
            text = _resolve_text(cell.get("text", ""), ctx)
            if is_header:
                fill = cell.get("fill", row_props.get("fill", header_fill))
                bold = cell.get("bold", True)
                align = cell.get("align", "center")
            else:
                fill = cell.get("fill", row_props.get("fill"))
                bold = cell.get("bold", row_props.get("bold", False))
                if "align" in cell:
                    align = cell["align"]
                elif col_align and grid_col < len(col_align):
                    align = col_align[grid_col]
                else:
                    align = default_align
            indent = None
            if not is_header:
                indent = (cell.get("indent") or cell_indents.get(grid_col)
                          or cell_indents.get(str(grid_col)))
            tc = _make_tc(width, span, fill, text, font, table_pt, bool(bold),
                          _cell_align_enum(align), margins, line_twips=cell_line,
                          indent=indent)
            tr.append(tc)
        tbl.append(tr)
    return tbl


def append_table(doc, tdef, num, settings, ctx):
    """輸出：表題 → 表格 → 資料來源。"""
    caption = tdef.get("caption")
    if caption:
        spaces = int(tdef.get("caption_spaces", settings.get("caption_spaces", 2)))
        cap_txt = _resolve_text(f"表{num}{' ' * spaces}{caption}", ctx)
        add_styled_para(doc, cap_txt, settings, style="caption",
                        bold=tdef.get("caption_bold", settings.get("caption_bold", True)),
                        size_pt=tdef.get("caption_pt", settings.get("caption_pt", 14)),
                        space_before=tdef.get("caption_space_before", 0),
                        space_after=tdef.get("caption_space_after", 0))
    table_total = ctx["table_total_twips"]
    tbl = build_table_element(doc, tdef, settings, ctx, table_total)
    body = doc.element.body
    sectPr = body.find(qn("w:sectPr"))
    if sectPr is not None:
        sectPr.addprevious(tbl)
    else:
        body.append(tbl)

    sources = tdef.get("source")
    if sources:
        if isinstance(sources, str):
            sources = [sources]
        if len(sources) == 1:
            s = sources[0]
            if not s.startswith("資料來源"):
                s = "資料來源：" + s
            add_styled_para(doc, _resolve_text(s, ctx), settings, style="source")
        else:
            for i, s in enumerate(sources, 1):
                s = re.sub(r'^資料來源\s*[：:]\s*', '', str(s))
                s = re.sub(r'^\d+\.\s*', '', s)
                prefix = "資料來源：" if i == 1 else ""
                add_styled_para(doc, _resolve_text(f"{prefix}{i}.{s}", ctx), settings, style="source")


# =====================================================================
# 7. 樣板載入與 context
# =====================================================================

def open_template(template_path):
    doc = Document(template_path)
    body = doc.element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)
    return doc


def _rebuild_footer(part, fmt, settings):
    """改寫頁尾（支援 {PAGE}、{NUMPAGES} 功能變數），格式如「- 1 -」或「第 1 頁，共 8 頁」。"""
    if part is None:
        return
    p = part.paragraphs[0] if part.paragraphs else part.add_paragraph()
    for child in list(p._p):
        p._p.remove(child)
    pPr = OxmlElement("w:pPr")
    pPr.append(_mk("w:spacing", **{"w:before": "0", "w:after": "0", "w:line": "240", "w:lineRule": "auto"}))
    pPr.append(_mk("w:jc", **{"w:val": "center"}))
    p._p.append(pPr)

    font = settings.get("font", "標楷體")
    size_pt = float(settings.get("footer_pt", 9))

    def add_text(txt):
        r = p.add_run(txt)
        _format_run(r, font, size_pt, False)

    def add_field(instr):
        r1 = p.add_run()
        _format_run(r1, font, size_pt, False)
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "begin")
        r1._r.append(fc)
        r2 = p.add_run()
        _format_run(r2, font, size_pt, False)
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = f" {instr} "
        r2._r.append(it)
        r3 = p.add_run()
        _format_run(r3, font, size_pt, False)
        sp = OxmlElement("w:fldChar")
        sp.set(qn("w:fldCharType"), "separate")
        r3._r.append(sp)
        add_text("1")
        r5 = p.add_run()
        _format_run(r5, font, size_pt, False)
        ec = OxmlElement("w:fldChar")
        ec.set(qn("w:fldCharType"), "end")
        r5._r.append(ec)

    for tok in re.split(r'(\{PAGE\}|\{NUMPAGES\})', str(fmt)):
        if not tok:
            continue
        if tok == "{PAGE}":
            add_field("PAGE")
        elif tok == "{NUMPAGES}":
            add_field("NUMPAGES")
        else:
            add_text(tok)


def apply_page_setup(doc, settings):
    """套用頁面邊距、頁首頁尾距離及頁尾格式。"""
    m = settings.get("page_margins") or {}
    for sec in doc.sections:
        try:
            if m.get("top") is not None:
                sec.top_margin = Twips(int(m["top"]))
            if m.get("bottom") is not None:
                sec.bottom_margin = Twips(int(m["bottom"]))
            if m.get("left") is not None:
                sec.left_margin = Twips(int(m["left"]))
            if m.get("right") is not None:
                sec.right_margin = Twips(int(m["right"]))
            if m.get("header") is not None:
                sec.header_distance = Twips(int(m["header"]))
            if m.get("footer") is not None:
                sec.footer_distance = Twips(int(m["footer"]))
        except Exception:
            pass
    fmt = settings.get("footer_format")
    if fmt:
        for sec in doc.sections:
            parts = [sec.footer]
            try:
                if sec.different_first_page_header_footer:
                    parts.append(sec.first_page_footer)
            except Exception:
                pass
            try:
                if doc.settings.odd_and_even_pages_header_footer:
                    parts.append(sec.even_page_footer)
            except Exception:
                pass
            for part in parts:
                try:
                    _rebuild_footer(part, fmt, settings)
                except Exception:
                    pass


def content_width_twips(doc, settings):
    val = settings.get("table_total_twips", "auto")
    if isinstance(val, (int, float)) and val > 0:
        return int(val)
    sec = doc.sections[0]
    try:
        emu = sec.page_width - sec.left_margin - sec.right_margin
        return int(round(emu / 635.0))
    except Exception:
        return 9072


def make_ctx(doc, settings, registry):
    return {
        "settings": settings,
        "registry": registry,
        "table_total_twips": content_width_twips(doc, settings),
    }


# =====================================================================
# 8. 設定檔模式
# =====================================================================

def load_config(path):
    ext = os.path.splitext(path)[1].lower()
    with open(path, "r", encoding="utf-8-sig") as f:
        if ext in (".yaml", ".yml"):
            if not HAS_YAML:
                raise RuntimeError("讀取 YAML 需安裝 PyYAML；請改用 JSON")
            return yaml.safe_load(f)
        return json.load(f)


def validate_config(cfg):
    if not isinstance(cfg, dict):
        raise ValueError("設定檔根層需為物件")
    if not cfg.get("sections"):
        raise ValueError("設定檔缺少 sections")
    tables = cfg.get("tables") or {}
    keys = set()
    for sec in cfg["sections"]:
        for b in sec.get("blocks", []) or []:
            if b.get("type") == "table":
                key = b.get("key")
                if not key:
                    raise ValueError(f"table block 缺少 key（章節：{sec.get('heading')}）")
                if key not in tables:
                    raise ValueError(f"table block 引用了不存在的 key：{key}")
                if key in keys:
                    raise ValueError(f"table key 重複引用：{key}")
                keys.add(key)


def assign_config_tables(cfg, registry):
    tables = cfg.get("tables") or {}
    for sec in cfg.get("sections", []) or []:
        for b in sec.get("blocks", []) or []:
            if b.get("type") == "table":
                key = b["key"]
                tdef = tables[key]
                tdef["_key"] = key
                registry.assign(key, tdef)


def render_title(doc, title_lines, settings):
    for line in title_lines:
        if str(line).strip():
            add_styled_para(doc, apply_paren_style(str(line), settings.get("paren_style", "half")),
                            settings, style="title")


def render_finding(doc, block, idx, settings, ctx):
    title = str(block.get("title", "")).strip()
    add_styled_para(doc, _resolve_text(f"{idx}.{title}", ctx), settings, style="finding_title")
    laws = block.get("laws", block.get("law"))
    if isinstance(laws, str):
        laws = [laws]
    if laws:
        parts = [str(x).strip() for x in laws if str(x).strip()]
        parts = [p.rstrip("；") for p in parts]
        law_text = "；".join(parts)
        add_styled_para(doc, _resolve_text(law_text, ctx), settings, style="finding_body")
    fact = str(block.get("fact", "") or "").strip()
    notice = str(block.get("notice", "") or "").strip()
    if fact or notice:
        text = fact
        if notice:
            if text and not text.endswith(("。", "！", "？")):
                text += "。"
            text = text + notice if text else notice
        add_styled_para(doc, _resolve_text(text, ctx), settings, style="finding_body")


def build_from_config(doc, cfg, settings):
    registry = TableRegistry()
    assign_config_tables(cfg, registry)
    ctx = make_ctx(doc, settings, registry)

    title_lines = cfg.get("title_lines")
    if not title_lines:
        t = cfg.get("title") or "調查報告"
        title_lines = [x.strip() for x in str(t).split("\n") if x.strip()]
    render_title(doc, title_lines, settings)

    finding_counter = 0
    for sec in cfg.get("sections", []):
        heading = sec.get("heading", "")
        if heading:
            add_h1(doc, heading, settings, ctx)
        for block in sec.get("blocks", []) or []:
            btype = block.get("type") or ("para" if "text" in block else "")
            if btype in ("para", "plain", "bullet", "subhead", "summary"):
                text = _resolve_text(block.get("text", ""), ctx)
                add_styled_para(doc, text, settings, style=btype,
                                bold=block.get("bold"), align=block.get("align"),
                                size_pt=block.get("size_pt"),
                                space_before=block.get("space_before", 0),
                                space_after=block.get("space_after", 0))
            elif btype == "finding":
                finding_counter += 1
                if block.get("number") is not None:
                    finding_counter = int(block["number"])
                render_finding(doc, block, finding_counter, settings, ctx)
            elif btype == "table":
                key = block["key"]
                tdef = cfg["tables"][key]
                num = registry.number_of(key)
                append_table(doc, tdef, num, settings, ctx)
            elif btype == "source":
                add_styled_para(doc, _resolve_text(block.get("text", ""), ctx), settings, style="source")
            elif btype == "blank":
                add_styled_para(doc, "", settings, style="blank")
            elif btype == "title":
                add_styled_para(doc, _resolve_text(block.get("text", ""), ctx), settings, style="title")
            else:
                raise ValueError(f"未知的 block type：{btype}（{block}）")
    return ctx


# =====================================================================
# 9. 舊版萃取模式（後備）
# =====================================================================

def build_from_legacy(doc, plan, wp_list, settings):
    registry = TableRegistry()
    ctx = make_ctx(doc, settings, registry)
    render_title(doc, [plan.get("title") or "調查報告"], settings)

    # 壹、查核緣起
    add_h1(doc, "壹、查核緣起", settings, ctx)
    for p in plan["sections"].get("查核緣起", []):
        txt = p.get("text", "").strip()
        if txt:
            add_styled_para(doc, _resolve_text(txt, ctx), settings, style="body")

    # 貳、查核依據
    add_h1(doc, "貳、查核依據", settings, ctx)
    basis = [p["text"] for p in plan["sections"].get("查核依據", [])
             if "號函辦理" in p.get("text", "")]
    if not basis:
        basis = [p["text"] for p in plan["sections"].get("查核依據", [])]
    for txt in basis[:3]:
        if txt.strip():
            add_styled_para(doc, _resolve_text(txt.strip(), ctx), settings, style="body")

    # 參、查核範圍及方法
    add_h1(doc, "參、查核範圍及方法", settings, ctx)
    scope_texts = [p["text"] for p in plan.get("scope_items", [])]
    if not scope_texts:
        scope_texts = [p["text"] for p in plan["sections"].get("查核範圍", [])]
    add_numbered_bullets(doc, scope_texts, settings, ctx)

    # 肆、查核限制
    add_h1(doc, "肆、查核限制", settings, ctx)
    add_styled_para(doc, apply_paren_style(settings.get("restriction_text", ""), settings.get("paren_style", "half")),
                    settings, style="body")

    # 伍、查核重點
    add_h1(doc, "伍、查核重點", settings, ctx)
    focus = []
    for p in plan["sections"].get("查核重點", []):
        t = p.get("text", "").strip()
        focus.append(t)
        if "其他相關調查事項" in t:
            break
    add_numbered_bullets(doc, focus, settings, ctx)

    # 陸、查核事實
    add_h1(doc, "陸、查核事實", settings, ctx)
    seen = set()
    inserted_tables = set()
    for wp in wp_list:
        for pdata in wp["sections"].get("查核事實概述", []):
            t = pdata["text"].strip()
            if t and t not in seen and not is_skip_para(t) and not is_table_caption(t):
                seen.add(t)
                add_styled_para(doc, _resolve_text(t, ctx), settings, style="body")
    for wp in wp_list:
        for sname in wp["sections"]:
            if sname in WP_META_SECTIONS or sname == "前言":
                continue
            for pdata in wp["sections"].get(sname, []):
                t = pdata["text"].strip()
                if not t or t in seen or is_skip_para(t) or is_table_caption(t):
                    continue
                seen.add(t)
                add_styled_para(doc, _resolve_text(t, ctx), settings, style="body")
    for wp in wp_list:
        for tbl in wp["tables"]:
            fp = tuple(tuple(c[:20] for c in row) for row in tbl["rows"][:5])
            if fp in inserted_tables:
                continue
            inserted_tables.add(fp)
            cap = tbl.get("caption_before", "") or ""
            num = registry.assign(f"legacy_{len(inserted_tables)}", {"caption": None})
            tdef = {
                "caption": re.sub(r'^表\s*\d+\s*', '', cap).strip() if cap else None,
                "rows": [[c for c in row] for row in tbl["rows"]],
                "source": tbl.get("caption_after", "") or None,
            }
            append_table(doc, tdef, num, settings, ctx)

    # 柒、查核意見（萃取注意事項／建議處理意見）
    add_h1(doc, "柒、查核意見", settings, ctx)
    add_styled_para(doc, "查明處理事項", settings, style="subhead")
    for wp in wp_list:
        township = wp.get("township", "")
        content = []
        for sec in ("注意事項", "建議處理意見"):
            for pdata in wp["sections"].get(sec, []):
                t = pdata["text"].strip()
                if not t or t in ("注意事項", "建議處理意見", "查核事實概述"):
                    continue
                if re.match(r'^(表|圖)\s*\d', t):
                    continue
                if re.search(r'資料來源|自行整理|單位[：:]', t):
                    continue
                content.append(t)
        if township:
            add_styled_para(doc, apply_paren_style(township, settings.get("paren_style", "half")),
                            settings, style="subhead")
        for i, t in enumerate(content, 1):
            if i == 1:
                add_styled_para(doc, _resolve_text(f"{i}.{t}", ctx), settings, style="finding_title")
            else:
                add_styled_para(doc, _resolve_text(t, ctx), settings, style="finding_body")

    # 玖、附錄
    add_h1(doc, "玖、附錄", settings, ctx)
    add_numbered_bullets(doc, settings.get("appendix", DEFAULT_SETTINGS["appendix"]), settings, ctx)
    return ctx


# =====================================================================
# 10. 清稿 normalize
# =====================================================================

def normalize_document(doc, settings, strip_marks=None, remove_drawings=True):
    font = settings.get("font", "標楷體")
    if strip_marks is None:
        strip_marks = settings.get("strip_marks", True)
    body = doc.element.body

    if remove_drawings:
        alt_ns = "{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent"
        for tag in ("w:drawing", "w:pict", "w:object", "w:txbxContent", alt_ns):
            tagname = tag if tag.startswith("{") else qn(tag)
            for el in list(body.iter(tagname)):
                parent = el.getparent()
                if parent is not None:
                    parent.remove(el)

    def _norm_rpr(rPr):
        _set_rfonts(rPr, font)
        if strip_marks:
            for tag in ("w:color", "w:highlight", "w:shd"):
                el = rPr.find(qn(tag))
                if el is not None:
                    rPr.remove(el)

    containers = [body]
    # header / footer
    try:
        for sec in doc.sections:
            for part in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer):
                try:
                    if part is not None and not part.is_linked_to_previous:
                        containers.append(part._element)
                except Exception:
                    pass
    except Exception:
        pass

    for root in containers:
        for r in root.iter(qn("w:r")):
            rPr = r.find(qn("w:rPr"))
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                r.insert(0, rPr)
            _norm_rpr(rPr)


# =====================================================================
# 11. QA lint
# =====================================================================

def _iter_all_paragraphs(doc):
    seen_p = set()
    out = []
    for i, p in enumerate(doc.paragraphs):
        out.append((f"P{i}", p))
        seen_p.add(id(p._p))
    for ti, t in enumerate(doc.tables, 1):
        for ri, row in enumerate(t.rows):
            for ci, cell in enumerate(row.cells):
                for p in cell.paragraphs:
                    if id(p._p) in seen_p:
                        continue
                    seen_p.add(id(p._p))
                    out.append((f"T{ti}R{ri}C{ci}", p))
    return out


def lint_document(path, settings):
    issues = []

    def add(sev, code, msg, loc=""):
        issues.append({"sev": sev, "code": code, "msg": msg, "loc": loc})

    d = Document(path)
    font = settings.get("font", "標楷體")

    # ---- 表號與引用 ----
    caps = []
    for i, p in enumerate(d.paragraphs):
        t = p.text.strip()
        if p.alignment == WD_ALIGN_PARAGRAPH.CENTER:
            m = re.match(r'^表[ \u3000]*(\d+(?:-\d+)?)([ \u3000]*)', t)
            if m:
                caps.append((m.group(1), i, t[:50], len(m.group(2))))
    nums = [c[0] for c in caps]
    cap_spaces = sorted({c[3] for c in caps})
    if len(cap_spaces) > 1:
        detail = "、".join(f"表{c[0]}{'空白' if c[3] else '無空白'}x{c[3]}" for c in caps)
        add("warning", "表題空格", f"表題編號與標題間之空白數不一致：{detail}")
    for n in sorted(set(nums), key=lambda x: (x.split("-")[0], x)):
        cnt = nums.count(n)
        if cnt > 1:
            add("error", "表號重複", f"表{n} 出現 {cnt} 次：" + "；".join(f"P{c[1]}" for c in caps if c[0] == n), f"P{[c[1] for c in caps if c[0]==n][0]}")
    top_order = []
    for n in nums:
        base = int(n.split("-")[0])
        if not top_order or top_order[-1] != base:
            top_order.append(base)
    if top_order:
        mx = max(top_order)
        missing = [str(x) for x in range(1, mx + 1) if x not in top_order]
        if missing:
            add("error", "表號跳號", f"缺少表號：表{', 表'.join(missing)}（現有順序：{top_order}）")
        if top_order != sorted(top_order):
            add("error", "表號順序", f"表號未依出現順序連號：{top_order}")

    known = set(nums)
    para_items = _iter_all_paragraphs(d)
    for loc, p in para_items:
        t = p.text.strip()
        if not t:
            continue
        tt = re.sub(r'^表\s*\d+(?:-\d+)?\s*', '', t, count=1) if loc.startswith("P") else t
        references = list(re.finditer(r'(?<!附)表[ \u3000]*(\d+(?:-\d+)?)', tt))
        for m in references:
            n = m.group(1)
            if known and n not in known:
                add("warning", "表號引用", f"引用表{n}不存在（現有：{', '.join(nums)}）",
                    f"{loc}: …{tt[max(0, m.start()-12):m.start()+16]}…")
        if "{{" in t:
            add("error", "未解析placeholder", f"文字含未解析placeholder：{t[:40]}", loc)

    # ---- 字型／標記 ----
    bad_fonts = {}
    red = []
    hl = []
    for loc, p in para_items:
        for r in p.runs:
            if not r.text:
                continue
            rPr = r._r.rPr
            rf = rPr.find(qn("w:rFonts")) if rPr is not None else None
            if rf is not None:
                vals = {a: rf.get(qn(a)) for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs") if rf.get(qn(a))}
                wrong = sorted(set(v for v in vals.values() if v != font))
                if wrong:
                    bad_fonts.setdefault(loc, set()).update(wrong)
            col = r.font.color
            if col is not None and col.type is not None:
                try:
                    rgb = str(col.rgb)
                except Exception:
                    rgb = None
                if rgb and rgb.upper() not in ("000000",):
                    red.append((loc, r.text[:18], rgb))
            if r.font.highlight_color is not None:
                hl.append((loc, r.text[:18], str(r.font.highlight_color)))
    if bad_fonts:
        locs = list(bad_fonts.keys())[:8]
        fonts = sorted({x for s in bad_fonts.values() for x in s})
        add("warning", "字型混雜", f"{len(bad_fonts)} 個段落含非{font}字型（{', '.join(fonts)}）：{', '.join(locs)}")
    if red:
        sample = "、".join(f"{a}「{b}」{c}" for a, b, c in red[:3])
        add("warning", "殘留非黑字", f"{len(red)} 個 run 為非黑色（例：{sample}）")
    if hl:
        add("warning", "殘留醒目提示", f"{len(hl)} 個 run 有醒目提示（例：{hl[0][0]}「{hl[0][1]}」）")

    # ---- 繪圖／圖形 ----
    drawings = []
    for tag in ("w:drawing", "w:pict"):
        for el in d.element.body.iter(qn(tag)):
            name = ""
            for sub in el.iter():
                if sub.get("name"):
                    name = sub.get("name")
                    break
            drawings.append(name or tag)
    if drawings:
        add("warning", "殘留繪圖/圖形", f"{len(drawings)} 個圖形物件：{', '.join(drawings[:5])}")

    # ---- 錯字詞與法規簡稱 ----
    typos = settings.get("typos") or DEFAULT_SETTINGS["typos"]
    for term in typos:
        if not term:
            continue
        for loc, p in para_items:
            t = p.text
            if term in t:
                idx = t.find(term)
                add("warning", "疑似錯字/用語", f"「{term}」：…{t[max(0, idx-8):idx+len(term)+8]}…", loc)
    for i, p in enumerate(d.paragraphs):
        for m in re.finditer(r'(辦法|規則)[^。；]{0,120}?同法第', p.text):
            add("warning", "法規簡稱", f"「…{m.group(0)[-34:]}」：辦法／規則應作「同辦法」或「同規則」", f"P{i}")

    # ---- 附件頁碼 ----
    total_pages = settings.get("attachment_pages_total")
    if total_pages:
        for loc, p in para_items:
            for m in re.finditer(r'\[附件P(\d+)(?:-(\d+))?\]', p.text):
                mx = int(m.group(2) or m.group(1))
                if mx > int(total_pages):
                    add("warning", "附件頁碼", f"{m.group(0)} 超出附件總頁數 {total_pages}", loc)

    # ---- 括號未閉合 ----
    for loc, p in para_items:
        t = p.text
        if not t:
            continue
        if t.count("「") != t.count("」"):
            add("warning", "引號未成對", f"「」數量不一致：{t[:36]}…", loc)
        if t.count("（") != t.count("）"):
            add("warning", "全形括號未成對", f"（）數量不一致：{t[:36]}…", loc)
        if t.count("(") != t.count(")"):
            add("warning", "半形括號未成對", f"() 數量不一致：{t[:36]}…", loc)

    # ---- 表格細欄 ----
    for ti, t in enumerate(d.tables, 1):
        grid = t._tbl.tblGrid
        if grid is None:
            continue
        ws = [int(gc.get(qn("w:w"))) for gc in grid.findall(qn("w:gridCol")) if gc.get(qn("w:w"))]
        slivers = [w for w in ws if w < 300]
        if slivers:
            add("warning", "表格細欄", f"第 {ti} 個表格之格線含過細欄寬 {slivers}（全部：{ws}）", f"T{ti}")

    # ---- 表1（查核缺失彙整）體例 ----
    for ti, t in enumerate(d.tables, 1):
        if not t.rows:
            continue
        hdr = [c.text.strip() for c in t.rows[0].cells]
        if "擬議處理意見" in hdr:
            if len([h for h in hdr if h]) != 3:
                add("warning", "表1體例", f"表1應為 3 欄，目前表頭 {hdr}", f"T{ti}")
            col = hdr.index("擬議處理意見")
            for ri, row in enumerate(t.rows[1:], 1):
                try:
                    val = row.cells[col].text.strip()
                except Exception:
                    continue
                if val and val != "無" and not re.search(r'已列入柒、查核意見.{0,4}查明處理事項\d', val):
                    add("warning", "表1體例", f"第 {ri} 列擬議處理意見「{val[:34]}」未依「已列入柒、查核意見，查明處理事項N。」格式", f"T{ti}R{ri}")

    # ---- 句末標點 ----
    for i, p in enumerate(d.paragraphs):
        t = p.text.strip()
        if len(t) < 15:
            continue
        if re.match(r'^(壹|貳|參|肆|伍|陸|柒|捌|玖)、', t):
            continue
        if re.match(r'^(表|圖)\s*\d', t) or t.startswith("資料來源"):
            continue
        if re.match(r'^\d+[.．]', t):
            continue
        if t[-1] not in "。！？」）)]：:;；" and not t.endswith("」"):
            if re.match(r'^(依|為瞭解|經本室|考量|本室|依據)', t) or len(t) >= 30:
                add("warning", "句末標點", f"句末缺標點：…{t[-18:]}", f"P{i}")

    # ---- 括號體例（引文「」內不計） ----
    pstyle = settings.get("paren_style", "half")
    def _count_outside(text, target):
        depth = 0
        cnt = 0
        for ch in text:
            if ch in "「『":
                depth += 1
            elif ch in "」』":
                depth = max(0, depth - 1)
            elif depth == 0 and ch == target:
                cnt += 1
        return cnt
    if pstyle in ("half", "full"):
        bad_locs = []
        bad_cnt = 0
        target = "（" if pstyle == "half" else "("
        for loc, p in para_items:
            c = _count_outside(p.text, target)
            if c:
                bad_cnt += c
                bad_locs.append(loc)
        if bad_cnt:
            expect = "半形" if pstyle == "half" else "全形"
            add("warning", "括號體例",
                f"敘述層有 {bad_cnt} 個非{expect}左括號（預期 {pstyle}；引文內不計）：{', '.join(bad_locs[:8])}")

    # ---- 資訊統計 ----
    half = sum(len(re.findall(r'\([^()]{1,24}\)', p.text)) for _, p in para_items)
    full = sum(len(re.findall(r'（[^（）]{1,30}）', p.text)) for _, p in para_items)
    stats = {
        "paragraphs": len(d.paragraphs),
        "tables": len(d.tables),
        "captions": nums,
        "half_paren_groups": half,
        "full_paren_groups": full,
    }
    return issues, stats


def write_lint_report(issues, stats, output_path, report_path):
    errs = [x for x in issues if x["sev"] == "error"]
    warns = [x for x in issues if x["sev"] == "warning"]
    lines = [
        "# 調查報告出稿前檢核報告",
        "",
        f"- 產出檔案：`{os.path.abspath(output_path)}`",
        f"- 段落數：{stats.get('paragraphs')}；表格數：{stats.get('tables')}",
        f"- 表號：{', '.join(stats.get('captions', [])) or '（無）'}",
        f"- 括號統計：敘述半形 {stats.get('half_paren_groups')} 組、全形 {stats.get('full_paren_groups')} 組",
        f"- 檢核結果：{'通過（0 項）' if not issues else f'{len(errs)} 項錯誤、{len(warns)} 項提醒'}",
        "",
    ]
    if not issues:
        lines.append("未發現待確認事項。")
    for label, group in (("錯誤（須修正）", errs), ("提醒（建議確認）", warns)):
        if not group:
            continue
        lines.append(f"## {label}（{len(group)}）")
        lines.append("")
        lines.append("| # | 類別 | 說明 | 位置 |")
        lines.append("|---|---|---|---|")
        for i, x in enumerate(group, 1):
            msg = str(x["msg"]).replace("|", "\\|")
            loc = str(x.get("loc", "")).replace("|", "\\|")
            lines.append(f"| {i} | {x['code']} | {msg} | {loc} |")
        lines.append("")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# =====================================================================
# 12. 骨架 markdown
# =====================================================================

def _table_shape(tdef):
    nrows = len(tdef.get("rows", []))
    return f"{nrows} 列"


def skeleton_from_config(cfg, settings):
    registry = TableRegistry()
    # 複製設定，避免污染正式 build 的 tdef
    import copy
    cfg2 = copy.deepcopy(cfg)
    assign_config_tables(cfg2, registry)
    lines = ["# 調查報告章節骨架（供確認）", ""]
    titles = cfg.get("title_lines") or [str(cfg.get("title", "調查報告"))]
    for t in titles:
        lines.append(f"**{t}**")
    lines.append("")
    fc = 0
    for sec in cfg.get("sections", []):
        if sec.get("heading"):
            lines.append(f"## {sec['heading']}")
        for b in sec.get("blocks", []) or []:
            bt = b.get("type") or ("para" if "text" in b else "")
            if bt in ("para", "plain", "bullet", "subhead", "summary"):
                preview = str(b.get("text", "")).replace("\n", " ")
                lines.append(f"- [{bt}] {preview[:70]}{'…' if len(preview) > 70 else ''}")
            elif bt == "finding":
                fc += 1
                laws = b.get("laws", b.get("law")) or []
                if isinstance(laws, str):
                    laws = [laws]
                fact = str(b.get("fact", ""))
                notice = str(b.get("notice", ""))
                lines.append(f"### {fc}.{b.get('title', '')}")
                lines.append(f"  - 法規引文：{len(laws)} 條（共 {sum(len(str(x)) for x in laws)} 字）")
                lines.append(f"  - 事實：{fact[:60]}{'…' if len(fact) > 60 else ''}")
                lines.append(f"  - 擬通知：{'有' if notice else '（無）'} {notice[:40]}")
            elif bt == "table":
                key = b["key"]
                tdef = cfg.get("tables", {}).get(key, {})
                num = registry.number_of(key)
                lines.append(f"- [table:{key}] 表{num} {tdef.get('caption', '')}（{_table_shape(tdef)}）")
            elif bt == "source":
                lines.append(f"- [source] {str(b.get('text', ''))[:60]}")
            elif bt == "blank":
                lines.append("- [blank]")
            elif bt == "title":
                lines.append(f"- [title] {b.get('text', '')}")
    lines.append("")
    lines.append("---")
    lines.append("確認骨架後，再以 `--config <設定檔> --output <docx> --qa` 產出正式稿件。")
    return "\n".join(lines)


def skeleton_from_legacy(plan, wp_list):
    lines = ["# 調查報告章節骨架（舊版萃取模式）", ""]
    lines.append(f"**{plan.get('title', '調查報告')}**")
    lines.append("")
    for sec in ("查核緣起", "查核依據", "查核範圍", "查核重點"):
        items = plan["sections"].get(sec, [])
        lines.append(f"## {sec}（{len(items)} 段）")
        for p in items[:4]:
            t = p.get("text", "")
            lines.append(f"- {t[:60]}{'…' if len(t) > 60 else ''}")
        lines.append("")
    for wp in wp_list:
        lines.append(f"## 工作底稿（{wp['index']}） {wp.get('township', '')}")
        for sec, items in wp["sections"].items():
            if items:
                lines.append(f"- {sec}：{len(items)} 段")
        lines.append(f"- 表格：{len(wp['tables'])} 個")
        lines.append("")
    lines.append("---")
    lines.append("舊版萃取模式僅供無設定檔時之快速初稿；正式稿件請改用設定檔模式。")
    return "\n".join(lines)


# =====================================================================
# 13. main
# =====================================================================

def parse_args(argv=None):
    p = argparse.ArgumentParser(description="調查報告彙整工具 v2")
    p.add_argument("--config", help="報告設定檔（.json / .yaml / .yml）")
    p.add_argument("--plan", help="調查計畫檔案（舊版後備模式）")
    p.add_argument("--workpapers", action="append", help="工作底稿檔案（可重複，舊版後備模式）")
    p.add_argument("--template", default=None, help="樣板檔路徑（預設 skill/template/調查報告.docx）")
    p.add_argument("--output", default=None, help="輸出 DOCX 路徑")
    p.add_argument("--skeleton", default=None, help="輸出章節骨架 markdown 路徑")
    p.add_argument("--qa", action="store_true", help="產出檢核報告（<輸出檔名>_檢核報告.md）")
    p.add_argument("--lint-report", default=None, help="指定檢核報告 md 路徑")
    p.add_argument("--no-clean", action="store_true", help="不做 normalize 清稿（保留紅色字／醒目提示等）")
    p.add_argument("--attachments", action="append", default=[], help="（選用）附件 PDF 路徑，用於頁碼檢核")
    return p.parse_args(argv)


def _default_template():
    skill_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(skill_dir, "template", "調查報告.docx")


def main(argv=None):
    args = parse_args(argv)
    settings = dict(DEFAULT_SETTINGS)

    if not args.config and not args.plan:
        print("ERR: 請提供 --config 或 --plan/--workpapers")
        sys.exit(1)

    template = args.template or _default_template()
    if not os.path.exists(template):
        print(f"ERR: 找不到樣板 {template}")
        sys.exit(1)

    if args.config:
        try:
            cfg = load_config(args.config)
            validate_config(cfg)
        except Exception as e:
            print(f"ERR: 讀取設定檔失敗：{e}")
            sys.exit(1)
        settings.update(cfg.get("settings") or {})

        if args.attachments:
            try:
                import fitz
                total = 0
                for ap in args.attachments:
                    total += len(fitz.open(ap))
                if total:
                    settings["attachment_pages_total"] = total
            except Exception as e:
                print(f"  [!] 無法讀取附件頁數：{e}")

        if args.skeleton:
            sk = skeleton_from_config(cfg, settings)
            with open(args.skeleton, "w", encoding="utf-8") as f:
                f.write(sk)
            print(f"骨架 markdown 已輸出：{args.skeleton}")
            if not args.output:
                return

        output = args.output or os.path.join(os.getcwd(), "調查報告_彙整完成.docx")
        doc = open_template(template)
        try:
            build_from_config(doc, cfg, settings)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"ERR: 產出失敗：{e}")
            sys.exit(1)

    else:
        # 舊版後備模式
        if not os.path.exists(args.plan):
            print(f"ERR: 找不到調查計畫 {args.plan}")
            sys.exit(1)
        try:
            raw_plan = read_doc(args.plan)
            plan = analyze_plan(raw_plan)
        except Exception as e:
            print(f"ERR: 讀取調查計畫失敗：{e}")
            sys.exit(1)
        wp_list = []
        for wp_path in (args.workpapers or []):
            if not os.path.exists(wp_path):
                print(f"  [!] 找不到工作底稿：{wp_path}")
                continue
            try:
                raw = read_doc(wp_path)
                wp_list.append(analyze_workpaper(raw, len(wp_list) + 1,
                                                 settings.get("legacy_wp_headings")))
            except Exception as e:
                print(f"  [!] 讀取工作底稿失敗：{wp_path}：{e}")

        if args.skeleton:
            with open(args.skeleton, "w", encoding="utf-8") as f:
                f.write(skeleton_from_legacy(plan, wp_list))
            print(f"骨架 markdown 已輸出：{args.skeleton}")
            if not args.output:
                return

        output = args.output or os.path.join(os.getcwd(), "調查報告_彙整完成.docx")
        doc = open_template(template)
        build_from_legacy(doc, plan, wp_list, settings)

    apply_page_setup(doc, settings)
    if not args.no_clean:
        normalize_document(doc, settings)

    out_dir = os.path.dirname(os.path.abspath(output))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    doc.save(output)
    print(f"報告已成功產出：{os.path.abspath(output)}")

    # QA lint
    try:
        issues, stats = lint_document(output, settings)
        errs = [x for x in issues if x["sev"] == "error"]
        warns = [x for x in issues if x["sev"] == "warning"]
        print(f"QA 檢核：{len(errs)} 項錯誤、{len(warns)} 項提醒（段落 {stats['paragraphs']}、表格 {stats['tables']}、表號 {', '.join(stats['captions']) or '無'}）")
        for x in issues[:15]:
            print(f"  - [{x['sev']}] {x['code']}｜{x['msg']} {('｜' + x['loc']) if x.get('loc') else ''}")
        if len(issues) > 15:
            print(f"  …其餘 {len(issues) - 15} 項詳見檢核報告")
        if args.lint_report or args.qa:
            rpt = args.lint_report or (os.path.splitext(output)[0] + "_檢核報告.md")
            write_lint_report(issues, stats, output, rpt)
            print(f"檢核報告：{os.path.abspath(rpt)}")
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"  [!] QA 檢核失敗：{e}")


if __name__ == "__main__":
    main()
