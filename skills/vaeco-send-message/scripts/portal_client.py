"""Playwright client tương tác với Portal VAECO (https://portal.vaeco.com.vn)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup
from playwright.sync_api import BrowserContext, Frame, Page, Playwright, sync_playwright

BASE_URL = "https://portal.vaeco.com.vn"
LOGIN_URL = f"{BASE_URL}/en/index.htm"
PORTAL_INDEX_URL = f"{BASE_URL}/portal/index.asp"
NEW_MSG_URL = f"{BASE_URL}/portal/message/newmsg.asp"
USERLIST_URL = f"{BASE_URL}/portal/userlist.asp"


def load_env_file(env_path: Path) -> None:
    """Đọc file .env đơn giản vào os.environ nếu biến chưa tồn tại."""
    if not env_path.exists():
        return
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(env_path, override=False)
        return
    except ImportError:
        pass

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)


def find_project_root(start: Path) -> Path:
    """Tìm thư mục gốc dự án (chứa .env hoặc plugin.json)."""
    for parent in [start, *start.parents]:
        if (parent / ".env").exists() or (parent / "plugin.json").exists():
            return parent
    return start


def _find_frame_with_selector(page: Page, selector: str, timeout_ms: int = 5000) -> Frame | None:
    """Tìm frame (hoặc main_frame) chứa selector."""
    deadline = timeout_ms
    step = 250
    elapsed = 0
    while elapsed <= deadline:
        for frame in page.frames:
            try:
                if frame.locator(selector).count() > 0:
                    return frame
            except Exception:
                continue
        page.wait_for_timeout(step)
        elapsed += step
    return None


def _is_logged_in(page: Page) -> bool:
    """Kiểm tra trang hiện tại đã đăng nhập vào /portal/index.asp chưa."""
    if "/portal/" not in page.url:
        return False
    for frame in page.frames:
        try:
            text = frame.locator("body").inner_text(timeout=2000)
            if "Kính chào" in text or "Thư nội bộ" in text or "Đăng xuất" in text:
                return True
        except Exception:
            continue
    return False


def ensure_logged_in(
    p: Playwright,
    username: str,
    password: str,
    session_file: Path,
    headless: bool = False,
) -> tuple[Any, BrowserContext, Page]:
    """Khởi tạo trình duyệt, tái sử dụng session nếu còn hạn hoặc đăng nhập mới."""
    try:
        browser = p.chromium.launch(
            channel="msedge",
            headless=headless,
            args=["--start-maximized"],
        )
    except Exception:
        browser = p.chromium.launch(headless=headless, args=["--start-maximized"])
    context_kwargs: dict[str, Any] = {"no_viewport": True}
    if session_file.exists():
        context_kwargs["storage_state"] = str(session_file)

    context = browser.new_context(**context_kwargs)
    page = context.new_page()

    # Thử mở thẳng portal/index.asp bằng session cũ
    if session_file.exists():
        page.goto(PORTAL_INDEX_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(1200)
        if _is_logged_in(page):
            return browser, context, page

    # Cần đăng nhập lại
    if not username or not password:
        browser.close()
        raise RuntimeError(
            "Thiếu thông tin đăng nhập VAECO_USER / VAECO_PASS. "
            "Hãy cấu hình trong file .env hoặc biến môi trường."
        )

    page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=30000)
    login_frame = _find_frame_with_selector(page, 'input[type="password"]', timeout_ms=10000)
    if login_frame is None:
        browser.close()
        raise RuntimeError("Không tìm thấy form đăng nhập trên trang Portal VAECO.")

    login_frame.locator('input[type="text"]').first.fill(username)
    login_frame.locator('input[type="password"]').first.fill(password)
    login_frame.locator('input[type="submit"], button[type="submit"]').first.click()

    page.wait_for_url("**/portal/**", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)

    if not _is_logged_in(page):
        browser.close()
        raise RuntimeError("Đăng nhập Portal VAECO thất bại. Vui lòng kiểm tra lại tài khoản/mật khẩu.")

    session_file.parent.mkdir(parents=True, exist_ok=True)
    context.storage_state(path=str(session_file))
    return browser, context, page


def _get_main_frame(page: Page) -> Frame:
    """Lấy frame chính (mainFrame) trong frameset của Portal."""
    frame = page.frame(name="mainFrame")
    if frame is not None:
        return frame
    found = _find_frame_with_selector(page, 'textarea[name="txtTo"], a[href*="newmsg"]', timeout_ms=5000)
    if found is not None:
        return found
    return page.main_frame


def open_compose_and_fill(
    username: str,
    password: str,
    session_file: Path,
    to_str: str,
    subject: str,
    body: str,
    files: list[Path] | None = None,
    auto_send: bool = False,
) -> None:
    """Mở trình duyệt, đính kèm file (nếu có), điền sẵn thư và chờ duyệt hoặc gửi."""
    files = files or []
    for fpath in files:
        if not fpath.is_file():
            raise FileNotFoundError(f"Không tìm thấy file đính kèm: {fpath}")

    with sync_playwright() as p:
        browser, context, page = ensure_logged_in(
            p, username=username, password=password, session_file=session_file, headless=False
        )
        try:
            # Mở trang Gửi thư mới trong mainFrame
            main_frame = _get_main_frame(page)
            main_frame.goto(NEW_MSG_URL, wait_until="domcontentloaded", timeout=30000)
            main_frame.wait_for_selector('textarea[name="txtTo"]', timeout=15000)

            # Đính kèm file TRƯỚC khi điền nội dung (tránh mất dữ liệu qua query string của FAttach.asp)
            for fpath in files:
                attach_trigger = main_frame.locator('p[onclick*="FAttach.asp"]').first
                attach_trigger.click()

                main_frame.wait_for_selector('input[name="F1"]', timeout=15000)
                main_frame.set_input_files('input[name="F1"]', str(fpath.resolve()))
                main_frame.locator('input[name="B1"]').click()

                # Đợi upload xong và quay lại newmsg.asp
                main_frame.wait_for_selector('textarea[name="txtTo"]', timeout=60000)

            # Điền các trường thư
            main_frame.fill('textarea[name="txtTo"]', to_str)
            main_frame.fill('input[name="txtSubject"]', subject)
            main_frame.fill('textarea[name="txtNoidung"]', body)

            # Cập nhật lại session sau khi thao tác thành công
            context.storage_state(path=str(session_file))
            page.bring_to_front()

            if auto_send:
                main_frame.locator('input[name="cmdSend"]').click()
                page.wait_for_timeout(3000)
                print("[OK] Đã bấm 'Gửi đi' tự động.", flush=True)
            else:
                print("\n============================================================", flush=True)
                print("ĐÃ ĐIỀN SẴN THƯ TRÊN PORTAL VAECO - ĐANG CHỜ BẠN DUYỆT", flush=True)
                print(f"  - Gửi tới : {to_str}", flush=True)
                print(f"  - Tiêu đề : {subject}", flush=True)
                print(f"  - Đính kèm: {len(files)} file", flush=True)
                print("Vui lòng kiểm tra trực tiếp trên trình duyệt và bấm 'Gửi đi'.", flush=True)
                print("Đóng cửa sổ trình duyệt (hoặc nhấn Ctrl+C) để kết thúc.", flush=True)
                print("============================================================\n", flush=True)
                while not page.is_closed():
                    try:
                        page.wait_for_timeout(500)
                    except Exception:
                        break
        finally:
            try:
                browser.close()
            except Exception:
                pass


def fetch_directory_from_portal(
    username: str,
    password: str,
    session_file: Path,
) -> tuple[list[dict[str, str]], list[str]]:
    """Kéo danh sách tài khoản (userlist.asp) và danh sách nhóm (newmsg.asp) từ Portal."""
    with sync_playwright() as p:
        browser, context, page = ensure_logged_in(
            p, username=username, password=password, session_file=session_file, headless=False
        )
        try:
            # 1. Lấy userlist.asp qua trình duyệt (dùng trực tiếp Windows CA & session)
            page.goto(USERLIST_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_selector("table", timeout=30000)
            users_html = page.content()

            # 2. Lấy newmsg.asp để lấy danh sách nhóm
            page.goto(NEW_MSG_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_selector("select", timeout=15000)
            msg_html = page.content()

            context.storage_state(path=str(session_file))
        finally:
            browser.close()

    people = _parse_userlist_html(users_html)
    groups = _parse_groups_html(msg_html)
    return people, groups


def _parse_userlist_html(html: str) -> list[dict[str, str]]:
    """Phân tích bảng 5 cột trong userlist.asp."""
    soup = BeautifulSoup(html, "html.parser")
    people: list[dict[str, str]] = []
    seen: set[str] = set()

    for tr in soup.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) != 5:
            continue
        stt = tds[0].get_text(strip=True)
        if not stt.isdigit():
            continue

        username = tds[1].get_text(strip=True)
        if not username or username in seen:
            continue
        seen.add(username)

        full_name = tds[2].get_text(" ", strip=True)
        emp_id = tds[3].get_text(strip=True)

        # Cột Nơi công tác thường có tên Ban/Chi nhánh + thẻ <i> cho đơn vị con
        unit_cell = tds[4]
        italic = unit_cell.find("i")
        sub_unit = italic.get_text(" ", strip=True) if italic else ""
        if italic:
            italic.extract()
        department = unit_cell.get_text(" ", strip=True).strip(" /-")

        people.append(
            {
                "username": username,
                "full_name": full_name,
                "emp_id": emp_id,
                "department": department,
                "sub_unit": sub_unit,
            }
        )
    return people


def _parse_groups_html(html: str) -> list[str]:
    """Trích xuất danh sách nhóm từ select trong newmsg.asp."""
    soup = BeautifulSoup(html, "html.parser")
    groups: list[str] = []
    seen: set[str] = set()

    for select in soup.find_all("select"):
        sel_text = select.get_text(" ", strip=True)
        attrs_str = " ".join(str(v) for v in select.attrs.values())
        # Select nhóm thường có tên/sự kiện liên quan đến group hoặc chứa các tên có dấu gạch nối/gạch dưới
        is_group_select = (
            "nhom" in attrs_str.lower()
            or "group" in attrs_str.lower()
            or "citpd-" in sel_text.lower()
            or "bao_cao_" in sel_text.lower()
        )
        if not is_group_select:
            continue

        for opt in select.find_all("option"):
            val = (opt.get("value") or opt.get_text(strip=True)).strip()
            val = val.strip("[]")
            if val and val not in seen:
                seen.add(val)
                groups.append(val)

    return groups
