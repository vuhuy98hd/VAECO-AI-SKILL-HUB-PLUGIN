"""
diff_checker.py - Module đối soát tự động Cell-by-Cell giữa 2 file Excel
Sử dụng trong Trạm 3 (AI QA) của Master Skill auto-skill-factory.
"""

import sys
import os
import argparse
import json
import math
from typing import Dict, List, Any, Tuple

# Đảm bảo mã hóa UTF-8 trên Windows console
if sys.platform == "win32":
    import io
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "buffer"):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

try:
    import openpyxl
except ImportError:
    print("Vui lòng cài đặt thư viện openpyxl: pip install openpyxl", file=sys.stderr)
    sys.exit(1)


def compare_cells(val1: Any, val2: Any, tolerance: float = 1e-4) -> bool:
    """So sánh 2 giá trị ô, hỗ trợ dung sai số thực."""
    if val1 is None and val2 is None:
        return True
    if val1 is None or val2 is None:
        # Nếu một bên là chuỗi rỗng và bên kia là None thì coi như bằng nhau
        if (val1 is None and str(val2).strip() == "") or (val2 is None and str(val1).strip() == ""):
            return True
        return False

    # So sánh dạng số
    if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
        if math.isnan(val1) and math.isnan(val2):
            return True
        return abs(val1 - val2) <= tolerance

    # Thử ép kiểu số nếu là string
    try:
        f1 = float(str(val1).replace(",", "").strip())
        f2 = float(str(val2).replace(",", "").strip())
        return abs(f1 - f2) <= tolerance
    except (ValueError, TypeError):
        pass

    # So sánh chuỗi (bỏ qua khoảng trắng thừa)
    s1 = str(val1).strip()
    s2 = str(val2).strip()
    return s1 == s2


def diff_excel(
    file_expected: str,
    file_actual: str,
    sheet_name: str = None,
    tolerance: float = 1e-4,
    max_mismatches: int = 50
) -> Dict[str, Any]:
    """
    So sánh từng ô giữa file mong đợi (Output gốc) và file thực tế (Output sinh ra).
    """
    if not os.path.exists(file_expected):
        raise FileNotFoundError(f"Không tìm thấy file mong đợi (expected): {file_expected}")
    if not os.path.exists(file_actual):
        raise FileNotFoundError(f"Không tìm thấy file thực tế (actual): {file_actual}")

    wb_exp = openpyxl.load_workbook(file_expected, data_only=False)
    wb_act = openpyxl.load_workbook(file_actual, data_only=False)

    sheets_to_compare = [sheet_name] if sheet_name else wb_exp.sheetnames

    total_cells = 0
    matched_cells = 0
    mismatches: List[Dict[str, Any]] = []

    for s_name in sheets_to_compare:
        if s_name not in wb_act.sheetnames:
            mismatches.append({
                "sheet": s_name,
                "cell": "SHEET",
                "expected": f"Sheet '{s_name}' tồn tại",
                "actual": "Sheet bị thiếu",
                "type": "missing_sheet"
            })
            continue

        ws_exp = wb_exp[s_name]
        ws_act = wb_act[s_name]

        max_row = max(ws_exp.max_row, ws_act.max_row)
        max_col = max(ws_exp.max_column, ws_act.max_column)

        for r in range(1, max_row + 1):
            for c in range(1, max_col + 1):
                cell_exp = ws_exp.cell(row=r, column=c)
                cell_act = ws_act.cell(row=r, column=c)

                val_exp = cell_exp.value
                val_act = cell_act.value

                # Bỏ qua nếu cả 2 đều rỗng hoàn toàn
                if val_exp is None and val_act is None:
                    continue

                total_cells += 1
                is_match = compare_cells(val_exp, val_act, tolerance)

                if is_match:
                    matched_cells += 1
                else:
                    if len(mismatches) < max_mismatches:
                        mismatches.append({
                            "sheet": s_name,
                            "cell": f"{openpyxl.utils.get_column_letter(c)}{r}",
                            "expected": str(val_exp) if val_exp is not None else "[TRỐNG]",
                            "actual": str(val_act) if val_act is not None else "[TRỐNG]",
                            "type": "value_mismatch"
                        })

    match_rate = (matched_cells / total_cells * 100) if total_cells > 0 else 100.0

    return {
        "expected_file": file_expected,
        "actual_file": file_actual,
        "total_compared_cells": total_cells,
        "matched_cells": matched_cells,
        "mismatched_cells": len(mismatches),
        "match_rate_percent": round(match_rate, 2),
        "is_perfect_match": match_rate >= 100.0 and len(mismatches) == 0,
        "sample_mismatches": mismatches
    }


def main():
    parser = argparse.ArgumentParser(description="So sánh Cell-by-Cell giữa 2 file Excel")
    parser.add_argument("--expected", required=True, help="Đường dẫn file kết quả chuẩn gốc (Output mong đợi)")
    parser.add_argument("--actual", required=True, help="Đường dẫn file kết quả mới sinh ra bởi script")
    parser.add_argument("--sheet", default=None, help="Tên sheet cụ thể cần so sánh (mặc định so sánh tất cả)")
    parser.add_argument("--tolerance", type=float, default=1e-4, help="Dung sai số học (mặc định 0.0001)")
    parser.add_argument("--output", default=None, help="Đường dẫn file JSON ghi kết quả đối soát chi tiết")
    args = parser.parse_args()

    try:
        result = diff_excel(
            file_expected=args.expected,
            file_actual=args.actual,
            sheet_name=args.sheet,
            tolerance=args.tolerance
        )

        # In tóm tắt tiến trình qua stderr
        print(f"[Diff Check] Tổng số ô kiểm tra: {result['total_compared_cells']}", file=sys.stderr)
        print(f"[Diff Check] Số ô trùng khớp: {result['matched_cells']}", file=sys.stderr)
        print(f"[Diff Check] Tỷ lệ trùng khớp: {result['match_rate_percent']}%", file=sys.stderr)

        if result["is_perfect_match"]:
            print(">>> KẾT QUẢ: TRÙNG KHỚP 100% TUYỆT ĐỐI! KHÔNG CÓ SAI LỆCH.", file=sys.stderr)
        else:
            print(f">>> CẢNH BÁO: Phát hiện {result['mismatched_cells']} ô bị sai lệch!", file=sys.stderr)
            for m in result["sample_mismatches"][:5]:
                print(f"  - Sheet '{m['sheet']}', Ô {m['cell']}: Mong đợi '{m['expected']}' vs Thực tế '{m['actual']}'", file=sys.stderr)

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(f"[Diff Check] Đã ghi log chi tiết vào: {args.output}", file=sys.stderr)

        sys.exit(0 if result["is_perfect_match"] else 1)

    except Exception as e:
        print(f"[Diff Check LỖI]: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
