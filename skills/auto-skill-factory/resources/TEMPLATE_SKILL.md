---
name: {SKILL_NAME}
description: >-
  {SHORT_DESCRIPTION}
  Sử dụng kỹ năng này khi người dùng yêu cầu:
  1. {TRIGGER_CONDITION_1}
  2. {TRIGGER_CONDITION_2}
---

# {SKILL_TITLE}

Kỹ năng này hướng dẫn Agent tự động hóa toàn diện quy trình **{BUSINESS_NAME}** cho {ORGANIZATION_UNIT}.

---

## 1. Cấu Trúc Kỹ Năng (Directory Structure)

```text
skills/{SKILL_NAME}/
├── SKILL.md                          # Tài liệu chỉ dẫn chính cho Agent
├── scripts/
│   └── process_data.py               # Module xử lý tính toán & xuất file
├── references/
│   └── rules_config.json             # Bảng quy tắc & từ khóa nghiệp vụ
├── resources/
│   └── TEMPLATE.xlsx                 # File biểu mẫu chuẩn bảo tồn công thức SUM
└── Chay_Tu_Dong.bat                  # Phím tắt chạy nhanh 1-click
```

---

## 2. Quy Trình Xử Lý Chuẩn Hóa

```mermaid
flowchart TD
    S1["Tiếp nhận File nguồn: {INPUT_FILES}"] --> S2["Tiền kiểm tra tính đầy đủ (Fail-fast)"]
    S2 --> S3["Chạy Script xử lý: python scripts/process_data.py"]
    S3 --> S4["Khóa file & điền dữ liệu vào Template bảo tồn công thức SUM"]
    S4 --> S5["Xuất file kết quả: {OUTPUT_FILES}"]
```

### Các Bước Thực Hiện:
1. **Tiền kiểm tra dữ liệu:** Kiểm tra sự tồn tại của các file đầu vào. Nếu thiếu file, dừng lại và thông báo chi tiết cho người dùng.
2. **Thực thi tính toán:** Gọi script CLI:
   ```bash
   python scripts/process_data.py process --input "<FILE_INPUT>" --output "<FILE_OUTPUT>"
   ```
3. **Kiểm tra kết quả:** Xác nhận file kết quả đã được sinh ra, công thức SUM hoạt động chính xác.

---

## 3. Các Lỗi Thường Gặp (Common Mistakes)

1. **Lỗi khóa file (Permission Denied):**
   - *Nguyên nhân:* File Excel kết quả đang được mở bởi người dùng khác trên máy tính hoặc ổ mạng chung.
   - *Cách xử lý:* Đóng file Excel trước khi chạy lại lệnh.
2. **Dữ liệu mới chưa khai báo trong danh mục:**
   - *Nguyên nhân:* Xuất hiện mã danh mục hoặc từ khóa mới chưa có trong `references/rules_config.json`.
   - *Cách xử lý:* Bổ sung mã mới vào file JSON cấu hình và chạy lại.
3. **Lệch số dư bảo toàn:**
   - *Nguyên nhân:* Số tồn đầu kỳ không khớp với số tồn cuối kỳ trước.
   - *Cách xử lý:* Đối soát lại file kỳ trước trước khi chạy tổng hợp.
