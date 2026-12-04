"""Quản lý và tra cứu danh bạ nhân sự, đơn vị và nhóm trên Portal VAECO."""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_CONTACTS_PATH = Path(__file__).resolve().parent.parent / "references" / "contacts.json"


def normalize_text(text: str) -> str:
    """Chuyển chuỗi tiếng Việt có dấu thành không dấu, chữ thường để tìm kiếm."""
    if not text:
        return ""
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped).strip().lower()


def load_contacts(path: Path | None = None) -> dict[str, Any]:
    """Đọc dữ liệu danh bạ từ file JSON."""
    target = path or DEFAULT_CONTACTS_PATH
    if not target.exists():
        return {
            "meta": {"last_synced": None, "total_people": 0, "total_groups": 0},
            "custom_groups": {},
            "groups": [],
            "people": [],
        }
    with target.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_contacts(data: dict[str, Any], path: Path | None = None) -> None:
    """Lưu dữ liệu danh bạ ra file JSON."""
    target = path or DEFAULT_CONTACTS_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def merge_synced_contacts(
    existing: dict[str, Any],
    people: list[dict[str, Any]],
    groups: list[str],
) -> dict[str, Any]:
    """Gộp danh sách mới đồng bộ từ Portal, giữ nguyên aliases và custom_groups cũ."""
    old_people_aliases = {
        p["username"]: p.get("aliases", [])
        for p in existing.get("people", [])
        if p.get("username")
    }
    old_group_meta = {
        g["name"]: g
        for g in existing.get("groups", [])
        if isinstance(g, dict) and g.get("name")
    }

    merged_people = []
    for person in people:
        username = person["username"]
        merged_people.append(
            {
                "username": username,
                "full_name": person.get("full_name", ""),
                "emp_id": person.get("emp_id", ""),
                "department": person.get("department", ""),
                "sub_unit": person.get("sub_unit", ""),
                "aliases": old_people_aliases.get(username, []),
            }
        )

    merged_groups = []
    for gname in groups:
        prev = old_group_meta.get(gname, {})
        merged_groups.append(
            {
                "name": gname,
                "portal_tag": f"[{gname}]",
                "description": prev.get("description", ""),
                "aliases": prev.get("aliases", []),
            }
        )

    return {
        "meta": {
            "last_synced": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
            "source": "https://portal.vaeco.com.vn/portal/userlist.asp",
            "total_people": len(merged_people),
            "total_groups": len(merged_groups),
        },
        "custom_groups": existing.get("custom_groups", {}),
        "groups": merged_groups,
        "people": merged_people,
    }


def search_contacts(data: dict[str, Any], query: str, limit: int = 20) -> dict[str, list[dict[str, Any]]]:
    """Tìm kiếm gần đúng trong custom_groups, groups và people."""
    q_norm = normalize_text(query)
    if not q_norm:
        return {"custom_groups": [], "groups": [], "people": []}

    matched_custom: list[dict[str, Any]] = []
    for key, info in data.get("custom_groups", {}).items():
        haystack = " ".join(
            [key, info.get("description", ""), *info.get("aliases", [])]
        )
        if q_norm in normalize_text(haystack):
            matched_custom.append({"name": key, **info})

    matched_groups: list[dict[str, Any]] = []
    for grp in data.get("groups", []):
        haystack = " ".join(
            [grp.get("name", ""), grp.get("description", ""), *grp.get("aliases", [])]
        )
        if q_norm in normalize_text(haystack):
            matched_groups.append(grp)

    matched_people: list[dict[str, Any]] = []
    for person in data.get("people", []):
        haystack = " ".join(
            [
                person.get("username", ""),
                person.get("full_name", ""),
                person.get("emp_id", ""),
                person.get("department", ""),
                person.get("sub_unit", ""),
                *person.get("aliases", []),
            ]
        )
        if q_norm in normalize_text(haystack):
            matched_people.append(person)
            if len(matched_people) >= limit:
                break

    return {
        "custom_groups": matched_custom[:limit],
        "groups": matched_groups[:limit],
        "people": matched_people[:limit],
    }


def resolve_recipients(data: dict[str, Any], raw_to: str | list[str]) -> list[str]:
    """Chuyển đổi danh sách người nhận/nhóm thành chuỗi username hoặc [nhóm] chuẩn Portal."""
    if isinstance(raw_to, str):
        tokens = [t.strip() for t in re.split(r"[,;\n]+", raw_to) if t.strip()]
    else:
        tokens = []
        for item in raw_to:
            tokens.extend(t.strip() for t in re.split(r"[,;\n]+", item) if t.strip())

    custom_groups = data.get("custom_groups", {})
    portal_groups = {
        normalize_text(g["name"]): g.get("portal_tag", f"[{g['name']}]")
        for g in data.get("groups", [])
        if g.get("name")
    }
    people_by_alias: dict[str, str] = {}
    for p in data.get("people", []):
        uname = p.get("username", "")
        if not uname:
            continue
        people_by_alias[normalize_text(uname)] = uname
        for alias in p.get("aliases", []):
            people_by_alias[normalize_text(alias)] = uname

    resolved: list[str] = []
    seen: set[str] = set()

    def _add(val: str) -> None:
        v = val.strip()
        if v and v not in seen:
            seen.add(v)
            resolved.append(v)

    for token in tokens:
        t_norm = normalize_text(token)
        # Kiểm tra nếu là [tên_nhóm] sẵn
        if token.startswith("[") and token.endswith("]"):
            _add(token)
            continue

        # Kiểm tra custom_groups theo key hoặc alias
        matched_custom = None
        for ckey, cinfo in custom_groups.items():
            if t_norm == normalize_text(ckey) or any(
                t_norm == normalize_text(a) for a in cinfo.get("aliases", [])
            ):
                matched_custom = cinfo.get("members", [])
                break
        if matched_custom is not None:
            for m in matched_custom:
                _add(m)
            continue

        # Kiểm tra nhóm Portal
        if t_norm in portal_groups:
            _add(portal_groups[t_norm])
            continue

        # Kiểm tra username / alias cá nhân
        if t_norm in people_by_alias:
            _add(people_by_alias[t_norm])
            continue

        # Mặc định giữ nguyên token (người dùng truyền trực tiếp username)
        _add(token)

    return resolved
