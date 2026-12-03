#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
AMOS APN 8 Log Analyzer & DWH Specification Generator (v4.0)
Single Unified HTML Report & Interactive Archify Architecture Engine
Focused on 3 Core Questions:
1. Bảng gốc (Anchor / Core Fact) mà giao diện đang gọi là bảng nào?
2. Để lấy được dữ liệu, AMOS liên kết các bảng theo đường nào (Join Lineage)?
3. Bẫy dữ liệu nào sẽ khiến câu SQL tự viết bị sai lệch (Data Gotchas)?
=============================================================================
"""

import os
import sys
import re
import json
import sqlite3
import argparse
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Set
from collections import defaultdict, deque

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

# -----------------------------------------------------------------------------
# Paths & Defaults
# -----------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
CATALOG_PATH = SKILL_DIR / "references" / "catalog.json"
AMOS_SCHEMA_DB = SKILL_DIR / "resources" / "amos_schema.db"
DEFAULT_FONT_PATH = "C:/Windows/Fonts/arial.ttf"

# Semantic Layer Colors
COLOR_FACT = "#1E3A8A"        # Dark Blue - Core Fact / Anchor
COLOR_DIM = "#0F766E"         # Teal - Dimension / Master
COLOR_BRIDGE = "#B45309"      # Amber - Bridge / 1:N Child (Pre-aggregated)
COLOR_EXT = "#4338CA"         # Indigo - Header Extension (1:1)
COLOR_BG = "#F8FAFC"          # Slate 50
COLOR_CARD_BG = "#FFFFFF"     # White
COLOR_TEXT = "#0F172A"        # Slate 900
COLOR_TEXT_MUTED = "#64748B"  # Slate 500
COLOR_LINE = "#94A3B8"        # Slate 400

# Common Noise / Infrastructure Tables to filter out
SYSTEM_NOISE_TABLES = {
    "amos_dummy", "generic_meta_data", "generic_meta_key",
    "form_config", "form_element_properties", "form_validation_rules",
    "user_access", "user_setting", "hardware_workplace",
    "xml_rule", "xml_rule_set_elt", "ws_text_wildcard_history",
    "org_approval", "org_auth_config", "org_user_config", "sign",
    "sw_change", "document_version", "wo_measurement_def", "workstep_overlay",
    "workstep_revision", "workstep_shopcard_link", "panel_code_link",
    "sp_user_availability", "sp_shift_assign", "ewi_counter", "ewi_config", "wo_header_overlay"
}

# -----------------------------------------------------------------------------
# 1. Human-Friendly Field Translator (Known AMOS column meanings)
# -----------------------------------------------------------------------------
FIELD_DICTIONARY = {
    # Work Template & Engineering
    "wtno_i": {"name": "Mã Quản Lý Mẫu (WT ID)", "meaning": "Định danh duy nhất nội bộ của Mẫu công việc kỹ thuật (Work Template)."},
    "parent_wtno_i": {"name": "Mã Mẫu Cha (Parent WT ID)", "meaning": "Mã định danh của mẫu kỹ thuật cha cấp trên trong cây phân cấp."},
    "template_number": {"name": "Mã Số Mẫu Công Việc", "meaning": "Số hiệu định danh nghiệp vụ của mẫu công tác / thẻ bảo dưỡng."},
    "template_title": {"name": "Tiêu Đề Mẫu Công Việc", "meaning": "Tên hoặc nội dung tóm tắt của mẫu công việc kỹ thuật."},
    "template_type": {"name": "Phân Loại Mẫu Kỹ Thuật", "meaning": "Loại mẫu công tác: U, C, J, S, CM,..."},
    "template_revisionno_i": {"name": "Mã Phiên Bản Mẫu", "meaning": "Định danh duy nhất của phiên bản (Revision) mẫu công việc."},
    "revision": {"name": "Số Thứ Tự Phiên Bản", "meaning": "Số hiệu phiên bản ban hành (Revision Number)."},
    "revision_number": {"name": "Số Hiệu Phiên Bản", "meaning": "Số phiên bản hiệu chỉnh của tài liệu / mẫu."},
    "revision_status": {"name": "Trạng Thái Phiên Bản", "meaning": "Trạng thái revision (0: Draft, 1: Released/Active, 2: Obsolete)."},
    "revision_date": {"name": "Ngày Hiệu Lực Phiên Bản", "meaning": "Ngày phiên bản mẫu bắt đầu có hiệu lực áp dụng."},
    "locked": {"name": "Cờ Khóa Phiên Bản", "meaning": "Đánh dấu bản ghi / revision đã khóa chống chỉnh sửa."},
    "collection_behaviour": {"name": "Cơ Chế Gom Nhóm", "meaning": "Quy tắc tập hợp tác vụ trong bảo dưỡng."},
    "auto_activation_date": {"name": "Ngày Tự Động Kích Hoạt", "meaning": "Ngày hệ thống tự động kích hoạt phiên bản mới."},

    # Workorder & Defect Core
    "event_perfno_i": {"name": "Mã Quản Lý Lệnh / Thẻ (Event ID)", "meaning": "Định danh duy nhất nội bộ (>0: Lệnh thực tế, <0: Thẻ mẫu Template)."},
    "workorderno_display": {"name": "Số Lệnh Workorder", "meaning": "Số hiệu lệnh công tác hiển thị trên màn hình AMOS."},
    "shopcard_number": {"name": "Số Thẻ Công Việc (Shopcard)", "meaning": "Số hiệu thẻ công việc kỹ thuật."},
    "shopcard_title": {"name": "Tiêu Đề Thẻ Công Việc", "meaning": "Nội dung tóm tắt tiêu đề thẻ công tác bảo dưỡng."},
    "ac_registr": {"name": "Số Hiệu Tàu Bay (Đăng Ký)", "meaning": "Số đăng ký của tàu bay (VN-A321, A350, A861,...)."},
    "state": {"name": "Trạng Thái Lệnh", "meaning": "'O' = Đang mở (Open), 'C' = Đã đóng (Closed), 'V' = Đã hủy (Void)."},
    "type": {"name": "Phân Loại Công Việc", "meaning": "'C' = Khắc phục hỏng hóc, 'P' = Bảo dưỡng định kỳ, 'T' = Thẻ mẫu Template."},
    "mel_code": {"name": "Phân Loại Trì Hoãn MEL", "meaning": "Hạng mục trì hoãn tối thiểu: A, B, C, D."},
    "hil": {"name": "Cờ Hỏng Hóc Nội Thất (HIL)", "meaning": "'Y' = Hỏng hóc trang thiết bị nội thất Cabin (Hold Item List)."},
    "repetitive": {"name": "Cờ Hỏng Hóc Lặp Lại", "meaning": "'Y' = Hỏng hóc lặp lại nhiều lần."},
    "ata_chapter": {"name": "Chương Hệ Thống (ATA)", "meaning": "Mã chương hệ thống kỹ thuật máy bay (ATA 25, 32, 52,...)."},
    "add_ata_chapter": {"name": "Chương Hệ Thống Bổ Trợ (ATA CRX)", "meaning": "Chương ATA chuyên môn mở rộng."},
    "orderdate": {"name": "Ngày Phát Sinh / Mở Lệnh", "meaning": "Ngày mở lệnh thực tế: DATE '1971-12-31' + orderdate."},
    "closedate": {"name": "Ngày Đóng Lệnh", "meaning": "Ngày công việc được xác nhận hoàn thành và đóng."},
    "trouble_date": {"name": "Ngày Ghi Nhận Sự Cố", "meaning": "Ngày phát hiện hiện tượng hỏng hóc thực tế."},
    "created_date": {"name": "Ngày Khởi Tạo Bản Ghi", "meaning": "Ngày bản ghi được tạo lập trên hệ thống AMOS."},
    "created_by": {"name": "Người Khởi Tạo", "meaning": "Mã đăng nhập của nhân sự tạo bản ghi."},
    "status": {"name": "Trạng Thái Bản Ghi (Soft-Delete)", "meaning": "Trạng thái quản lý (Khác 9 là dữ liệu hoạt động bình thường)."},

    # Workstep & Description
    "workstep_linkno_i": {"name": "Mã Liên Kết Bước Công Việc", "meaning": "Định danh duy nhất của liên kết bước công tác."},
    "descno_i": {"name": "Mã Nội Dung Mô Tả", "meaning": "Khóa liên kết đến bảng chi tiết văn bản mô tả."},
    "description": {"name": "Nội Dung Mô Tả Chi Tiết", "meaning": "Văn bản diễn giải chi tiết công việc hoặc hiện tượng lỗi."},
    "briefing_card": {"name": "Thẻ Hướng Dẫn Kỹ Thuật", "meaning": "Thông tin hướng dẫn tóm tắt kèm theo công việc."},
    "feedback_req": {"name": "Yêu Cầu Phản Hồi", "meaning": "Cờ bắt buộc phản hồi kết quả sau khi thực hiện."},
    "aog_risk": {"name": "Mức Độ Rủi Ro Dừng Bay", "meaning": "Mức độ đe dọa dừng tàu AOG (Aircraft On Ground)."}
}

def clean_label(col_name: str) -> str:
    if col_name in FIELD_DICTIONARY:
        return FIELD_DICTIONARY[col_name]["name"]
    words = col_name.replace("_i", "").replace("_no", "_number").split("_")
    return " ".join(w.capitalize() for w in words if w)


# -----------------------------------------------------------------------------
# 2. Log File Parsing
# -----------------------------------------------------------------------------
def find_header_row(df: pd.DataFrame) -> int:
    for i in range(min(15, len(df))):
        row_values = [str(val).strip().lower() for val in df.iloc[i].values]
        if any("description" in v or "date" in v or "thread" in v for v in row_values):
            return i
    return 0


def read_log_file(file_path: Path) -> pd.DataFrame:
    suffix = file_path.suffix.lower()
    if suffix in [".xlsx", ".xls"]:
        engine = "openpyxl" if suffix == ".xlsx" else "xlrd"
        df_raw = pd.read_excel(file_path, header=None, engine=engine)
        hdr = find_header_row(df_raw)
        df = pd.read_excel(file_path, skiprows=hdr, engine=engine)
    elif suffix == ".csv":
        df_raw = pd.read_csv(file_path, header=None, nrows=15)
        hdr = find_header_row(df_raw)
        df = pd.read_csv(file_path, skiprows=hdr)
    else:
        raise ValueError(f"Định dạng tệp không được hỗ trợ: {suffix}")

    col_map = {}
    for col in df.columns:
        c_str = str(col).strip().lower()
        if "desc" in c_str or "sql" in c_str:
            col_map[col] = "Description"
        elif "date" in c_str or "time" in c_str:
            col_map[col] = "Date"
        elif "thread" in c_str:
            col_map[col] = "Thread"
        elif "level" in c_str:
            col_map[col] = "Loglevel"
    df.rename(columns=col_map, inplace=True)
    return df


def parse_apn8_trace(df: pd.DataFrame) -> List[Dict[str, Any]]:
    pattern = re.compile(r"\((\d+)ms/(\d+)rows/([\d\.]+)kb\)\s*(.*)", re.DOTALL)
    queries = []

    for idx, row in df.iterrows():
        desc = str(row.get("Description", ""))
        match = pattern.match(desc.strip())
        if match:
            ms, rows, kb, sql_text = match.groups()
            c_match = re.search(r"/\*\s*(.*?)\s*\*/", sql_text)
            comment = c_match.group(1).strip() if c_match else ""
            clean_sql = re.sub(r"/\*.*?\*/", "", sql_text).strip()

            queries.append({
                "raw_index": idx,
                "duration_ms": int(ms),
                "row_count": int(rows),
                "kb": float(kb),
                "sql": clean_sql,
                "raw_sql": sql_text,
                "rpc_comment": comment,
                "date": str(row.get("Date", "")),
            })

    queries = queries[::-1]
    for i, q in enumerate(queries):
        q["chrono_step"] = i + 1

    return queries


# -----------------------------------------------------------------------------
# 3. Dynamic Trace & Relationship Graph Analyzer
# -----------------------------------------------------------------------------
def clean_table_name(table_raw: str) -> str:
    tbl = table_raw.strip().lower()
    tbl = re.sub(r"^[(\[]+", "", tbl)
    tbl = re.sub(r"[)\];,]+$", "", tbl)
    return tbl


def extract_tables_and_columns_from_sql(sql_text: str) -> Tuple[Set[str], Dict[str, Set[str]], List[Tuple[str, str, str, str]], List[str]]:
    tables = set()
    table_cols: Dict[str, Set[str]] = defaultdict(set)
    explicit_joins = []
    where_predicates = []

    clean_sql = re.sub(r"/\*.*?\*/", "", sql_text).strip()

    for m in re.finditer(r"\bFROM\s+([a-zA-Z0-9_]+)", clean_sql, re.IGNORECASE):
        t = clean_table_name(m.group(1))
        if t:
            tables.add(t)

    for m in re.finditer(r"\bJOIN\s+([a-zA-Z0-9_]+)", clean_sql, re.IGNORECASE):
        t = clean_table_name(m.group(1))
        if t:
            tables.add(t)

    m_sel = re.match(r"SELECT\s+(?:DISTINCT\s+)?(.*?)\s+FROM\s+([a-zA-Z0-9_]+)", clean_sql, re.IGNORECASE | re.DOTALL)
    if m_sel:
        cols_part, primary_tbl = m_sel.groups()
        primary_tbl = clean_table_name(primary_tbl)
        for col_raw in cols_part.split(","):
            col_clean = col_raw.strip()
            col_clean = re.sub(r"^DISTINCT\s+", "", col_clean, flags=re.IGNORECASE).strip()
            col_clean = re.sub(r"\s+AS\s+[a-zA-Z0-9_]+$", "", col_clean, flags=re.IGNORECASE).strip()
            if not col_clean or col_clean.upper().startswith(("CASE", "COUNT", "SUM", "MIN", "MAX", "'")):
                continue
            if "." in col_clean:
                parts = col_clean.split(".")
                tbl_part = clean_table_name(parts[0])
                col_name = clean_table_name(parts[1])
                if re.match(r"^[a-z0-9_]+$", tbl_part) and re.match(r"^[a-z0-9_]+$", col_name):
                    table_cols[tbl_part].add(col_name)
                    tables.add(tbl_part)
            else:
                cname = clean_table_name(col_clean)
                if re.match(r"^[a-z0-9_]+$", cname):
                    table_cols[primary_tbl].add(cname)

    for m in re.finditer(r"JOIN\s+([a-zA-Z0-9_]+)\s+ON\s+([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)", clean_sql, re.IGNORECASE):
        t2, ta, ca, tb, cb = m.groups()
        explicit_joins.append((clean_table_name(ta), clean_table_name(ca), clean_table_name(tb), clean_table_name(cb)))

    m_where = re.search(r"\bWHERE\b\s+(.*)", clean_sql, re.IGNORECASE | re.DOTALL)
    if m_where:
        where_raw = m_where.group(1)
        for cond in re.split(r"\bAND\b", where_raw, flags=re.IGNORECASE):
            cond_clean = cond.strip()
            if cond_clean:
                where_predicates.append(cond_clean)

    return tables, table_cols, explicit_joins, where_predicates


def load_amos_schema_index(table_names: Set[str]) -> Dict[str, Dict[str, Any]]:
    """Loads table descriptions, [P] primary keys, [I] foreign/index keys, and date/time types from amos_schema.db."""
    index: Dict[str, Dict[str, Any]] = {}
    if not AMOS_SCHEMA_DB.exists() or not table_names:
        return index

    clean_names = sorted({t for t in table_names if re.match(r"^[a-z0-9_]+$", t)})
    if not clean_names:
        return index

    try:
        conn = sqlite3.connect(f"file:{AMOS_SCHEMA_DB}?mode=ro", uri=True)
        cur = conn.cursor()
        placeholders = ",".join("?" for _ in clean_names)

        for tbl, desc in cur.execute(f"SELECT table_name, description FROM tables WHERE table_name IN ({placeholders})", clean_names):
            index[tbl] = {
                "description": (desc or "").strip(),
                "primary_keys": [],
                "index_keys": [],
                "date_cols": [],
                "time_cols": [],
                "columns": {},
            }

        for tbl, col, key_tag, mime_type, data_type, col_desc in cur.execute(
            f"SELECT table_name, column_name, key_tag, mime_type, data_type, description FROM columns WHERE table_name IN ({placeholders}) ORDER BY id",
            clean_names,
        ):
            if tbl not in index:
                index[tbl] = {"description": "", "primary_keys": [], "index_keys": [], "date_cols": [], "time_cols": [], "columns": {}}
            kt = (key_tag or "").upper()
            mt = (mime_type or "").upper()
            index[tbl]["columns"][col] = {
                "key_tag": key_tag or "",
                "mime_type": mime_type or "",
                "data_type": data_type or "",
                "description": col_desc or "",
            }
            if "P" in kt and col not in index[tbl]["primary_keys"]:
                index[tbl]["primary_keys"].append(col)
            if ("I" in kt or "U" in kt) and col not in index[tbl]["index_keys"]:
                index[tbl]["index_keys"].append(col)
            if mt in ("DATE", "DATE_INT") and col not in index[tbl]["date_cols"]:
                index[tbl]["date_cols"].append(col)
            if mt in ("TIME", "TIMI") and col not in index[tbl]["time_cols"]:
                index[tbl]["time_cols"].append(col)

        conn.close()
    except Exception as e:
        print(f"[WARN] Could not query amos_schema.db: {e}")

    return index


NON_JOIN_METADATA_COLS = {
    "status", "state", "type", "mutation", "mutator", "mutation_time",
    "created_by", "created_date", "created_time", "uuid", "hidden", "remarks",
    "description", "active", "locked"
}


def analyze_trace_dynamic(queries: List[Dict[str, Any]], catalog: Dict[str, Any]) -> Dict[str, Any]:
    all_tables: Set[str] = set()
    active_tables: Set[str] = set()
    empty_tables: Set[str] = set()
    table_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"query_count": 0, "total_rows": 0, "total_ms": 0, "columns": set(), "samples": []})
    explicit_joins_all: Set[Tuple[str, str, str, str]] = set()
    root_where_predicates: List[str] = []

    for q in queries:
        tables, table_cols, explicit_joins, where_preds = extract_tables_and_columns_from_sql(q["sql"])
        q["queried_tables"] = list(tables)

        for ta, ca, tb, cb in explicit_joins:
            explicit_joins_all.add((ta, ca, tb, cb))

        for t in tables:
            if t in ["amos_dummy"]:
                continue
            all_tables.add(t)
            table_stats[t]["query_count"] += 1
            table_stats[t]["total_rows"] += q["row_count"]
            table_stats[t]["total_ms"] += q["duration_ms"]
            table_stats[t]["columns"].update(table_cols.get(t, set()))
            if len(table_stats[t]["samples"]) < 2:
                table_stats[t]["samples"].append(q["sql"])

            if q["row_count"] > 0:
                active_tables.add(t)
            else:
                if t not in active_tables:
                    empty_tables.add(t)

    empty_tables = empty_tables - active_tables

    anchor_table = None
    anchor_query = None

    for q in queries:
        clean_sql = q["sql"]
        m_from = re.search(r"\bFROM\s+([a-zA-Z0-9_]+)", clean_sql, re.IGNORECASE)
        if m_from:
            tbl = clean_table_name(m_from.group(1))
            if tbl not in SYSTEM_NOISE_TABLES and tbl in active_tables:
                if q["row_count"] > 0 and ("WHERE" in clean_sql.upper() or len(table_stats[tbl]["samples"]) > 0):
                    anchor_table = tbl
                    anchor_query = q
                    _, _, _, root_where_predicates = extract_tables_and_columns_from_sql(clean_sql)
                    break

    if not anchor_table and active_tables:
        candidates = [t for t in active_tables if t not in SYSTEM_NOISE_TABLES]
        if not candidates:
            candidates = list(active_tables)
        anchor_table = sorted(candidates, key=lambda x: table_stats[x]["total_rows"], reverse=True)[0]
    if not anchor_table:
        anchor_table = "workorder"

    schema_index = load_amos_schema_index(all_tables)

    graph: Dict[str, List[Tuple[str, str, str]]] = defaultdict(list)
    for ta, ca, tb, cb in explicit_joins_all:
        if ta in active_tables and tb in active_tables:
            graph[ta].append((tb, ca, cb))
            graph[tb].append((ta, cb, ca))

    key_patterns = [r"_i$", r"_noi$", r"_key$", r"_pk$", r"^ac_registr$", r"^partno$"]
    for t1 in active_tables:
        idx_keys_1 = set(schema_index.get(t1, {}).get("primary_keys", []) + schema_index.get(t1, {}).get("index_keys", []))
        cols1 = {
            c for c in table_stats[t1]["columns"]
            if c not in NON_JOIN_METADATA_COLS and (c in idx_keys_1 or any(re.search(p, c) for p in key_patterns))
        }
        for t2 in active_tables:
            if t1 >= t2:
                continue
            idx_keys_2 = set(schema_index.get(t2, {}).get("primary_keys", []) + schema_index.get(t2, {}).get("index_keys", []))
            cols2 = {
                c for c in table_stats[t2]["columns"]
                if c not in NON_JOIN_METADATA_COLS and (c in idx_keys_2 or any(re.search(p, c) for p in key_patterns))
            }
            common = cols1.intersection(cols2)
            for c in common:
                already = any(x[0] == t2 and x[1] == c for x in graph[t1])
                if not already:
                    graph[t1].append((t2, c, c))
                    graph[t2].append((t1, c, c))

    anchor_pks = set(schema_index.get(anchor_table, {}).get("primary_keys", []))
    table_roles: Dict[str, str] = {}
    for t in active_tables:
        t_pks = set(schema_index.get(t, {}).get("primary_keys", []))
        t_iks = set(schema_index.get(t, {}).get("index_keys", []))
        if t == anchor_table:
            table_roles[t] = "core_fact"
        elif any(ext in t for ext in ["_crx", "_more", "_4", "_ext", "_overlay"]) or (anchor_pks and t_pks == anchor_pks):
            table_roles[t] = "extension"
        elif any(br in t for br in ["_link", "_detail", "_step", "_desc", "_action", "_history", "_req", "_data", "_constraint", "_finding", "_item", "_content", "_assignment", "_sequence", "_panel"]):
            table_roles[t] = "bridge"
        elif anchor_pks and (anchor_pks & t_iks) and not (anchor_pks & t_pks):
            table_roles[t] = "bridge"
        else:
            table_roles[t] = "dimension"

    for t in table_stats:
        table_stats[t]["columns"] = sorted(list(table_stats[t]["columns"]))

    return {
        "total_queries": len(queries),
        "total_duration_ms": sum(q["duration_ms"] for q in queries),
        "root_table": anchor_table,
        "root_query": anchor_query["sql"] if anchor_query else "",
        "root_where_predicates": root_where_predicates,
        "active_tables": sorted(list(active_tables)),
        "empty_tables": sorted(list(empty_tables)),
        "table_stats": dict(table_stats),
        "table_roles": table_roles,
        "schema_index": schema_index,
        "relationship_graph": {k: [list(item) for item in v] for k, v in graph.items()},
        "queries": queries,
    }


# -----------------------------------------------------------------------------
# 4. Lineage Path Builder (Cây phả hệ liên kết các bảng)
# -----------------------------------------------------------------------------
def build_lineage_steps(analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Builds an ordered sequence of table-join links starting from Anchor table."""
    root_table = analysis.get("root_table", "")
    active_tables = analysis.get("active_tables", [])
    graph = analysis.get("relationship_graph", {})
    table_roles = analysis.get("table_roles", {})

    queue = deque([root_table])
    visited = {root_table}
    steps = []
    step_num = 1

    while queue:
        curr = queue.popleft()
        for neighbor, c_curr, c_neigh in graph.get(curr, []):
            if neighbor not in visited and neighbor in active_tables and neighbor not in SYSTEM_NOISE_TABLES:
                visited.add(neighbor)
                role = table_roles.get(neighbor, "dimension")
                card = "1:1" if role == "extension" else ("1:N" if role == "bridge" else "N:1")

                # Business reason
                reason = f"Liên kết dữ liệu giữa {curr} và {neighbor}"
                if curr == "wp_header" and neighbor == "wp_content":
                    reason = "Từ Gói bảo dưỡng (Workpackage) lấy danh sách các công việc, thẻ mẫu và finding thuộc gói"
                elif curr == "wp_header" and neighbor == "wp_status":
                    reason = "Lấy trạng thái và thuộc tính quản trị của Gói công việc"
                elif curr == "wp_header" and neighbor == "wp_assignment":
                    reason = "Lấy thông tin phân công nhân lực và ca kíp thực hiện gói bảo dưỡng"
                elif curr == "wp_header" and neighbor == "wp_sequence":
                    reason = "Lấy thứ tự trình tự thực hiện các nhiệm vụ trong gói bảo dưỡng"
                elif curr == "wp_header" and neighbor == "ppl_plan":
                    reason = "Lấy kế hoạch điều độ sản xuất / timeline tiến độ bảo dưỡng"
                elif curr == "wp_header" and neighbor == "wp_panel":
                    reason = "Lấy danh sách các tấm nắp panel mở phục vụ bảo dưỡng"
                elif curr == "wp_header" and neighbor == "wp_history":
                    reason = "Lấy lịch sử thay đổi và cập nhật của gói công việc"
                elif (curr == "wp_content" or curr == "wp_header") and neighbor == "wo_header":
                    reason = "Từ gói bảo dưỡng lấy chi tiết lệnh công tác Workorder"
                elif (curr == "wp_content" or curr == "wp_header") and neighbor == "event_finding":
                    reason = "Từ gói bảo dưỡng lấy các khiếm khuyết / phát sinh finding liên quan"
                elif curr == "work_template" and neighbor == "event_template":
                    reason = "Từ Mẫu công việc kỹ thuật lấy các Phiên bản Revision tương ứng"
                elif curr == "event_template" and neighbor == "wo_header":
                    reason = "Từ Phiên bản mẫu lấy Thẻ công việc mẫu (Template Header với ID âm)"
                elif curr == "wo_header" and neighbor == "wo_header_crx":
                    reason = "Mở rộng 1:1 thuộc tính kỹ thuật chuyên môn (ATA chapter, rủi ro AOG, briefing card)"
                elif curr == "wo_header" and neighbor == "workstep_link":
                    reason = "Lấy danh sách các bước công việc (Work Steps) thuộc thẻ mẫu"
                elif curr == "workstep_link" and neighbor == "wo_text_description":
                    reason = "Lấy nội dung văn bản mô tả chi tiết của từng bước công tác"
                elif curr == "wo_header" and neighbor == "part_request_template":
                    reason = "Lấy định mức vật tư / phụ tùng dự trù kèm theo mẫu công việc"
                elif curr == "wo_header" and neighbor == "event_finding":
                    reason = "Lấy danh sách các finding / lỗi phát hiện liên quan"
                elif curr == "work_template" and neighbor == "worktemplate_link":
                    reason = "Lấy các liên kết phụ thuộc giữa các mẫu công việc"

                # Join Snippet
                if card == "1:N":
                    join_snippet = f"LEFT JOIN (\n    SELECT sub.{c_neigh}, COUNT(*) AS total_count\n    FROM {neighbor} sub\n    WHERE sub.status <> 9\n    GROUP BY sub.{c_neigh}\n) {neighbor[:3]} ON {neighbor[:3]}.{c_neigh} = {curr[:3]}.{c_curr}"
                else:
                    join_snippet = f"LEFT JOIN {neighbor} {neighbor[:3]}\n    ON {neighbor[:3]}.{c_neigh} = {curr[:3]}.{c_curr}\n   AND {neighbor[:3]}.status <> 9"

                steps.append({
                    "step_num": step_num,
                    "parent_table": curr,
                    "parent_col": c_curr,
                    "child_table": neighbor,
                    "child_col": c_neigh,
                    "cardinality": card,
                    "role": role,
                    "business_reason": reason,
                    "join_snippet": join_snippet,
                    "is_one_to_many": card == "1:N"
                })
                step_num += 1
                queue.append(neighbor)

    return steps


