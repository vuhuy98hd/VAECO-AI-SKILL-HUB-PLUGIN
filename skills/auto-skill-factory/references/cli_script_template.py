"""
cli_script_template.py - Mẫu Python CLI Script Chuẩn Doanh Nghiệp
Áp dụng cho mọi Script sinh ra từ Dây Chuyền Số Hóa (Trạm 3).

Nguyên tắc bắt buộc:
1. Sử dụng argparse với subcommands tường minh.
2. Không sử dụng tham số ngầm định (No silent defaults) cho dữ liệu nhạy cảm.
3. Toàn bộ kết quả ghi ra file (--output).
4. Thông báo tiến trình in ra stderr (không in ra stdout).
5. Bắt lỗi ngoại lệ và trả về exit code 1 khi có sự cố.
6. Hỗ trợ cơ chế khóa file (File Lock) khi thao tác trên ổ mạng.
"""

import sys
import os
import argparse
import time
from typing import Optional

# Đảm bảo mã hóa UTF-8 trên Windows console
if sys.platform == "win32":
    import io
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "buffer"):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


class FileLock:
    """Khóa tệp đơn giản để đảm bảo an toàn truy cập file trên thư mục mạng LAN."""
    def __init__(self, filepath: str, timeout: int = 10):
        self.lock_file = f"{filepath}.lock"
        self.timeout = timeout

    def __enter__(self):
        start_time = time.time()
        while os.path.exists(self.lock_file):
            if time.time() - start_time > self.timeout:
                raise TimeoutError(f"Không thể khóa file do file đang được sử dụng bởi tiến trình khác: {self.lock_file}")
            time.sleep(0.5)
        try:
            with open(self.lock_file, "w") as f:
                f.write(str(os.getpid()))
        except Exception as e:
            raise PermissionError(f"Không thể tạo lock file: {e}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if os.path.exists(self.lock_file):
            try:
                os.remove(self.lock_file)
            except Exception:
                pass


def process_business_logic(input_path: str, output_path: str, template_path: Optional[str] = None):
    """Hàm xử lý nghiệp vụ chính."""
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file nguồn đầu vào: {input_path}")

    print(f"[*] Bắt đầu đọc dữ liệu từ: {input_path}", file=sys.stderr)
    
    # 1. Đọc và lọc dữ liệu thô (Strict Rules)
    # Ví dụ: df = pd.read_excel(input_path) ...
    
    print("[*] Đang áp dụng quy tắc nghiệp vụ và tính toán...", file=sys.stderr)
    
    # 2. Khóa file và ghi dữ liệu vào Template đích (Golden Template)
    with FileLock(output_path):
        # Ví dụ: wb = openpyxl.load_workbook(template_path)
        # Điền dữ liệu vào đúng ô, giữ nguyên công thức SUM...
        # wb.save(output_path)
        pass

    print(f"[+] Thành công! Kết quả đã ghi ra file: {output_path}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Mô tả công cụ nghiệp vụ...")
    subparsers = parser.add_subparsers(dest="command", required=True, help="Các lệnh nghiệp vụ hỗ trợ")

    # Lệnh: process
    cmd_process = subparsers.add_parser("process", help="Thực thi quy trình tổng hợp / báo cáo")
    cmd_process.add_argument("--input", required=True, help="Đường dẫn file Excel đầu vào (bắt buộc)")
    cmd_process.add_argument("--output", required=True, help="Đường dẫn file Excel kết quả xuất ra (bắt buộc)")
    cmd_process.add_argument("--template", default=None, help="Đường dẫn file biểu mẫu chuẩn (nếu có)")

    args = parser.parse_args()

    try:
        if args.command == "process":
            process_business_logic(
                input_path=args.input,
                output_path=args.output,
                template_path=args.template
            )
        sys.exit(0)
    except Exception as e:
        print(f"[LỖI THỰC THI]: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
