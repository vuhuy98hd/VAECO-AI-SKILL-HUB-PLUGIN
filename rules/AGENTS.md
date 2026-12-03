# Quy Chuẩn Tổ Chuyển Đổi Số & Nhóm AI VAECO

Quy tắc này áp dụng cho toàn bộ các tác vụ phát triển công cụ AI, trích xuất dữ liệu lớn, viết mã SQL AMOS và các giải pháp tự động hóa thuộc Tổ Chuyển đổi số (CĐS) và Nhóm AI Công ty VAECO.

---

## 1. Nguyên Tắc An Toàn & Bảo Mật Dữ Liệu
- **Bảo mật cơ sở dữ liệu AMOS**: Chỉ sinh các câu lệnh truy vấn đọc (`SELECT`), tuyệt đối không tự ý sinh câu lệnh ghi/sửa/xóa (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`) trực tiếp vào database AMOS production trừ khi có yêu cầu phê duyệt đặc biệt.
- **Bảo mật thông tin nội bộ**: Không đưa thông tin nhạy cảm (thông tin khách hàng, cấu hình tài khoản mật khẩu, dữ liệu bảo mật cấp cao) vào các mô hình AI bên ngoài.

---

## 2. Quy Chuẩn Phân Tích Trace Log & Kiến Trúc SQL AMOS (PostgreSQL)
- **Phân tích động qua `amos-sql-analyzer`**: Dịch ngược trace log APN 8 (`.xlsx`, `.xls`, `.csv`) để xác định Bảng gốc (Anchor Table), chuỗi Join Lineage và các quy tắc dữ liệu, tránh nhân dòng (1:N Cartesian product) bằng pre-aggregation (`STRING_AGG`, `COUNT`).
- **Quy chuẩn thời gian & kiểu dữ liệu AMOS**:
  - Chuyển đổi chuẩn ngày tháng integer (`DATE` / `DATE_INT`): AMOS neo mốc `1971-12-31`. Dùng công thức `DATE '1971-12-31' + <cột_ngay>` để hiển thị đúng ngày thực tế.
  - Xử lý thời gian integer/decimal (`TIME` / `TIMI`): Chuyển đổi phút/ms sang định dạng chuẩn `HH24:MI`.
- **Quy tắc Soft-Delete**: Luôn kiểm tra và lọc bỏ các bản ghi đã xóa mềm trong AMOS bằng điều kiện `status <> 9` hoặc điều kiện tương đương theo từng bảng.
- **Đối chiếu Schema**: Tra cứu chính xác tên bảng, tên cột và khóa liên kết `[P]` (Primary Key), `[I]` (Foreign Key) qua `amos_schema.db` / công cụ `schema_search.py` và cẩm nang `vaeco_data_structure_manual.md`.

---

## 3. Quy Chuẩn Mở Rộng & Thêm Skills Mới
- **Bắt buộc hỏi ý kiến người dùng và chỉ định plugin đích trước khi thêm skill mới**: Trước khi tạo mới, tích hợp hoặc bổ sung bất kỳ kỹ năng (skill) nào, trợ lý/AI **BẮT BUỘC phải hỏi ý kiến người dùng và chỉ được thực hiện khi có sự đồng ý/xác nhận từ người dùng**.
- **Xác định rõ plugin đích**: AI phải luôn hỏi rõ người dùng muốn thêm skill mới này vào plugin nào:
  + `vaeco-citpd-plugin`: Kỹ thuật nội thất máy bay (CiTPD).
  + `vaeco-ai-skill-plugin`: Tổ Chuyển đổi số & Nhóm AI.
- **Khi đề xuất skill mới, cần trình bày rõ**:
  1. Tên skill và mục đích/nghiệp vụ kỹ thuật hỗ trợ.
  2. Plugin đích được đề xuất/chọn để đặt skill.
  3. Cấu trúc thư mục, scripts và tài liệu dự kiến.
  4. Lý do cần bổ sung thay vì cập nhật skill hiện có.
- Tuyệt đối không tự ý tạo thư mục skill hoặc sửa file cấu hình plugin khi chưa có xác nhận từ người dùng.
