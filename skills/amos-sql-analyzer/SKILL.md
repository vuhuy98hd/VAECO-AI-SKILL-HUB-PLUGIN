---
name: amos-sql-analyzer
description: Reverse-engineer AMOS SQL trace logs exported from APN 8 (.xlsx/.xls/.csv) using the 2,781-table AMOS Data Dictionary (amos_schema.db) and VAECO Data Structure Manual to uncover the Anchor/Fact table, table join lineage, and schema data gotchas into a single unified interactive HTML report with bundled Archify ERD architecture. Use when the user uploads an APN 8 SQL log file or asks to reverse-engineer AMOS database table relationships, lineage, or schema gotchas.
---

# AMOS SQL & APN 8 Trace Analyzer (v5.0)

Bộ kỹ năng tự động hóa dịch ngược tệp trace log SQL xuất từ **AMOS APN 8** (`.xlsx`, `.xls`, `.csv`), kết hợp từ điển cơ sở dữ liệu **2.781 bảng AMOS** (`amos_schema.db`) và **Cẩm nang Kiến trúc Dữ liệu VAECO** (`vaeco_data_structure_manual.md`) để xuất ra **01 tệp HTML báo cáo duy nhất** tích hợp sơ đồ tương tác **Archify ERD** (đã nhúng sẵn trong `resources/archify/`).

---

## 1. Mục Tiêu & Cấu Trúc Báo Cáo Tinh Gọn

Skill tập trung vào giá trị cốt lõi (không sinh câu lệnh SQL dài dòng), cung cấp báo cáo ngắn gọn gồm 2 phần:

```text
1/ AMOS data Architecture: <Tên_Bảng_Gốc_Anchor>
   - Tích hợp trực tiếp sơ đồ kiến trúc ERD tương tác (Archify Canvas nhúng sẵn)
   - Trực quan hóa các thực thể bảng tham chiếu, khóa [P]/[I], kiểu dữ liệu DATE_INT/TIMI và đường nối quan hệ

2/ Diễn giải ngắn gọn logic:
   - Bảng gốc (Anchor / Core Fact) & bộ lọc khởi tạo từ giao diện
   - Chuỗi mắt xích liên kết (Join Lineage): Chặng A.khóa ➔ B.khóa (1:1, 1:N, N:1)
   - 3 quy tắc SQL sống còn:
     + Chống nhân dòng Cartesian 1:N: Gom nhóm pre-aggregate (STRING_AGG, COUNT)
     + Mốc ngày Epoch 1971: DATE '1971-12-31' + <cột_ngay>
     + Lọc xóa mềm Soft-Delete: status <> 9
```

---

## 2. Kho Tri Thức Tích Hợp (Schema DB & VAECO Manual)

`amos-sql-analyzer` tích hợp sẵn 2 nguồn tri thức nền tảng của AMOS VAECO:
1. **`resources/amos_schema.db`** *(2.781 bảng, 34.172 cột)*: Tự động được `apn8_analyzer.py` truy vấn khi phân tích trace log để xác định chính xác Khóa chính `[P]`, Khóa ngoại `[I]`, cột ngày `DATE`/`DATE_INT`, cột giờ `TIME`/`TIMI` và mô tả nghiệp vụ bảng.
2. **`references/vaeco_data_structure_manual.md`** *(33 phân hệ nghiệp vụ)*, **`references/amos_core_tables.md`**, **`references/amos_data_conventions.md`**, **`references/amos_schema_rules.md`**, và **`references/catalog.json`**.

### Công cụ tra cứu nhanh CLI (`scripts/schema_search.py`)
Khi cần giải thích sâu hơn về nghiệp vụ một bảng hoặc phân hệ khi viết phần diễn giải:
```powershell
# Tra cứu cấu trúc bảng và khóa [P]/[I] (< 5ms):
python scripts/schema_search.py -t wp_header -k

# Tìm bảng/cột theo từ khóa:
python scripts/schema_search.py -s workpackage

# Tra cứu hướng dẫn nghiệp vụ từ Cẩm nang VAECO:
python scripts/schema_search.py -v "work package"
```

---

## 3. Luồng Xử Lý Của Skill (Archify Workflow)

```text
[User Log File] ➔ [Chrono Log Parser] ➔ [Anchor & Schema DB Discovery] ➔ [Lineage & Gotchas] ➔ [Bundled Archify ERD Engine] ➔ [Master HTML Report]
```

- **Sơ đồ Workflow chi tiết**:
  - Trình duyệt tương tác: [resources/skill_workflow.html](resources/skill_workflow.html)
  - Vector SVG (Light): [resources/skill_workflow-light.svg](resources/skill_workflow-light.svg)
  - Vector SVG (Dark): [resources/skill_workflow-dark.svg](resources/skill_workflow-dark.svg)
  - Định nghĩa IR: [resources/skill_workflow.workflow.json](resources/skill_workflow.workflow.json)

---

## 4. Hướng Dẫn Thực Thi Cho Trợ Lý (Agent Procedure)

Khi người dùng gửi hoặc yêu cầu phân tích một tệp log APN 8:

### Bước 1: Chạy công cụ phân tích Python
Chạy script `apn8_analyzer.py` (tại thư mục `scripts/` của skill):
```powershell
python "<đường_dẫn_skill>/scripts/apn8_analyzer.py" -i "<đường_dẫn_tệp_log>" -o "output/<tên_tệp_log>"
```
*(Hoặc người dùng kéo thả file trực tiếp vào `scripts/run_analyzer.bat`).*

### Bước 2: Kiểm tra kết quả tạo ra trong thư mục output
Script sẽ tự động tạo trong thư mục đích:
- `<tên_file_log>_analysis_report.html`: Báo cáo HTML duy nhất tích hợp ERD và diễn giải logic.
- `<tên_file_log>_interactive_architecture.html`: Sơ đồ Archify ERD độc lập (kèm `-light.svg`, `-dark.svg`).
- `<tên_file_log>_architecture.png`: Ảnh PNG tĩnh.
- `<tên_file_log>_metadata.json`: Metadata kỹ thuật (danh sách bảng active/empty, anchor table, bộ lọc gốc).

### Bước 3: Bổ sung ngữ cảnh nghiệp vụ (nếu cần) & Phản hồi tinh gọn
- Nếu bảng gốc hoặc chặng liên kết cần diễn giải thêm ý nghĩa nghiệp vụ, chạy `scripts/schema_search.py -t <bảng> -k` hoặc `-v "<từ_khóa>"`.
- Phản hồi trực tiếp cho người dùng theo đúng format:
  1. **1/ AMOS Data Architecture: `<ANCHOR_TABLE>`** kèm link mở báo cáo HTML và sơ đồ Archify.
  2. **2/ Diễn giải ngắn gọn logic**:
     - Bảng gốc, khóa chính & bộ lọc khởi tạo.
     - Các chặng liên kết chính (`A` ➔ `B`).
     - 3 lưu ý SQL sống còn (chống nhân dòng 1:N, mốc ngày 1971, xóa mềm `status <> 9`).