# -----------------------------------------------------------------------------
# 5. Archify Dynamic ERD Generator (.erd.json, HTML & SVG)
# -----------------------------------------------------------------------------
def generate_archify_erd_json(analysis: Dict[str, Any], catalog: Dict[str, Any], out_json_path: Path, log_name: str) -> Path:
    root_table = analysis.get("root_table", "work_template")
    active_tables = [t for t in analysis.get("active_tables", []) if t not in SYSTEM_NOISE_TABLES]
    table_roles = analysis.get("table_roles", {})
    table_stats = analysis.get("table_stats", {})

    col0_tables, col1_tables, col2_tables = [], [root_table], []
    for t in active_tables:
        if t == root_table:
            continue
        role = table_roles.get(t, "dimension")
        if role == "extension":
            col1_tables.append(t)
        elif role == "bridge":
            col0_tables.append(t)
        else:
            col2_tables.append(t)

    col0_tables = col0_tables[:5]
    col1_tables = col1_tables[:5]
    col2_tables = col2_tables[:5]

    entities = []
    columns_spec = [
        (0, col0_tables, "Child & Pre-aggregated (1:N)"),
        (1, col1_tables, f"{root_table.upper()} Anchor & Extensions (1:1)"),
        (2, col2_tables, "Dimensions & Satellites (N:1)"),
    ]

    schema_index = analysis.get("schema_index", {})

    # Map PK column -> entity id for entities present in this ERD so FK references stay valid
    pk_owner_map: Dict[str, str] = {}
    all_selected_tables = set(col0_tables + col1_tables + col2_tables)
    for t in [root_table] + sorted(all_selected_tables):
        for pk_col in schema_index.get(t, {}).get("primary_keys", []):
            if pk_col not in pk_owner_map:
                pk_owner_map[pk_col] = t

    for col_idx, table_list, tag_name in columns_spec:
        for row_idx, t in enumerate(table_list):
            ent: Dict[str, Any] = {
                "id": t,
                "label": f"{t} (Anchor Fact)" if t == root_table else t,
                "tag": tag_name,
                "row": row_idx,
                "col": col_idx,
                "width": 360,
            }

            t_schema = schema_index.get(t, {})
            t_pks = set(t_schema.get("primary_keys", []))
            t_iks = set(t_schema.get("index_keys", []))
            t_col_meta = t_schema.get("columns", {})

            cols = table_stats.get(t, {}).get("columns", [])
            attrs = []
            # Prioritize PKs and FKs first when displaying up to 7 attributes
            prioritized_cols = sorted(cols, key=lambda c: (0 if c in t_pks else (1 if c in t_iks else 2), c))
            for i, c in enumerate(prioritized_cols):
                if c in ["uuid", "mutation", "mutator", "mutation_time"] and len(prioritized_cols) > 7:
                    continue
                if len(attrs) >= 7:
                    break
                c_meta = t_col_meta.get(c, {})
                mt = c_meta.get("mime_type", "").upper()
                dt = c_meta.get("data_type", "")

                attr_dict = {"name": c}
                if mt in ("DATE", "DATE_INT") or "date" in c:
                    attr_dict["type"] = "date (epoch 1971-12-31)"
                elif mt in ("TIME", "TIMI") or c.endswith("_time"):
                    attr_dict["type"] = "time (int minutes)" if mt == "TIME" else "time (int ms)"
                elif dt:
                    attr_dict["type"] = dt
                elif c.endswith("_i"):
                    attr_dict["type"] = "bigint"
                else:
                    attr_dict["type"] = "varchar"

                if c in t_pks or (not t_pks and i == 0 and c.endswith("_i")):
                    attr_dict["key"] = "pk"
                elif c in t_iks and c in pk_owner_map and pk_owner_map[c] != t:
                    target_ent = pk_owner_map[c]
                    if c in table_stats.get(target_ent, {}).get("columns", []):
                        attr_dict["key"] = "fk"
                        attr_dict["references"] = f"{target_ent}.{c}"

                attrs.append(attr_dict)

            ent["attributes"] = attrs
            entities.append(ent)

    relationships = []
    rel_idx = 1
    anchor_id = root_table

    for e in entities:
        if e["id"] != anchor_id:
            role = table_roles.get(e["id"], "dimension")
            from_card = "many" if role == "bridge" else "one"
            relationships.append({
                "id": f"rel_{rel_idx}",
                "from": e["id"],
                "to": anchor_id,
                "label": "ref",
                "fromCardinality": from_card,
                "toCardinality": "one"
            })
            rel_idx += 1

    cards = [
        {
            "dot": "amber",
            "title": "Bẫy nhân dòng (Cartesian product) quan hệ 1:N",
            "items": [
                "Nối trực tiếp các bảng con nhiều dòng vào Entity chính sẽ làm nhân gấp bội số bản ghi.",
                "Bắt buộc gom nhóm bằng STRING_AGG() hoặc COUNT() trong subquery trước khi LEFT JOIN."
            ]
        },
        {
            "dot": "cyan",
            "title": "Bẫy ngày tháng Integer Epoch 1971-12-31",
            "items": [
                "Các cột ngày trong Swiss-AS AMOS được lưu dưới dạng số nguyên offset từ mốc 1971-12-31.",
                "Phải dùng công thức chuẩn VAECO: DATE '1971-12-31' + <cột_ngay>."
            ]
        },
        {
            "dot": "emerald",
            "title": "Bẫy xóa mềm (Soft-Delete) status <> 9",
            "items": [
                "Bản ghi bị xóa/hủy trên giao diện AMOS vẫn được lưu trong cơ sở dữ liệu với status = 9.",
                "Luôn áp dụng điều kiện status <> 9 để tránh lấy nhầm dữ liệu rác."
            ]
        }
    ]

    erd_spec = {
        "schema_version": 1,
        "diagram_type": "erd",
        "meta": {
            "title": f"AMOS Data Architecture: {root_table.upper()}",
            "locale": "en",
            "quality_profile": "showcase"
        },
        "layout": {"mode": "grid", "gapX": 72, "gapY": 38},
        "entities": entities,
        "relationships": relationships,
        "cards": cards,
    }

    out_json_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump(erd_spec, f, indent=2, ensure_ascii=False)

    return out_json_path


