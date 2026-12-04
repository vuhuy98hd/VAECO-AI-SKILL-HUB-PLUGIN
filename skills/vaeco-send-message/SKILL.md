---
name: vaeco-send-message
description: Tự động hóa tra cứu danh bạ (cán bộ, đơn vị, nhóm) và soạn sẵn thư nội bộ trên Portal VAECO (https://portal.vaeco.com.vn), đính kèm tệp và mở sẵn trình duyệt chờ người dùng duyệt trước khi bấm Gửi đi. Kích hoạt khi người dùng yêu cầu soạn hoặc gửi thư nội bộ trên Portal VAECO.
---

# VAECO Send Message Skill

Kỹ năng này giúp AI Agent tiếp nhận yêu cầu ngôn ngữ tự nhiên từ người dùng, tra cứu đúng tài khoản/nhóm trên Portal VAECO, soạn thảo nội dung chuyên nghiệp và chạy CLI `vaeco_msg.py` để điền sẵn lên giao diện web **Gửi thư mới** (`newmsg.asp`), dừng lại chờ người dùng kiểm tra và bấm **Gửi đi**.

## Đường dẫn công cụ & Dữ liệu

- **CLI chính:** `skills/vaeco-send-message/scripts/vaeco_msg.py` (trong thư mục gốc plugin)
- **Danh bạ cục bộ:** `skills/vaeco-send-message/references/contacts.json`

## Quy trình thực hiện chuẩn

### Bước 1: Xác định người nhận (`Gửi tới`)
1. Tra cứu từ khóa người nhận / đơn vị / nhóm bằng lệnh:
   ```powershell
   python skills/vaeco-send-message/scripts/vaeco_msg.py find-contact "<từ khóa>" --json
   ```
2. Nếu `contacts.json` chưa có dữ liệu (`total_people == 0`), chạy đồng bộ từ Portal trước:
   ```powershell
   python skills/vaeco-send-message/scripts/vaeco_msg.py sync-contacts
   ```
3. Nếu tìm thấy nhiều người trùng tên (ví dụ nhiều người tên "Huy" hoặc "Hùng"), **hỏi lại người dùng** để chọn đúng `username` (kèm đơn vị công tác) trước khi mở trình duyệt.
4. Với nhóm trên Portal, giữ nguyên định dạng `[ten_nhom]` (ví dụ: `[citpd-sautcc]`). Với nhóm tùy chỉnh trong `custom_groups`, có thể truyền tên nhóm tùy chỉnh để CLI tự bung ra danh sách thành viên.

### Bước 2: Soạn thảo Tiêu đề & Nội dung
- Soạn **Tiêu đề** (`--subject`) ngắn gọn, rõ ràng theo ngữ cảnh công việc tại VAECO.
- Soạn **Nội dung** (`--body` hoặc lưu ra file tạm rồi truyền qua `--body-file` nếu nội dung dài, có nhiều xuống dòng).
- Nếu người dùng yêu cầu đính kèm tệp, xác nhận đường dẫn file tồn tại trên máy và truyền qua `--file "<đường_dẫn>"` (có thể lặp nhiều `--file`).

### Bước 3: Mở trình duyệt điền sẵn & Chờ duyệt (An toàn tuyệt đối)
- Luôn chạy lệnh `send` **KHÔNG có cờ `--auto-send`** để trình duyệt mở sẵn form đã điền đầy đủ cho người dùng tự kiểm tra và bấm **Gửi đi**:
  ```powershell
  python skills/vaeco-send-message/scripts/vaeco_msg.py send `
    --to "<nguoi_nhan>" `
    --subject "<tieu_de>" `
    --body "<noi_dung>" `
    --file "<duong_dan_file>"
  ```
- **Lưu ý quan trọng về hiển thị trình duyệt:**
  - Trên Windows, lệnh chạy từ `run_command` của Antigravity thuộc phiên nền tách biệt nên cửa sổ Edge/Chromium có thể không hiện lên Desktop chính.
  - Do đó, khi thao tác trực tiếp trong chat Antigravity, hãy dùng **`browser` subagent** (nếu người dùng muốn xem trực tiếp trên khung trình duyệt Antigravity) để điều hướng tới `https://portal.vaeco.com.vn/portal/message/newmsg.asp`, đính kèm file trước (nếu có) qua `FAttach.asp`, điền sẵn `txtTo`, `txtSubject`, `txtNoidung` và **dừng lại chờ người dùng bấm `Gửi đi`**.
  - Hoặc cung cấp lệnh `python skills/vaeco-send-message/scripts/vaeco_msg.py send ...` để người dùng chạy trong Terminal/PowerShell của họ (khi chạy từ Terminal của người dùng, cửa sổ Edge sẽ bật lên bình thường).
  - Tuyệt đối **không** tự ý thêm `--auto-send` trừ khi người dùng yêu cầu rõ ràng bằng lời.

## Lệnh bổ sung
- Kiểm tra kết nối & đăng nhập: `python skills/vaeco-send-message/scripts/vaeco_msg.py test-login`
- Đồng bộ lại danh bạ mới nhất: `python skills/vaeco-send-message/scripts/vaeco_msg.py sync-contacts`
