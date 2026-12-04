"""CLI hỗ trợ tra cứu danh bạ, soạn và điền sẵn thư nội bộ trên Portal VAECO."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from contacts_manager import (
    DEFAULT_CONTACTS_PATH,
    load_contacts,
    merge_synced_contacts,
    resolve_recipients,
    save_contacts,
    search_contacts,
)
from portal_client import (
    ensure_logged_in,
    fetch_directory_from_portal,
    find_project_root,
    load_env_file,
    open_compose_and_fill,
)
from playwright.sync_api import sync_playwright

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


def _get_runtime_config() -> tuple[str, str, Path]:
    """Đọc cấu hình đăng nhập từ .env và xác định đường dẫn lưu session."""
    script_dir = Path(__file__).resolve().parent
    project_root = find_project_root(script_dir)
    load_env_file(project_root / ".env")
    load_env_file(Path.cwd() / ".env")

    username = os.environ.get("VAECO_USER", "").strip()
    password = os.environ.get("VAECO_PASS", "").strip()
    session_file = project_root / ".vaeco_session.json"
    return username, password, session_file


def cmd_send(args: argparse.Namespace) -> int:
    username, password, session_file = _get_runtime_config()
    contacts_path = Path(args.contacts) if args.contacts else DEFAULT_CONTACTS_PATH
    contacts_data = load_contacts(contacts_path)

    resolved_list = resolve_recipients(contacts_data, args.to)
    if not resolved_list:
        print("[LỖI] Không xác định được người nhận hợp lệ.", file=sys.stderr)
        return 1
    to_str = ", ".join(resolved_list)

    if args.body_file:
        body_path = Path(args.body_file)
        if not body_path.is_file():
            print(f"[LỖI] Không tìm thấy file nội dung: {body_path}", file=sys.stderr)
            return 1
        body_text = body_path.read_text(encoding="utf-8")
    else:
        body_text = (args.body or "").replace("\\n", "\n")

    attach_files = [Path(f) for f in (args.file or [])]

    open_compose_and_fill(
        username=username,
        password=password,
        session_file=session_file,
        to_str=to_str,
        subject=args.subject,
        body=body_text,
        files=attach_files,
        auto_send=args.auto_send,
    )
    return 0


def cmd_sync_contacts(args: argparse.Namespace) -> int:
    username, password, session_file = _get_runtime_config()
    contacts_path = Path(args.contacts) if args.contacts else DEFAULT_CONTACTS_PATH

    print("Đang đồng bộ danh sách cán bộ và nhóm từ Portal VAECO...")
    people, groups = fetch_directory_from_portal(
        username=username, password=password, session_file=session_file
    )
    existing = load_contacts(contacts_path)
    merged = merge_synced_contacts(existing, people=people, groups=groups)
    save_contacts(merged, contacts_path)

    print(
        f"[OK] Đã đồng bộ {merged['meta']['total_people']} nhân sự "
        f"và {merged['meta']['total_groups']} nhóm vào: {contacts_path}"
    )
    return 0


def cmd_find_contact(args: argparse.Namespace) -> int:
    contacts_path = Path(args.contacts) if args.contacts else DEFAULT_CONTACTS_PATH
    data = load_contacts(contacts_path)
    results = search_contacts(data, args.query, limit=args.limit)

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0

    if results["custom_groups"]:
        print("=== NHÓM TÙY CHỈNH (custom_groups) ===")
        for cg in results["custom_groups"]:
            members = ", ".join(cg.get("members", []))
            print(f"  - {cg['name']}: {cg.get('description', '')} -> [{members}]")

    if results["groups"]:
        print("=== NHÓM PORTAL ===")
        for g in results["groups"]:
            print(f"  - {g['portal_tag']}  ({g.get('description', '')})")

    if results["people"]:
        print("=== CÁN BỘ / NHÂN VIÊN ===")
        for p in results["people"]:
            unit = " / ".join(x for x in [p.get("department", ""), p.get("sub_unit", "")] if x)
            print(f"  - {p['username']:<20} | {p['full_name']:<25} | {p.get('emp_id', ''):<9} | {unit}")

    if not any(results.values()):
        print(f"Không tìm thấy kết quả nào khớp với '{args.query}'.")
        if data.get("meta", {}).get("total_people", 0) == 0:
            print("Gợi ý: Hãy chạy lệnh 'sync-contacts' để tải danh bạ từ Portal về trước.")
    return 0


def cmd_test_login(_: argparse.Namespace) -> int:
    username, password, session_file = _get_runtime_config()
    with sync_playwright() as p:
        browser, _, _ = ensure_logged_in(
            p, username=username, password=password, session_file=session_file, headless=False
        )
        browser.close()
    print(f"[OK] Đăng nhập thành công với tài khoản '{username}'. Session đã lưu tại {session_file}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vaeco_msg",
        description="CLI soạn và điền sẵn thư nội bộ trên Portal VAECO.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # send
    p_send = sub.add_parser("send", help="Điền sẵn thư trên Portal và mở trình duyệt chờ duyệt")
    p_send.add_argument("--to", required=True, action="append", help="Người nhận, [nhóm] hoặc alias (có thể truyền nhiều lần hoặc cách nhau bởi dấu phẩy)")
    p_send.add_argument("--subject", required=True, help="Tiêu đề thư")
    p_send.add_argument("--body", default="", help="Nội dung thư")
    p_send.add_argument("--body-file", help="Đọc nội dung thư từ file text/markdown")
    p_send.add_argument("--file", action="append", help="Đường dẫn file đính kèm (có thể truyền nhiều lần)")
    p_send.add_argument("--auto-send", action="store_true", help="Tự động bấm 'Gửi đi' (mặc định là dừng chờ duyệt)")
    p_send.add_argument("--contacts", help="Đường dẫn file contacts.json tùy chọn")
    p_send.set_defaults(func=cmd_send)

    # sync-contacts
    p_sync = sub.add_parser("sync-contacts", help="Đồng bộ danh sách nhân sự và nhóm từ Portal về contacts.json")
    p_sync.add_argument("--contacts", help="Đường dẫn file contacts.json tùy chọn")
    p_sync.set_defaults(func=cmd_sync_contacts)

    # find-contact
    p_find = sub.add_parser("find-contact", help="Tìm kiếm nhân sự, đơn vị hoặc nhóm trong contacts.json")
    p_find.add_argument("query", help="Từ khóa tìm kiếm (họ tên, username, mã NV, đơn vị, nhóm)")
    p_find.add_argument("--limit", type=int, default=20, help="Số lượng kết quả tối đa")
    p_find.add_argument("--json", action="store_true", help="Xuất kết quả dạng JSON")
    p_find.add_argument("--contacts", help="Đường dẫn file contacts.json tùy chọn")
    p_find.set_defaults(func=cmd_find_contact)

    # test-login
    p_login = sub.add_parser("test-login", help="Kiểm tra đăng nhập và lưu session")
    p_login.set_defaults(func=cmd_test_login)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