def render_archify_artifacts(erd_json_path: Path, out_dir: Path, log_name: str) -> Dict[str, Path]:
    results: Dict[str, Path] = {}
    candidates = [
        SKILL_DIR / "resources" / "archify" / "bin" / "archify.mjs",
        SKILL_DIR.parent / "archify" / "archify" / "bin" / "archify.mjs",
        SKILL_DIR.parent / "archify" / "bin" / "archify.mjs",
    ]
    archify_bin = next((p for p in candidates if p.exists()), None)

    if not archify_bin:
        print("[WARN] Archify runtime not found; skipping interactive ERD HTML/SVG.")
        return results

    html_path = out_dir / f"{log_name}_interactive_architecture.html"
    svg_stem = out_dir / f"{log_name}_interactive_architecture.svg"

    try:
        cmd_render = ["node", str(archify_bin), "render", "erd", str(erd_json_path), str(html_path)]
        res_render = subprocess.run(cmd_render, capture_output=True, text=True, check=False)
        if res_render.returncode == 0 and html_path.exists():
            results["html"] = html_path
            print(f"    -> Interactive Archify HTML created: {html_path.name}")
        else:
            print(f"[WARN] Archify render failed (code {res_render.returncode}): {res_render.stderr.strip()[:300]}")

        cmd_svg = ["node", str(archify_bin), "export-svg", "erd", str(erd_json_path), str(svg_stem)]
        res_svg = subprocess.run(cmd_svg, capture_output=True, text=True, check=False)
        if res_svg.returncode == 0:
            light_svg = out_dir / f"{log_name}_interactive_architecture-light.svg"
            dark_svg = out_dir / f"{log_name}_interactive_architecture-dark.svg"
            if light_svg.exists():
                results["svg_light"] = light_svg
            if dark_svg.exists():
                results["svg_dark"] = dark_svg
            print(f"    -> Vector SVGs created: {light_svg.name}, {dark_svg.name}")
    except Exception as e:
        print(f"[WARN] Archify execution error: {e}")

    return results


