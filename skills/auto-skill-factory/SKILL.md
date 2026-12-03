---
name: auto-skill-factory
description: >-
  Nhà máy tự động số hóa nghiệp vụ (Autonomous AI Skill Factory) cho Tổ Chuyển đổi số & Nhóm AI VAECO.
  Sử dụng kỹ năng này khi:
  1. Người dùng muốn số hóa một nghiệp vụ thủ công (xử lý Excel, báo cáo chuyên môn, đối soát dữ liệu) thành một Skill hoàn chỉnh.
  2. Người dùng cung cấp Cặp đối chứng: File nguồn thô (Input) + File báo cáo kết quả mong muốn (Output) + Mô tả/Ghi âm (Voice Note).
  3. Tự động hóa trọn gói: Dịch ngược logic ➔ Sinh script Python CLI chuẩn ➔ Khóa template bảo toàn 100% công thức SUM ➔ Chạy kiểm thử Cell-by-Cell Diff Check đến khi 0% sai lệch ➔ Đóng gói SKILL.md và file .bat bàn giao.
---

# Auto Skill Factory - Nhà Máy Tự Động Số Hóa Nghiệp Vụ VAECO

Kỹ năng này đóng vai trò là **Meta-Skill đầu não** của Tổ Chuyển đổi số & Nhóm AI VAECO, chịu trách nhiệm tự động hóa toàn diện quy trình chuyển đổi các nghiệp vụ thủ công từ các đơn vị, trung tâm và tổ chuyên môn thành các **Agent Skills chuẩn hóa, an toàn và sẵn sàng đưa vào vận hành**.

---

## 1. Sơ Đồ Kiến Trúc Dây Chuyền 4 Trạm Khép Kín

```mermaid
flowchart TD
    subgraph Tram1["TRẠM 1: Thu Thập Đa Phương Thức (Zero-Friction Ingestion)"]
        In1["1. File Thô (Input)<br><i>Xuất từ AMOS/ERP/Hệ thống</i>"]
        In2["2. File Kết Quả (Output)<br><i>Báo cáo chuẩn đã được duyệt</i>"]
        In3["3. Voice Note / Ghi Âm<br><i>2-3 phút Kỹ sư nói cách làm</i>"]
        In1 & In2 & In3 --> Pack["Gói dữ liệu nghiệp vụ tổng hợp"]
    end

    subgraph Tram2["TRẠM 2: AI BA Tự Động (Auto Reverse-Engineering & Smart Interview)"]
        Pack --> A1["Agent 1 (AI Business Analyst):<br>• Nghe Voice Note ➔ Bóc tách ý đồ & thuật ngữ<br>• So sánh Input vs Output ➔ Lập Data Mapping Matrix<br>• Quét kho Skills cũ ➔ Tránh code trùng (Rule 1)"]
        A1 --> Q1{"Có luật ngầm<br>mâu thuẫn / ngoại lệ?"}
        Q1 -- "Có ngoại lệ" --> Ask["Tự sinh 2-3 câu hỏi trắc nghiệm A/B/C<br>cho Kỹ sư / PM bấm chọn xác nhận"]
        Q1 -- "Đầy đủ luật" --> Spec["Tự động sinh Hồ sơ Đặc tả Nghiệp vụ<br>(spec_requirements.md)"]
        Ask --> Spec
    end

    subgraph Tram3["TRẠM 3: AI Dev & QA Tự Động (Code Gen & Self-Healing Diff Loop)"]
        Spec --> A2["Agent 2 (AI Python Developer):<br>• Viết script Python theo chuẩn CLI Template (Rule 3)<br>• Tự động dọn sạch File Output làm Template gốc<br>• Bảo toàn 100% công thức SUM, viền border, font"]
        A2 --> Run["Chạy thử nghiệm:<br>Input Thô ➔ Script Python ➔ Output Mới"]
        Run --> A3["Agent 3 (AI Quality Assurance):<br>Đối soát tự động từng ô (Cell-by-cell Diff Check):<br>Output Mới vs Output Gốc của Kỹ sư"]
        A3 --> Diff{"Sai lệch số liệu<br>== 0%?"}
        Diff -- "Còn sai lệch / Lỗi" --> Debug["Cơ chế Self-Healing:<br>AI tự đọc log sai lệch, tự sửa code Python"]
        Debug --> Run
        Diff -- "Trùng khớp 100%" --> Golden["Bộ Code Python & File Template hoàn hảo"]
    end

    subgraph Tram4["TRẠM 4: AI Skill Ops (Auto Packaging & Enterprise Rollout)"]
        Golden --> A4["Agent 4 (Skill Packager):<br>• Tự sinh SKILL.md chuẩn YAML & mục Common Mistakes<br>• Tạo file batch 1-click (.bat) cho người dùng phổ thông<br>• Cập nhật bảng Cheatsheet trong README.md của Plugin<br>• Tự động Git Commit & đồng bộ Repo nội bộ"]
    end

    Tram1 --> Tram2 --> Tram3 --> Tram4
```

