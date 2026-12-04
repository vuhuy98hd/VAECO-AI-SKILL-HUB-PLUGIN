---
name: vaeco-message-writer
description: Soạn thảo Tiêu đề và Nội dung thư nội bộ chuẩn văn phong cá nhân của người dùng tại VAECO/CiTPD dựa trên dữ liệu Thư đã gửi thực tế từ Portal. Kích hoạt khi người dùng cần viết, trau chuốt hoặc tóm tắt nội dung thư trước khi chuyển sang vaeco-send-message để điền form chờ duyệt.
---

# VAECO Message Writer Skill

Kỹ năng này giúp AI Agent soạn thảo **Tiêu đề** và **Nội dung** thư nội bộ mang đúng giọng văn, cách xưng hô và thói quen trình bày thực tế của người dùng (`vuquanghuy`), được phân tích từ toàn bộ lịch sử **Thư đã gửi** trên Portal VAECO.

## Tài liệu & Công cụ liên quan

- **Hồ sơ văn phong cá nhân:** `skills/vaeco-message-writer/references/style_profile.md`
- **Dữ liệu thư đã gửi (local cache):** `skills/vaeco-message-writer/references/sent_messages.json`
- **Script đồng bộ & phân tích lại:** `skills/vaeco-message-writer/scripts/sync_sent_messages.py`

## Quy trình soạn thảo chuẩn

### Bước 1: Đọc hồ sơ văn phong
Trước khi viết nội dung thư mới, đọc `skills/vaeco-message-writer/references/style_profile.md` để nắm:
- Cách xưng hô theo từng nhóm đối tượng (Lãnh đạo / BGĐ, Nhóm / Đơn vị, Đồng nghiệp / Tổ chuyên môn).
- Cách đặt tiêu đề, câu mở đầu, cách xuống dòng liệt kê ý và câu kết / chữ ký.

*(Nếu chưa có `style_profile.md` hoặc người dùng yêu cầu cập nhật từ các thư mới gửi gần đây, chạy:)*
```powershell
python skills/vaeco-message-writer/scripts/sync_sent_messages.py
```

### Bước 2: Soạn thảo bản nháp theo đối tượng
1. **Xác định đối tượng nhận:** Dựa vào yêu cầu của người dùng (và kết hợp tra cứu `vaeco-send-message` nếu cần biết chức danh/đơn vị).
2. **Điều chỉnh văn phong:**
   - **Gửi Lãnh đạo / Ban Giám đốc:** Kính gửi rõ ràng, súc tích, nêu bật kết luận/đề xuất trước, chi tiết sau.
   - **Gửi Nhóm / Liên đơn vị:** Tiêu đề có tiền tố đơn vị/chủ đề rõ ràng, nội dung phân ý rành mạch, nêu rõ đầu mối và mốc thời gian.
   - **Gửi Đồng nghiệp / Tổ chuyên môn:** Thân thiện, trực diện vào việc cần phối hợp hoặc xử lý.
3. **Nếu có file đính kèm (Excel, Word, PDF...):** Tóm tắt ngắn gọn 2–3 ý chính hoặc mục đích của file đính kèm trong thân thư.

### Mẫu cố định: Xin nghỉ phép / Nghỉ bù (dùng nguyên format)
Khi người dùng yêu cầu soạn thư **xin nghỉ phép / nghỉ bù**, luôn dùng nguyên mẫu sau:
- **Gửi tới (`txtTo`):** `hoangbinhminh, doanminhtuan, doduccong, buitienmanh, hoquang, dinhkhactiep, tranquangvinh01, caovanbinh, phunghuyquang, buituanquang, tranletuan, dinhtuanhiep, tranduchop, vuquanghuy, truonghoanglong, ngosydat, vuhailinh`
- **Tiêu đề (`txtSubject`):** `V/v Xin nghỉ phép ngày <dd/mm/yyyy> - Vũ Quang Huy` (hoặc `Xin nghỉ bù` / `Xin nghỉ ngày ... và làm bù ...`)
- **Nội dung (`txtNoidung`):**
  ```text
  Kính gửi: Cán bộ phòng Kỹ Thuật.

  Do gia đình có việc đột xuất nên em xin được nghỉ phép ngày <dd/mm>.
  Các công việc chuyên môn nhờ anh em tổ MP hỗ trợ xử lý. Kính mong các anh tạo điều kiện.

  Em xin chân thành cảm ơn.
  NV Vũ Quang Huy
  ```

### Bước 3: Bàn giao sang `vaeco-send-message`
Sau khi có `Tiêu đề` và `Nội dung`, chuyển ngay sang quy trình của skill `vaeco-send-message` (`vaeco_msg.py send` không có `--auto-send`) để mở trình duyệt điền sẵn form chờ người dùng duyệt và tự tay bấm **Gửi đi**.