# -----------------------------------------------------------------------------
# 6. Static PNG Architecture Diagram Generator
# -----------------------------------------------------------------------------
def render_erd_image(analysis: Dict[str, Any], catalog: Dict[str, Any], out_path: Path):
    width, height = 1600, 1000
    img = Image.new("RGB", (width, height), COLOR_BG)
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype(DEFAULT_FONT_PATH, 28)
        font_bold = ImageFont.truetype(DEFAULT_FONT_PATH, 16)
        font_text = ImageFont.truetype(DEFAULT_FONT_PATH, 14)
        font_badge = ImageFont.truetype(DEFAULT_FONT_PATH, 12)
    except Exception:
        font_title = font_bold = font_text = font_badge = ImageFont.load_default()

    root_table = analysis.get("root_table", "work_template").upper()
    draw.rectangle([(0, 0), (width, 80)], fill="#0F172A")
    draw.text((40, 24), f"AMOS DATA ARCHITECTURE & DWH LINEAGE - [{root_table}]", fill="#FFFFFF", font=font_title)
    draw.text((width - 420, 30), "Generated by amos-sql-analyzer", fill="#94A3B8", font=font_text)

    legend_items = [
        ("Anchor / Fact", COLOR_FACT),
        ("Dimension / Master", COLOR_DIM),
        ("Bridge / 1:N Child", COLOR_BRIDGE),
        ("Extension (1:1)", COLOR_EXT),
    ]
    lx = 50
    ly = height - 45
    draw.text((lx, ly - 2), "Semantic Roles:", fill=COLOR_TEXT, font=font_bold)
    lx += 140
    for label, col in legend_items:
        draw.rectangle([(lx, ly), (lx + 20, ly + 14)], fill=col)
        draw.text((lx + 28, ly - 2), label, fill=COLOR_TEXT, font=font_text)
        lx += 220

    card_w, card_h = 320, 140
    center_x, center_y = width // 2 - card_w // 2, 280

    active_tables = [t for t in analysis.get("active_tables", []) if t not in SYSTEM_NOISE_TABLES]
    table_roles = analysis.get("table_roles", {})
    table_stats = analysis.get("table_stats", {})

    card_positions: Dict[str, Tuple[int, int]] = {analysis["root_table"]: (center_x, center_y)}
    satellites = [t for t in active_tables if t != analysis["root_table"]]

    left_tables, right_tables, top_tables, bottom_tables = [], [], [], []
    for i, t in enumerate(satellites):
        role = table_roles.get(t, "dim")
        if role == "extension":
            top_tables.append(t)
        elif role == "bridge":
            bottom_tables.append(t)
        elif i % 2 == 0:
            left_tables.append(t)
        else:
            right_tables.append(t)

    for idx, t in enumerate(left_tables[:3]):
        card_positions[t] = (80, 130 + idx * (card_h + 30))
    for idx, t in enumerate(right_tables[:3]):
        card_positions[t] = (width - card_w - 80, 130 + idx * (card_h + 30))
    for idx, t in enumerate(top_tables[:2]):
        x = center_x + (idx - len(top_tables[:2]) / 2 + 0.5) * (card_w + 30)
        card_positions[t] = (int(x), 110)
    for idx, t in enumerate(bottom_tables[:2]):
        x = center_x + (idx - len(bottom_tables[:2]) / 2 + 0.5) * (card_w + 30)
        card_positions[t] = (int(x), 520)

    rx, ry = center_x + card_w // 2, center_y + card_h // 2
    for t, (cx, cy) in card_positions.items():
        if t == analysis["root_table"]:
            continue
        tx, ty = cx + card_w // 2, cy + card_h // 2
        draw.line([(rx, ry), (tx, ty)], fill=COLOR_LINE, width=2)
        mid_x, mid_y = (rx + tx) // 2, (ry + ty) // 2
        role = table_roles.get(t, "dim")
        badge_text = "1:1" if role == "extension" else ("1:N" if role == "bridge" else "N:1")
        draw.rectangle([(mid_x - 18, mid_y - 10), (mid_x + 18, mid_y + 10)], fill="#E2E8F0", outline=COLOR_LINE)
        draw.text((mid_x - 12, mid_y - 8), badge_text, fill=COLOR_TEXT, font=font_badge)

    for t, (x, y) in card_positions.items():
        role = table_roles.get(t, "dim")
        header_color = COLOR_FACT if role == "core_fact" else (
            COLOR_EXT if role == "extension" else (
                COLOR_BRIDGE if role == "bridge" else COLOR_DIM
            )
        )
        draw.rectangle([(x + 3, y + 3), (x + card_w + 3, y + card_h + 3)], fill="#CBD5E1")
        draw.rectangle([(x, y), (x + card_w, y + card_h)], fill=COLOR_CARD_BG, outline=COLOR_LINE, width=1)
        draw.rectangle([(x, y), (x + card_w, y + 36)], fill=header_color)
        draw.text((x + 12, y + 8), t.upper(), fill="#FFFFFF", font=font_bold)
        draw.text((x + card_w - 75, y + 10), role.upper()[:6], fill="#E2E8F0", font=font_badge)

        cols = table_stats.get(t, {}).get("columns", [])
        t_schema = analysis.get("schema_index", {}).get(t, {})
        t_pks = t_schema.get("primary_keys", [])
        pk = t_pks[0] if t_pks else (cols[0] if cols else "id")
        date_cols = t_schema.get("date_cols") or [c for c in cols if "date" in c]

        draw.text((x + 12, y + 46), f"[PK] {pk}", fill="#1E293B", font=font_text)
        if date_cols:
            draw.text((x + 12, y + 70), f"[DATE] {', '.join(date_cols[:2])}", fill="#475569", font=font_text)
        else:
            draw.text((x + 12, y + 70), f"[STATUS] Filter: status <> 9", fill="#475569", font=font_text)
        draw.text((x + 12, y + 102), f"Total queries: {table_stats.get(t, {}).get('query_count', 1)}", fill=COLOR_TEXT_MUTED, font=font_badge)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if out_path.exists():
            try:
                out_path.unlink()
            except Exception:
                pass
        img.save(str(out_path), format="PNG")
    except Exception:
        temp_path = out_path.with_name(f"{out_path.stem}_tmp.png")
        try:
            img.save(str(temp_path), format="PNG")
            temp_path.replace(out_path)
        except Exception:
            pass


