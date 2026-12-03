# VAECO AI & Digital Transformation Plugin (`vaeco-ai-skill-plugin`)

Plugin tích hợp các kỹ năng tự động hóa, trí tuệ nhân tạo (AI) và trích xuất dữ liệu lớn cho **Google Antigravity**, được phát triển chuyên biệt cho **Tổ Chuyển đổi số & Nhóm AI Công ty VAECO**.

---

## 📦 Danh Sách Kỹ Năng Tích Hợp

### 1. `auto-skill-factory` (Master Meta-Skill)
- **Chức năng:**
  - **Nhà máy tự động hóa số hóa quy trình (Autonomous Skill Factory)** dành cho Tổ Chuyển đổi số & Nhóm AI.
  - Tự động chuyển đổi các nghiệp vụ thủ công (xử lý file Excel, báo cáo chuyên môn, tổng hợp số liệu hỏng hóc) thành một **Agent Skill độc lập, chuẩn hóa 100%**.
  - Quy trình 4 Trạm khép kín:
    1. *Trạm 1:* Tiếp nhận Cặp đối chứng (File Thô + File Kết Quả + Voice Note/Mô tả).
    2. *Trạm 2:* AI BA tự động dịch ngược logic, lập Data Mapping Matrix, phân loại Bước Cứng (Strict) vs Bước Mềm (Flexible) và tái sử dụng skills cũ.
    3. *Trạm 3:* AI Dev & QA tự động viết script CLI, khóa chặt Template gốc bảo toàn 100% công thức `SUM`, và chạy đối soát Cell-by-cell Diff Check đến khi 0% sai lệch.
    4. *Trạm 4:* AI Skill Ops tự động đóng gói `SKILL.md` (kèm mục Common Mistakes) và sinh file `.bat` 1-click bàn giao.
- **Thư mục:** `skills/auto-skill-factory/`

### 2. `amos-sql-analyzer`
- **Chức năng:**
  - Tự động hóa dịch ngược tệp trace log SQL xuất từ **AMOS APN 8** (`.xlsx`, `.xls`, `.csv`) để phát hiện **Bảng gốc (Anchor Fact)**, **Chuỗi mắt xích liên kết (Join Lineage)** và **3 bẫy SQL sống còn** (Cartesian 1:N, Epoch 1971-12-31, Soft-delete `status <> 9`).
  - Xuất **01 tệp HTML báo cáo duy nhất** tích hợp sơ đồ tương tác **Archify ERD** (được nhúng sẵn runtime trong skill) cùng ảnh PNG và Metadata JSON.
  - Tích hợp sẵn 2 bộ tri thức nền tảng AMOS VAECO:
    1. *Từ điển Dữ liệu AMOS toàn diện* (`amos_schema.db` biên dịch chuẩn từ Swiss AviationSoftware): **2.781 bảng, 34.172 cột**, chuẩn khóa `[P]` (Primary Key) và `[I]` (Index/Foreign Key), kiểu `DATE_INT`/`TIME`/`TIMI`.
    2. *Cẩm nang Kiến trúc Dữ liệu AMOS VAECO* (`vaeco_data_structure_manual.md`): bao phủ 33 phân hệ nghiệp vụ.
- **Thư mục:** `skills/amos-sql-analyzer/`

### 3. `find-skills`
- **Chức năng:**
  - Hỗ trợ tìm kiếm, đánh giá và cài đặt các agent skills từ hệ sinh thái mở `skills.sh` (`vercel-labs/skills`) thông qua công cụ dòng lệnh `npx skills` (`find`, `add`, `update`, `init`).
- **Thư mục:** `skills/find-skills/`

---

## 💡 Mẫu Câu Lệnh Dán Nhanh Vào Antigravity

```text
Tôi có file thô [FILE_THO.xlsx] và file kết quả báo cáo [FILE_OUTPUT.xlsx] trong thư mục [DUONG_DAN]. Hãy dùng skill auto-skill-factory để tự động phân tích và số hóa thành 1 Skill mới cho Tổ [TEN_TO].
```

```text
Tôi có file log APN 8 [TEN_FILE_LOG.xlsx] trong thư mục [DUONG_DAN]. Hãy dùng skill amos-sql-analyzer để phân tích kiến trúc bảng gốc, đường nối dữ liệu và xuất sơ đồ Archify ERD.
```

```text
Tra cứu cấu trúc bảng và khóa liên kết trong AMOS cho các bảng liên quan đến Work Package và Task Card.
```

---

## 🛠️ Tra Cứu Nhanh Schema AMOS Bằng PowerShell

```powershell
# Tra cứu bảng theo từ khóa:
python "%USERPROFILE%\.gemini\config\plugins\vaeco-ai-skill-plugin\skills\amos-sql-analyzer\scripts\schema_search.py" -s "workorder"

# Tra cứu chi tiết một bảng cụ thể:
python "%USERPROFILE%\.gemini\config\plugins\vaeco-ai-skill-plugin\skills\amos-sql-analyzer\scripts\schema_search.py" -t wo_header

# Chỉ xem các khóa chính [P] và khóa ngoại [I]:
python "%USERPROFILE%\.gemini\config\plugins\vaeco-ai-skill-plugin\skills\amos-sql-analyzer\scripts\schema_search.py" -t wo_header -k
```

---

## ⚠️ Quy Định Mở Rộng & Thêm Kỹ Năng Mới (Skills)

> [!IMPORTANT]
> **Nguyên tắc phê duyệt trước:** Trợ lý AI và các thành viên **BẮT BUỘC phải hỏi ý kiến người dùng và chỉ định rõ plugin đích (vaeco-citpd-plugin hay vaeco-ai-skill-plugin) trước khi thêm bất kỳ kỹ năng (skill) mới nào**.

---

## 🔄 Cài Đặt & Đồng Bộ Từ GitHub

```bash
git clone https://github.com/vuhuy98hd/VAECO-AI-SKILL-HUB-PLUGIN.git "%USERPROFILE%\.gemini\config\plugins\vaeco-ai-skill-plugin"
```

