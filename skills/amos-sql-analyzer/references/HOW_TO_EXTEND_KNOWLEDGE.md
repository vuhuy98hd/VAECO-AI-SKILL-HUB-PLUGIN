# Cẩm Nang Mở Rộng Từ Điển Dữ Liệu AMOS (Catalog Registry Guide)

Từ điển dữ liệu của `amos-sql-analyzer` kết hợp 2 tầng:
- **Tầng nền tự động (`resources/amos_schema.db`)**: Từ điển 2.781 bảng AMOS & 34.172 cột chuẩn Swiss-AS (tự động tra khóa `[P]`, `[I]`, kiểu ngày `DATE_INT`, giờ `TIME`/`TIMI`, mô tả bảng).
- **Tầng tùy biến & ghi đè (`references/catalog.json`)**: Cho phép bổ sung tên tiếng Việt hiển thị hoặc ghi đè khóa chính/mô tả ưu tiên cho các bảng trọng yếu.

Mỗi lần phân tích trace log từ APN 8 là một lần dịch ngược độc lập, động 100% dựa trên các câu lệnh truy vấn thực tế, không bị ép theo phân hệ cứng hay giả định chủ quan.

---

## 1. Cấu Trúc Thư Mục Tham Chiếu

```text
references/
├── catalog.json                 # Từ điển dữ liệu bảng, khóa chính, khóa ngoại và cột ngày (Data Dictionary)
├── HOW_TO_EXTEND_KNOWLEDGE.md   # Cẩm nang mở rộng từ điển dữ liệu
└── amos_schema_rules.md         # Quy tắc kỹ thuật Swiss-AS & bẫy schema AMOS cốt lõi
```

---

## 2. Quy Trình Khai Báo Bảng Vào `references/catalog.json`

Khi muốn bổ sung định danh hoặc thông tin bổ trợ cho một bảng AMOS mới, thêm block định nghĩa vào `tables` trong `references/catalog.json`:

```json
"ten_bang_amos": {
  "business_name": "Tên tiếng Việt hiển thị",
  "primary_key": "khoa_chinh_i",     // Tên cột khóa chính (thường có hậu tố _i trong AMOS)
  "description": "Mô tả ý nghĩa nghiệp vụ của bảng",
  "soft_delete_col": "status",       // Cột đánh dấu xóa mềm (lọc status <> 9)
  "date_cols": ["orderdate"],        // Danh sách cột ngày integer (DATE '1971-12-31' + col)
  "time_cols": ["ordertime"],        // Danh sách cột thời gian integer phút
  "foreign_keys": [
    {
      "column": "khoa_ngoai_i",
      "ref_table": "bang_dich",
      "ref_column": "khoa_chinh_bang_dich_i",
      "cardinality": "N:1",          // 1:1, 1:0..1, 1:N, N:1
      "pre_aggregate": false         // true nếu là quan hệ 1:N cần gom STRING_AGG
    }
  ]
}
```

---

## 3. Nguyên Tắc Phân Tích Độc Lập Mỗi Lần Chạy

1. **Phân tích động từ Log:** Mọi bảng, quan hệ, bộ lọc WHERE và danh sách trường cần lấy đều được dịch ngược trực tiếp từ các câu SQL trong log trace APN 8.
2. **Không giả định phân hệ:** Không áp đặt khuôn mẫu có sẵn. Dù log là Work Template, Purchase Order, Component Rotable, hay Defect Workorder, script tự động xây dựng cây liên kết và câu lệnh SQL tối ưu đúng với dữ liệu được trace.