# -----------------------------------------------------------------------------
# 7. Master Single HTML Report Generator (v4.1 - Concise & High-Value)
# -----------------------------------------------------------------------------
def generate_master_html_report(
    analysis: Dict[str, Any],
    lineage_steps: List[Dict[str, Any]],
    out_html_path: Path,
    log_name: str,
    catalog: Optional[Dict[str, Any]] = None
):
    """Generates a concise, high-value HTML report with 2 core sections:
    1/ AMOS Data Architecture: ...
    2/ Diễn giải ngắn gọn logic
    """
    if catalog is None:
        catalog = {}
        if CATALOG_PATH.exists():
            try:
                with open(CATALOG_PATH, "r", encoding="utf-8") as f:
                    catalog = json.load(f)
            except Exception:
                pass
    root_table = analysis.get("root_table", "work_template")
    table_stats = analysis.get("table_stats", {})
    schema_index = analysis.get("schema_index", {})
    root_cols = table_stats.get(root_table, {}).get("columns", [])
    catalog_tables = catalog.get("tables", {})
    root_schema = schema_index.get(root_table, {})

    if root_table in catalog_tables and catalog_tables[root_table].get("primary_key"):
        root_pk = catalog_tables[root_table]["primary_key"]
    elif root_schema.get("primary_keys"):
        root_pk = ", ".join(root_schema["primary_keys"])
    else:
        root_pk = next((c for c in root_cols if (c == f"{root_table}no_i" or c == f"{root_table}_id" or c.endswith("no_i")) and not c.startswith("parent_")), 
                       next((c for c in root_cols if (c.endswith("_i") or c.endswith("_no")) and not c.startswith("parent_")), root_cols[0] if root_cols else "id"))
    root_where = analysis.get("root_where_predicates", [])
    total_q = analysis.get("total_queries", 0)
    total_ms = analysis.get("total_duration_ms", 0)
    active_count = len(analysis.get("active_tables", []))

    # Meaning of root table
    if root_table in catalog_tables and catalog_tables[root_table].get("description"):
        root_desc = catalog_tables[root_table]["description"]
    elif root_table == "wp_header":
        root_desc = "Quản lý Gói công việc bảo dưỡng máy bay (Workpackage Header)"
    elif root_table == "work_template":
        root_desc = "Quản lý Định dạng Mẫu công việc kỹ thuật / Thẻ bảo dưỡng máy bay (Engineering Work Template / Shopcard Template)"
    elif root_table == "wo_header":
        root_desc = "Quản lý Lệnh công tác bảo dưỡng, Hỏng hóc Defect / ADD / MEL / HIL (Workorder Header)"
    elif root_table == "part_location":
        root_desc = "Quản lý Vị trí tồn kho & Vật tư phụ tùng (Material Store & Inventory)"
    elif root_table == "component":
        root_desc = "Quản lý Khí tài luân chuyển & Lịch sử tháo lắp on-wing (Component Rotable)"
    elif root_schema.get("description"):
        desc_raw = root_schema["description"]
        root_desc = desc_raw[:200] + ("..." if len(desc_raw) > 200 else "")
    else:
        root_desc = f"Bảng dữ liệu tác nghiệp cốt lõi ({root_table.upper()})"

    # Filter where string
    where_str = " AND ".join(root_where) if root_where else f"{root_table}.{root_pk} IS NOT NULL"

    # Dynamic note for workorder templates if applicable
    note_extra = ""
    active_tables_set = set(analysis.get("active_tables", []))
    if root_table in ("work_template", "event_template") or ("wo_header" in active_tables_set and "event_template" in active_tables_set):
        note_extra = """
                    <p style="margin-top: 10px; font-size: 13px; color: var(--text-muted);">
                        💡 <em>Lưu ý: Thẻ công tác mẫu trong bảng <code>wo_header</code> luôn có <code>event_perfno_i &lt; 0</code> và <code>type = 'T'</code> (quy chuẩn Swiss-AS phân biệt Thẻ mẫu vs Lệnh phát sinh thực tế trên tàu <code>&gt; 0</code>).</em>
                    </p>"""

    # Dynamic SQL traps examples from schema_index & lineage
    one_to_many_tables = [s["child_table"] for s in lineage_steps if s.get("is_one_to_many")][:3]
    one_to_many_str = ", ".join(f"<code>{t}</code>" for t in one_to_many_tables) if one_to_many_tables else "<code>workstep_link</code>, <code>event_finding</code>"
    detected_date_cols = (root_schema.get("date_cols") or [c for c in root_cols if "date" in c])[:3]
    date_cols_str = ", ".join(f"<code>{c}</code>" for c in detected_date_cols) if detected_date_cols else "<code>created_date</code>, <code>orderdate</code>"

    # Lineage chain text summary
    key_chains = []
    for s in lineage_steps[:6]:
        key_chains.append(f"<code>{s['parent_table']}</code> ({s['parent_col']}) ➔ <code>{s['child_table']}</code> ({s['child_col']}) <span class='badge-card'>{s['cardinality']}</span>")

    html_content = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AMOS Data Architecture: {root_table.upper()}</title>
    <style>
        :root {{
            --bg: #0B0F19;
            --card-bg: #151D2F;
            --border: #26354F;
            --accent: #38BDF8;
            --accent-glow: rgba(56, 189, 248, 0.15);
            --text-main: #F8FAFC;
            --text-muted: #94A3B8;
            --success: #10B981;
            --warning: #F59E0B;
            --danger: #EF4444;
            --purple: #818CF8;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
        body {{ background-color: var(--bg); color: var(--text-main); line-height: 1.6; padding: 30px 20px 60px; }}
        .container {{ max-width: 1250px; margin: 0 auto; }}

        .header {{
            background: linear-gradient(135deg, #1E1B4B 0%, #0F172A 100%);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 28px 32px;
            margin-bottom: 25px;
        }}
        .header h1 {{ font-size: 26px; font-weight: 700; color: #FFFFFF; display: flex; align-items: center; gap: 10px; }}
        .header p {{ color: var(--text-muted); margin-top: 6px; font-size: 14px; }}
        .meta-badges {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }}
        .badge {{ background: rgba(15, 23, 42, 0.8); border: 1px solid var(--border); padding: 5px 12px; border-radius: 6px; font-size: 12px; font-weight: 500; }}
        .badge strong {{ color: var(--accent); }}

        .section-card {{
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 28px;
            margin-bottom: 25px;
            box-shadow: 0 8px 20px -4px rgba(0, 0, 0, 0.4);
        }}
        .section-title {{
            font-size: 20px;
            font-weight: 700;
            color: #FFFFFF;
            margin-bottom: 18px;
            display: flex;
            align-items: center;
            gap: 10px;
            padding-bottom: 12px;
            border-bottom: 1px solid var(--border);
        }}
        .section-title .badge-num {{
            background: var(--accent);
            color: #0F172A;
            width: 26px;
            height: 26px;
            border-radius: 50%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 13px;
            font-weight: 800;
        }}

        /* Architecture Viewer */
        .viewer-box {{
            width: 100%;
            height: 620px;
            border: 1px solid var(--border);
            border-radius: 8px;
            overflow: hidden;
            background: #090D16;
            margin-top: 14px;
        }}
        .viewer-box iframe {{ width: 100%; height: 100%; border: none; }}
        .btn-open {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: var(--accent);
            color: #0F172A;
            padding: 7px 16px;
            border-radius: 6px;
            font-weight: 700;
            font-size: 13px;
            text-decoration: none;
            transition: all 0.2s;
        }}
        .btn-open:hover {{ opacity: 0.9; }}

        /* Logic Section Styles */
        .logic-grid {{ display: grid; grid-template-columns: 1fr; gap: 18px; }}
        .logic-card {{
            background: rgba(11, 15, 25, 0.7);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 20px;
        }}
        .logic-card h3 {{ font-size: 16px; font-weight: 700; color: var(--accent); margin-bottom: 10px; display: flex; align-items: center; gap: 8px; }}
        .logic-card p, .logic-card li {{ font-size: 14px; color: var(--text-main); line-height: 1.7; }}
        .logic-card ul {{ padding-left: 20px; margin-top: 8px; }}
        .logic-card code {{ background: #090D16; border: 1px solid #1E293B; padding: 2px 6px; border-radius: 4px; font-size: 13px; color: #38BDF8; font-family: Consolas, monospace; }}

        .badge-card {{ font-size: 10px; padding: 2px 6px; border-radius: 4px; font-weight: 700; background: rgba(245, 158, 11, 0.2); color: var(--warning); border: 1px solid var(--warning); }}

        .chain-list {{ display: flex; flex-direction: column; gap: 8px; margin-top: 10px; }}
        .chain-item {{ background: #090D16; border: 1px solid var(--border); border-radius: 6px; padding: 10px 14px; font-size: 13px; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}

        .rules-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-top: 12px; }}
        .rule-box {{ background: #090D16; border-left: 3px solid var(--accent); padding: 12px 14px; border-radius: 4px; }}
        .rule-box.warn {{ border-left-color: var(--warning); }}
        .rule-box.danger {{ border-left-color: var(--danger); }}
        .rule-box h4 {{ font-size: 13px; font-weight: 700; margin-bottom: 4px; color: #FFFFFF; }}
        .rule-box p {{ font-size: 12px; color: var(--text-muted); }}
    </style>
</head>
<body>

    <div class="container">
        <!-- HEADER -->
        <header class="header">
            <h1>📊 AMOS Data Architecture: {root_table.upper()}</h1>
            <p>Báo cáo dịch ngược quan hệ cơ sở dữ liệu từ trace log AMOS (APN 8).</p>
            <div class="meta-badges">
                <span class="badge">Trace Log: <strong>{log_name}.xlsx</strong></span>
                <span class="badge">Tổng Số Truy Vấn: <strong>{total_q}</strong></span>
                <span class="badge">Thời Gian Trace: <strong>{total_ms} ms</strong></span>
                <span class="badge">Bảng Cốt Lõi (Anchor Fact): <strong>{root_table.upper()}</strong></span>
            </div>
        </header>

        <!-- 1/ AMOS DATA ARCHITECTURE -->
        <section class="section-card">
            <div class="section-title">
                <span class="badge-num">1</span>
                AMOS Data Architecture: {root_table.upper()}
            </div>
            
            <p style="color: var(--text-muted); font-size: 14px; margin-bottom: 12px;">
                Sơ đồ kiến trúc tương tác đa chiều (Archify ERD Engine) thể hiện toàn bộ các thực thể bảng được kích hoạt và đường nối tham chiếu giữa chúng:
            </p>

            <div style="margin-bottom: 10px;">
                <a href="{log_name}_interactive_architecture.html" target="_blank" class="btn-open">
                    ↗ Mở Sơ Đồ Toàn Màn Hình (Archify Canvas)
                </a>
            </div>

            <div class="viewer-box">
                <iframe src="{log_name}_interactive_architecture.html" title="Archify ERD Architecture Viewer"></iframe>
            </div>
        </section>

        <!-- 2/ DIỄN GIẢI NGẮN GỌN LOGIC -->
        <section class="section-card">
            <div class="section-title">
                <span class="badge-num">2</span>
                Diễn Giải Ngắn Gọn Logic
            </div>

            <div class="logic-grid">
                <!-- Logic 1: Nghiệp vụ & Bảng gốc -->
                <div class="logic-card">
                    <h3>🎯 1. Bảng Gốc (Anchor Fact) & Ý Đồ Giao Diện</h3>
                    <p>
                        Giao diện AMOS kích hoạt bắt đầu từ bảng <code>{root_table}</code> ({root_desc}).
                    </p>
                    <ul style="margin-top: 6px;">
                        <li><strong>Khóa chính định danh:</strong> <code>{root_pk}</code></li>
                        <li><strong>Bộ lọc khởi nguồn từ giao diện:</strong> <code>{where_str}</code></li>
                    </ul>
                </div>

                <!-- Logic 2: Chuỗi liên kết -->
                <div class="logic-card">
                    <h3>🔗 2. Chuỗi Mắt Xích Liên Kết Dữ Liệu (Join Lineage)</h3>
                    <p>Để lấy toàn bộ dữ liệu hiển thị trên màn hình, AMOS liên kết qua các chặng chính sau:</p>
                    
                    <div class="chain-list">
"""

    for item in key_chains:
        html_content += f"""                        <div class="chain-item">{item}</div>\n"""

    html_content += f"""                    </div>{note_extra}
                </div>

                <!-- Logic 3: 3 Bẫy SQL sống còn -->
                <div class="logic-card">
                    <h3>⚠️ 3. Ba Quy Tắc Sống Còn Khi Tự Viết SQL</h3>
                    <div class="rules-grid">
                        <div class="rule-box danger">
                            <h4>1. Bẫy nhân dòng (Cartesian Product 1:N)</h4>
                            <p>Các bảng con ({one_to_many_str}) có nhiều dòng cho 1 thực thể gốc. Bắt buộc gom nhóm trong subquery với <code>STRING_AGG</code> hoặc <code>COUNT(*)</code> trước khi join.</p>
                        </div>
                        <div class="rule-box warn">
                            <h4>2. Bẫy ngày tháng Epoch 1971-12-31</h4>
                            <p>Cột ngày trong AMOS ({date_cols_str}) là số nguyên offset. Phải đổi bằng công thức chuẩn: <code>DATE '1971-12-31' + &lt;cột_ngay&gt;</code>.</p>
                        </div>
                        <div class="rule-box">
                            <h4>3. Bẫy dữ liệu xóa mềm (Soft-Delete)</h4>
                            <p>Bản ghi bị hủy trên màn hình AMOS vẫn còn trong database với <code>status = 9</code>. Luôn thêm điều kiện lọc: <code>status &lt;&gt; 9</code>.</p>
                        </div>
                    </div>
                </div>
            </div>
        </section>
    </div>

</body>
</html>
"""

    out_html_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_html_path, "w", encoding="utf-8") as f:
        f.write(html_content)


# -----------------------------------------------------------------------------
# 8. Main CLI Entry Point (v4.0)
# -----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="AMOS APN 8 Trace Analyzer & Unified HTML Architecture Generator")
    parser.add_argument("-i", "--input", required=True, help="Path to APN 8 trace file (.xlsx, .xls, .csv)")
    parser.add_argument("-o", "--output-dir", default=None, help="Directory where deliverables will be written")
    args = parser.parse_args()

    input_file = Path(args.input).resolve()
    if not input_file.exists():
        print(f"[ERROR] Input file does not exist: {input_file}")
        sys.exit(1)

    log_name = input_file.stem
    if args.output_dir:
        out_dir = Path(args.output_dir).resolve()
    else:
        out_dir = Path.cwd() / "output" / log_name

    out_dir.mkdir(parents=True, exist_ok=True)

    print("=======================================================")
    print("🚀 AMOS APN 8 LOG ANALYZER & LINEAGE GENERATOR (v4.0)")
    print("   [3 Core Questions ➔ Single Unified HTML Report]")
    print("=======================================================")
    print(f"[*] Input File:     {input_file.name}")
    print(f"[*] Target Folder:  {out_dir}")

    catalog = {}
    if CATALOG_PATH.exists():
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            catalog = json.load(f)

    print("[*] Reading and parsing APN 8 trace log...")
    df = read_log_file(input_file)
    queries = parse_apn8_trace(df)
    print(f"[*] Extracted {len(queries)} completed queries in chronological order.")

    print("[*] Analyzing dynamic relationship graph & active tables...")
    analysis = analyze_trace_dynamic(queries, catalog)
    print(f"[*] Identified Anchor Table: [{analysis['root_table'].upper()}]")
    print(f"[*] Active Tables (>0 rows):   {', '.join(analysis['active_tables'][:12])}...")

    print("[*] Building Table Join Lineage Steps...")
    lineage_steps = build_lineage_steps(analysis)
    print(f"[*] Discovered {len(lineage_steps)} table join links starting from [{analysis['root_table'].upper()}].")

    print("[*] Generating Archify Interactive Architecture Diagram (ERD)...")
    erd_json_path = out_dir / f"{log_name}.erd.json"
    generate_archify_erd_json(analysis, catalog, erd_json_path, log_name)
    render_archify_artifacts(erd_json_path, out_dir, log_name)

    print("[*] Rendering static architecture diagram image (.png)...")
    png_out_path = out_dir / f"{log_name}_architecture.png"
    render_erd_image(analysis, catalog, png_out_path)

    print("[*] Generating Master Single HTML Report (3 Core Questions)...")
    master_html_path = out_dir / f"{log_name}_analysis_report.html"
    generate_master_html_report(analysis, lineage_steps, master_html_path, log_name, catalog=catalog)
    print(f"    -> Master HTML Report created: {master_html_path.name}")

    # Metadata JSON
    meta_path = out_dir / f"{log_name}_metadata.json"
    meta_data = {
        "log_file": input_file.name,
        "total_queries": analysis["total_queries"],
        "total_duration_ms": analysis["total_duration_ms"],
        "root_table": analysis["root_table"],
        "root_where": analysis["root_where_predicates"],
        "active_tables": analysis["active_tables"],
        "empty_tables": analysis["empty_tables"],
        "lineage_steps_count": len(lineage_steps),
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_data, f, indent=2, ensure_ascii=False)

    print("\n=======================================================")
    print("✅ HOÀN TẤT PHÂN TÍCH & XUẤT BÁO CÁO DUY NHẤT (v4.0):")
    print("=======================================================")
    print(f"🌐 BÁO CÁO HTML DUY NHẤT:     {master_html_path.name}")
    print(f"   (Bao gồm: Mục 1 Bảng gốc, Mục 2 Đường nối, Mục 3 Bẫy SQL, Mục 4 Archify ERD)")
    print(f"📐 Sơ Đồ Archify Tương Tác:   {log_name}_interactive_architecture.html")
    print(f"🖼️ Ảnh Tĩnh Sơ Đồ (PNG):      {png_out_path.name}")
    print(f"📊 Metadata JSON:             {meta_path.name}")
    print(f"📁 Thư mục lưu:               {out_dir}\n")


if __name__ == "__main__":
    main()