---

## 2. Quy Trình Vận Hành 4 Trạm Chi Tiết

### TRẠM 1: Tiếp Nhận Cặp Đối Chứng (Zero-Friction Ingestion)
Agent yêu cầu hoặc tiếp nhận từ người dùng:
1. **File Input:** File dữ liệu thô xuất từ hệ thống (Excel/CSV/Log/JSON).
2. **File Output:** File báo cáo kết quả hoàn chỉnh của cùng một kỳ nghiệp vụ đã được chuyên gia/kỹ sư làm thủ công và được duyệt.
3. **Mô tả / Voice Note:** Đoạn text tóm tắt hoặc ghi âm 2-3 phút của kỹ sư nói về các bước xử lý và tiêu chí kiểm tra.

---

### TRẠM 2: AI BA Tự Động (Dịch Ngược & Thiết Kế Kiến Trúc)
Agent thực hiện:
1. **Quét kho Skills hiện có (Rule 1):** Kiểm tra `vaeco-citpd-plugin` và `vaeco-ai-skill-plugin` xem có module nào tái sử dụng được (chuẩn hóa 12 cột, trích xuất SQL, tính ngày integer AMOS...) không. Nếu có, tạo dependency thay vì viết lại code trùng.
2. **Lập Bảng Ánh Xạ Biến Đổi (Data Mapping Matrix):**
   - Đối chiếu từng cột giữa Input và Output: Cột nào giữ nguyên, cột nào bị bỏ, cột nào mới sinh ra.
   - Bóc tách điều kiện lọc dòng: Dòng nào bị loại trừ, điều kiện IF/THEN là gì.
3. **Áp dụng Ma trận Cứng/Mềm (Rigidity Matrix):**
   - **Bước Cứng (Strict):** Tính toán số học, công thức SUM, mapping danh mục cố định $\rightarrow$ Giao cho code Python.
   - **Bước Mềm (Flexible):** Phân tích ngữ nghĩa mô tả hỏng hóc tự do $\rightarrow$ Giao cho LLM Prompt.
4. **Phỏng vấn trắc nghiệm thông minh (Smart Clarification):**
   - Nếu phát hiện dòng dữ liệu ngoại lệ hoặc không khớp từ khóa, AI **tuyệt đối không đoán mò**, mà sinh 1-3 câu hỏi trắc nghiệm A/B/C để PM/Kỹ sư tick chọn.
5. **Cổng duyệt thiết kế (Design Approval Gate - Phase 2):**
   - Trình bày tóm tắt đặc tả `spec_requirements.md` và đề xuất tên skill, plugin đích (`vaeco-citpd-plugin` hoặc `vaeco-ai-skill-plugin`) để PM xác nhận trước khi viết mã.

---

### TRẠM 3: AI Dev & QA (Tự Lập Trình & Vòng Lặp Tự Sửa Lỗi)
Agent thực hiện:
1. **Viết Script Python lõi (`scripts/process_data.py`):**
   - Tuân thủ mẫu `references/cli_script_template.py`: dùng `argparse`, có subcommands, các cờ tham số bắt buộc rõ ràng (**No silent defaults**), trả về `exit code 1` khi có lỗi.
   - Ghi kết quả ra file (`--output`), log tiến trình qua `stderr` (không in dữ liệu thô ra màn hình gây tràn context window).
   - Tích hợp cơ chế khóa tệp (File-locking) khi đọc/ghi file trên thư mục mạng LAN (`\\10.4.4.14\...`).
