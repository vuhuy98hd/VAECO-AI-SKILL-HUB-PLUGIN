# VAECO AI & Digital Transformation Plugin (`vaeco-ai-skill-plugin`)

Plugin tích hợp các kỹ năng tự động hóa, trí tuệ nhân tạo (AI) và trích xuất dữ liệu lớn cho **Google Antigravity**, được phát triển chuyên biệt cho **Tổ Chuyển đổi số & Nhóm AI Công ty VAECO**.

---

## 📦 Danh Sách Kỹ Năng Tích Hợp

### 1. `viet-code-sql-amos`
- **Chức năng:**
  - Đóng vai trò **Trợ lý Chuyên gia Cơ sở dữ liệu AMOS** cho kỹ sư và thành viên Tổ CĐS/Nhóm AI VAECO.
  - Phân tích yêu cầu nghiệp vụ, đối chiếu dữ liệu Frontend (ảnh chụp lưới AMOS hoặc file Excel xuất từ AMOS như `Workorder Text Overview...xlsx`) và Live Log Console (ghi log APN 8) để **reverse-engineer (dịch ngược)** thành **01 câu lệnh SQL duy nhất (PostgreSQL)** chuẩn xác 100%.
  - Tích hợp sẵn 2 bộ tài liệu nền tảng bất biến:
    1. *Cẩm nang Kiến trúc Dữ liệu AMOS VAECO* (`vaeco_data_structure_manual.md`): bao phủ 33 phân hệ nghiệp vụ.
    2. *Từ điển Dữ liệu AMOS toàn diện* (`amos_schema.db` từ Swiss AviationSoftware): hơn 2.780 bảng, hàng chục nghìn trường dữ liệu, chuẩn khóa `[P]` (Primary Key) và `[I]` (Index/Foreign Key).
  - Tự động áp dụng chuẩn lưu trữ đặc thù AMOS: chuyển đổi ngày tháng integer (neo `1971-12-31`), giờ phút integer/decimal, loại trừ bản ghi xóa mềm `status <> 9`, join chuẩn xác.
- **Thư mục:** `skills/viet-code-sql-amos/`

---

## 💡 Mẫu Câu Lệnh Dán Nhanh Vào Antigravity

```text
Tôi có file log APN 8 và file Excel Workorder xuất từ AMOS trong thư mục [ĐƯỜNG_DẪN]. Hãy viết 1 câu lệnh SQL PostgreSQL trích xuất chuẩn xác dữ liệu này.
```

```text
Tra cứu cấu trúc bảng và khóa liên kết trong AMOS cho các bảng liên quan đến Work Package và Task Card.
```

```text
Viết câu lệnh SQL lấy toàn bộ Work Order đang mở của các tàu A321 kèm mô tả Text Header và thông tin Sign-off.
```

---

## 🛠️ Tra Cứu Nhanh Schema AMOS Bằng PowerShell

```powershell
# Tra cứu bảng theo từ khóa:
python "%USERPROFILE%\.gemini\config\plugins\vaeco-ai-skill-plugin\skills\viet-code-sql-amos\scripts\schema_search.py" -s "workorder"

# Tra cứu chi tiết một bảng cụ thể:
python "%USERPROFILE%\.gemini\config\plugins\vaeco-ai-skill-plugin\skills\viet-code-sql-amos\scripts\schema_search.py" -t wo_header

# Chỉ xem các khóa chính [P] và khóa ngoại [I]:
python "%USERPROFILE%\.gemini\config\plugins\vaeco-ai-skill-plugin\skills\viet-code-sql-amos\scripts\schema_search.py" -t wo_header -k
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

