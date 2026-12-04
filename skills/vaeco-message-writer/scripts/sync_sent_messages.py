"""Kéo toàn bộ Thư đã gửi từ Portal VAECO và phân tích hồ sơ văn phong cá nhân."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup
from playwright.sync_api import Page, sync_playwright

# Tái sử dụng module từ skill vaeco-send-message trong cùng plugin
PLUGIN_ROOT = Path(__file__).resolve().parents[3]
SEND_MSG_SCRIPTS = PLUGIN_ROOT / "skills" / "vaeco-send-message" / "scripts"
sys.path.insert(0, str(SEND_MSG_SCRIPTS))

from contacts_manager import load_contacts, normalize_text  # noqa: E402
from portal_client import BASE_URL, ensure_logged_in, load_env_file  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SENT_LIST_URL = f"{BASE_URL}/portal/message/sent.asp"
SENT_VIEW_URL = f"{BASE_URL}/portal/message/sentview.asp"
DEFAULT_SENT_PATH = Path(__file__).resolve().parent.parent / "references" / "sent_messages.json"
DEFAULT_STYLE_PATH = Path(__file__).resolve().parent.parent / "references" / "style_profile.md"


def _fetch_html_batch(page: Page, urls: list[str]) -> list[str]:
    """Dùng fetch() ngay trong context trình duyệt để tải nhanh hàng loạt trang cùng lúc."""
    return page.evaluate(
        """async (urlList) => {
            const results = [];
            for (const u of urlList) {
                const resp = await fetch(u, { credentials: 'include' });
                const buf = await resp.arrayBuffer();
                // Portal VAECO dùng UTF-8 (hoặc windows-1258/utf-8)
                const ct = resp.headers.get('content-type') || '';
                const charsetMatch = ct.match(/charset=([^;\\s]+)/i);
                const enc = charsetMatch ? charsetMatch[1] : 'utf-8';
                let text;
                try {
                    text = new TextDecoder(enc).decode(buf);
                } catch {
                    text = new TextDecoder('utf-8').decode(buf);
                }
                results.push(text);
            }
            return results;
        }""",
        urls,
    )


def _parse_sent_list_page(html: str) -> tuple[list[dict[str, str]], int]:
    """Trích xuất danh sách (id, timestamp, subject, recipient) và số trang tối đa từ sent.asp."""
    soup = BeautifulSoup(html, "html.parser")
    items: list[dict[str, str]] = []

    for a in soup.find_all("a", href=re.compile(r"sentview\.asp\?Id=\d+", re.I)):
        href = a.get("href", "")
        m = re.search(r"Id=(\d+)", href, re.I)
        if not m:
            continue
        msg_id = m.group(1)
        tr = a.find_parent("tr")
        tds = tr.find_all("td", recursive=False) if tr else []
        timestamp = tds[0].get_text(" ", strip=True) if len(tds) >= 1 else ""
        subject = a.get_text(" ", strip=True)
        recipient = tds[2].get_text(" ", strip=True) if len(tds) >= 3 else ""
        items.append(
            {
                "id": msg_id,
                "timestamp": timestamp,
                "subject": subject,
                "recipient": recipient,
            }
        )

    max_page = 1
    for a in soup.find_all("a", href=re.compile(r"sent\.asp\?viewpage=\d+", re.I)):
        m = re.search(r"viewpage=(\d+)", a.get("href", ""), re.I)
        if m:
            max_page = max(max_page, int(m.group(1)))

    return items, max_page


def _parse_sent_detail(html: str, msg_id: str) -> dict[str, Any]:
    """Trích xuất chi tiết thư từ sentview.asp?Id=..."""
    soup = BeautifulSoup(html, "html.parser")
    fields: dict[str, str] = {}

    for tr in soup.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) != 2:
            continue
        label = normalize_text(tds[0].get_text(" ", strip=True))
        # Giữ nguyên xuống dòng trong Nội dung
        if "noi dung" in label:
            for br in tds[1].find_all("br"):
                br.replace_with("\n")
            val = tds[1].get_text()
            val = re.sub(r"\r\n?", "\n", val).strip()
        else:
            val = tds[1].get_text(" ", strip=True)
        fields[label] = val

    return {
        "id": msg_id,
        "sent_at": fields.get("ngay gio gui", ""),
        "to_raw": fields.get("gui cho", ""),
        "subject": fields.get("tieu de", ""),
        "body": fields.get("noi dung", ""),
    }


def _classify_recipient(to_raw: str, contacts_data: dict[str, Any]) -> str:
    """Phân loại nhóm người nhận: 'Lãnh đạo / BGĐ', 'Nhóm / Đơn vị', hoặc 'Đồng nghiệp / Tổ'."""
    to_norm = normalize_text(to_raw)
    if "[" in to_raw and "]" in to_raw:
        return "Nhóm / Đơn vị"

    people_map = {
        normalize_text(p.get("username", "")): p
        for p in contacts_data.get("people", [])
        if p.get("username")
    }
    tokens = [normalize_text(t) for t in re.split(r"[,;\s]+", to_raw) if t.strip()]
    for tok in tokens:
        person = people_map.get(tok)
        if person:
            dept = normalize_text(person.get("department", ""))
            sub = normalize_text(person.get("sub_unit", ""))
            if "lanh dao" in dept or "tong giam doc" in sub or "hoi dong" in sub:
                return "Lãnh đạo / BGĐ"
    if len(tokens) >= 5:
        return "Nhóm / Nhiều người nhận"
    if any(k in to_norm for k in ["giamdoc", "chutich", "phogiamdoc"]):
        return "Lãnh đạo / BGĐ"
    return "Đồng nghiệp / Cá nhân"


def _extract_own_content(body: str) -> str:
    """Cắt bỏ phần nội dung chuyển tiếp bên dưới dấu gạch ngang hoặc 'Chuyển từ bản gốc'."""
    if not body:
        return ""
    parts = re.split(r"(?:\n|^)\s*(?:-{10,}|\*\s*Chuyển từ bản gốc)", body, maxsplit=1, flags=re.I)
    return parts[0].strip()


def _is_authored_by_user(own_body: str, author_name: str = "vu quang huy") -> bool:
    """Kiểm tra phần nội dung chính có phải do Vũ Quang Huy viết/ký tên hay không."""
    if not own_body.strip():
        return False
    norm = normalize_text(own_body)
    return author_name in norm or "vuquanghuy" in norm


def generate_style_profile(messages: list[dict[str, Any]], contacts_data: dict[str, Any]) -> str:
    """Phân tích các thư đã gửi (đã lọc bỏ phần chuyển tiếp & chỉ giữ thư của Vũ Quang Huy) để tạo style_profile.md."""
    cleaned_msgs: list[dict[str, Any]] = []
    for m in messages:
        own_body = _extract_own_content(m.get("body", ""))
        if _is_authored_by_user(own_body):
            cleaned_msgs.append({**m, "body": own_body})

    total = len(messages)
    non_empty = cleaned_msgs

    openings: Counter[str] = Counter()
    closings: Counter[str] = Counter()
    categories: Counter[str] = Counter()
    samples_by_cat: dict[str, list[dict[str, Any]]] = {}

    for msg in non_empty:
        cat = _classify_recipient(msg.get("to_raw", ""), contacts_data)
        categories[cat] += 1
        samples_by_cat.setdefault(cat, [])
        if len(samples_by_cat[cat]) < 3 and len(msg["body"]) >= 40:
            samples_by_cat[cat].append(msg)

        lines = [ln.strip() for ln in msg["body"].splitlines() if ln.strip()]
        if lines:
            first_line = lines[0][:80]
            openings[first_line] += 1
        if len(lines) >= 2:
            last_line = lines[-1][:80]
            closings[last_line] += 1

    lines_out = [
        "# Hồ Sơ Văn Phong Cá Nhân — Vũ Quang Huy (Trích xuất từ Thư đã gửi)",
        "",
        f"- **Cập nhật lúc:** {datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')}",
        f"- **Tổng số thư gốc đã quét:** {total}",
        f"- **Số thư hợp lệ do Vũ Quang Huy viết (đã loại phần chuyển tiếp):** {len(non_empty)}",
        "",
        "## 1. Phân bố đối tượng nhận thư",
    ]
    for cat, cnt in categories.most_common():
        lines_out.append(f"- **{cat}:** {cnt} thư")

    lines_out.extend(["", "## 2. Câu mở đầu thường dùng (Top 10)"])
    for op, cnt in openings.most_common(10):
        lines_out.append(f"- ({cnt} lần) `{op}`")

    lines_out.extend(["", "## 3. Câu kết / Chữ ký thường dùng (Top 10)"])
    for cl, cnt in closings.most_common(10):
        lines_out.append(f"- ({cnt} lần) `{cl}`")

    lines_out.extend(["", "## 4. Mẫu thư thực tế tiêu biểu theo từng nhóm"])
    for cat, samples in samples_by_cat.items():
        lines_out.append(f"\n### {cat}")
        for idx, s in enumerate(samples, 1):
            body_preview = s["body"][:600].strip()
            if len(s["body"]) > 600:
                body_preview += "\n..."
            lines_out.extend(
                [
                    f"**Mẫu {idx}:** `{s.get('subject', '')}` *(Gửi tới: {s.get('to_raw', '')[:80]})*",
                    "```text",
                    body_preview,
                    "```",
                ]
            )

    return "\n".join(lines_out) + "\n"


def sync_all_sent(max_pages: int = 0, max_messages: int = 0) -> None:
    load_env_file(PLUGIN_ROOT / ".env")
    username = os.environ.get("VAECO_USER", "").strip()
    password = os.environ.get("VAECO_PASS", "").strip()
    session_file = PLUGIN_ROOT / ".vaeco_session.json"

    existing_msgs: dict[str, dict[str, Any]] = {}
    if DEFAULT_SENT_PATH.exists():
        try:
            old_data = json.loads(DEFAULT_SENT_PATH.read_text(encoding="utf-8"))
            for m in old_data.get("messages", []):
                key = f"{m.get('sent_at', '')}||{m.get('subject', '')}"
                existing_msgs[key] = m
        except Exception:
            pass

    with sync_playwright() as p:
        browser, context, page = ensure_logged_in(
            p, username=username, password=password, session_file=session_file, headless=False
        )
        try:
            page.goto(SENT_LIST_URL, wait_until="domcontentloaded", timeout=30000)
            first_html = page.content()
            first_items, total_pages = _parse_sent_list_page(first_html)

            if max_pages > 0:
                total_pages = min(total_pages, max_pages)

            print(f"Phát hiện {total_pages} trang Thư đã gửi. Đang quét danh sách...")
            all_rows = list(first_items)

            # Tải các trang còn lại theo từng batch 10 trang
            remaining_urls = [f"{SENT_LIST_URL}?viewpage={pg}" for pg in range(2, total_pages + 1)]
            for i in range(0, len(remaining_urls), 10):
                batch_urls = remaining_urls[i : i + 10]
                htmls = _fetch_html_batch(page, batch_urls)
                for h in htmls:
                    rows, _ = _parse_sent_list_page(h)
                    all_rows.extend(rows)
                print(f"  Đã quét trang {min(i + 11, total_pages)}/{total_pages} ({len(all_rows)} dòng)...")

            # Lọc các thư duy nhất theo (ngày giờ + tiêu đề) để tránh tải trùng khi gửi nhiều người
            unique_by_key: dict[str, dict[str, str]] = {}
            for r in all_rows:
                # Ngày giờ trên danh sách dạng '27/11/2026 14:14', giữ key ổn định
                key = f"{r['timestamp']}||{r['subject']}"
                if key not in unique_by_key:
                    unique_by_key[key] = r

            unique_list = list(unique_by_key.values())
            if max_messages > 0:
                unique_list = unique_list[:max_messages]

            # Chỉ tải sentview.asp cho các thư chưa có trong cache
            existing_ids = {m.get("id") for m in existing_msgs.values() if m.get("id")}
            to_fetch = [r for r in unique_list if r["id"] not in existing_ids]
            print(f"Tổng cộng {len(unique_list)} thư duy nhất. Cần tải chi tiết {len(to_fetch)} thư mới...")

            fetched_details: list[dict[str, Any]] = list(existing_msgs.values())
            for i in range(0, len(to_fetch), 15):
                batch = to_fetch[i : i + 15]
                urls = [f"{SENT_VIEW_URL}?Id={r['id']}" for r in batch]
                htmls = _fetch_html_batch(page, urls)
                for r, h in zip(batch, htmls):
                    detail = _parse_sent_detail(h, r["id"])
                    if not detail.get("subject"):
                        detail["subject"] = r["subject"]
                    fetched_details.append(detail)
                print(f"  Đã tải chi tiết {min(i + 15, len(to_fetch))}/{len(to_fetch)} thư...")

            context.storage_state(path=str(session_file))
        finally:
            browser.close()

    # Loại trùng một lần nữa theo id
    by_id: dict[str, dict[str, Any]] = {}
    for m in fetched_details:
        if m.get("id"):
            by_id[m["id"]] = m
    final_messages = list(by_id.values())

    DEFAULT_SENT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_SENT_PATH.write_text(
        json.dumps(
            {
                "last_synced": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
                "total_messages": len(final_messages),
                "messages": final_messages,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    contacts_data = load_contacts()
    profile_md = generate_style_profile(final_messages, contacts_data)
    DEFAULT_STYLE_PATH.write_text(profile_md, encoding="utf-8")

    print(f"[OK] Đã lưu {len(final_messages)} thư vào: {DEFAULT_SENT_PATH}")
    print(f"[OK] Đã cập nhật hồ sơ văn phong tại: {DEFAULT_STYLE_PATH}")


def reanalyze_from_cache() -> None:
    """Phân tích lại style_profile.md từ sent_messages.json hiện có (không cần tải lại từ Portal)."""
    if not DEFAULT_SENT_PATH.exists():
        raise FileNotFoundError(f"Chưa có file dữ liệu {DEFAULT_SENT_PATH}. Hãy chạy sync không có --reanalyze trước.")
    data = json.loads(DEFAULT_SENT_PATH.read_text(encoding="utf-8"))
    messages = data.get("messages", [])
    contacts_data = load_contacts()
    profile_md = generate_style_profile(messages, contacts_data)
    DEFAULT_STYLE_PATH.write_text(profile_md, encoding="utf-8")
    print(f"[OK] Đã phân tích lại và cập nhật hồ sơ văn phong tại: {DEFAULT_STYLE_PATH}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Kéo toàn bộ Thư đã gửi từ Portal VAECO và phân tích văn phong.")
    parser.add_argument("--max-pages", type=int, default=0, help="Giới hạn số trang quét (0 = toàn bộ)")
    parser.add_argument("--max-messages", type=int, default=0, help="Giới hạn số thư tải chi tiết (0 = toàn bộ)")
    parser.add_argument("--reanalyze", action="store_true", help="Phân tích lại từ sent_messages.json hiện có")
    args = parser.parse_args()

    try:
        if args.reanalyze:
            reanalyze_from_cache()
        else:
            sync_all_sent(max_pages=args.max_pages, max_messages=args.max_messages)
        return 0
    except Exception as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