2. **Khóa Chặt Template (Golden Template Preservation):**
   - Sao chép file Output làm `resources/TEMPLATE.xlsx`.
   - Giữ nguyên 100% công thức sống (`=SUM(...)`, trừ, nhân chia...), màu sắc, đường viền, font chữ.
   - Script chỉ xóa trắng vùng dữ liệu thô để điền số mới, không bao giờ tự vẽ lại bảng tính từ con số 0.
3. **Vòng lặp kiểm thử Cell-by-Cell (Self-Healing QA Loop):**
   - Chạy script trên file Input thô để sinh ra `output_test.xlsx`.
   - Gọi script `scripts/diff_checker.py` so sánh từng ô giữa `output_test.xlsx` và `file_output_goc.xlsx`.
   - Nếu tỷ lệ trùng khớp $< 100\%$: Phân tích chi tiết tọa độ ô lệch $\rightarrow$ Tự sửa code logic $\rightarrow$ Chạy lại cho đến khi đạt **100% khớp tuyệt đối**.

---

### TRẠM 4: AI Skill Ops (Đóng Gói & Phát Hành)
Agent thực hiện:
1. **Tạo cấu trúc thư mục Skill chuẩn:**
   ```text
   skills/<ten-skill>/
   ├── SKILL.md                          # YAML frontmatter, workflow, checklist
   ├── scripts/
   │   └── process_data.py               # Code Python lõi đạt chuẩn CLI
   ├── references/
   │   ├── rules_config.json             # Danh mục từ khóa/mapping
   │   └── spec_requirements.md          # Hồ sơ nghiệp vụ gốc
   ├── resources/
   │   └── TEMPLATE.xlsx                 # Template chuẩn bảo tồn công thức SUM
   └── [Tien_Ich_1_Click].bat            # File batch chạy nhanh cho người dùng
   ```
2. **Soạn thảo `SKILL.md` chuẩn:**
   - Kèm mục bắt buộc `## Common Mistakes` (Rule 6) liệt kê 3 lỗi vận hành hay gặp nhất (File mở sẵn trên mạng, mã mới chưa khai báo, thiếu số dư kỳ trước) và hướng khắc phục.
3. **Tự động hóa phát hành:**
   - Cập nhật cú pháp vào bảng Cheatsheet của `README.md`.
   - Cập nhật file `plugin.json`.

---

## 3. Bộ Công Cụ Tích Hợp Sẵn Trong Skill Này

1. **`scripts/diff_checker.py`**: Công cụ so sánh đối soát 2 file Excel từng ô, xuất báo cáo tỷ lệ trùng khớp và danh sách ô sai lệch dạng JSON để AI tự sửa lỗi.
2. **`references/cli_script_template.py`**: Mã nguồn mẫu chuẩn doanh nghiệp bằng Python với đầy đủ `argparse`, `stderr logging`, bắt lỗi ngoại lệ và cơ chế khóa file.
3. **`resources/TEMPLATE_SKILL.md`**: File khuôn mẫu để tự động điền thông tin và sinh ra file `SKILL.md` mới.

---

## 4. Kịch Bản Tương Tác Mẫu Với PM

Khi PM cung cấp dữ liệu:
> *"Tôi có file thô `input.xlsx` và file kết quả `output.xlsx` kèm ghi âm này. Hãy dùng `auto-skill-factory` để số hóa thành Skill mới."*

Agent sẽ lập tức khởi động Dây chuyền 4 Trạm:
1. Phân tích đối chiếu và đưa ra Bảng Ánh Xạ Biến Đổi.
2. Hỏi xác nhận 1-2 câu trắc nghiệm (nếu có ngoại lệ) và xin duyệt thiết kế.
3. Viết code Python, khóa template và chạy `diff_checker.py`.
4. Báo cáo: *"Đã kiểm thử đối soát thành công 100% không sai lệch. Đã đóng gói thành công skill [tên skill] vào [tên plugin]!"*
