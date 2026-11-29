# Parser telemetry dùng chung

**Giải mã** chuyển bytes UTF-8 thành văn bản. **JSON parsing** chuyển văn bản thành giá trị Python. **Schema validation** xác nhận giá trị đó đúng hợp đồng telemetry v1. Cùng một lỗi đầu vào có thể được phân loại rõ hơn nếu ba bước này có trách nhiệm riêng.

```mermaid
flowchart LR
    A["Một bản ghi bytes"] --> B["Giải mã UTF-8"]
    B --> C["Đọc JSON nghiêm ngặt"]
    C --> D["Kiểm tra schema v1"]
    D --> E["Trả telemetry hợp lệ"]
    B -->|Lỗi| F["Trả mã qua TelemetryParseError"]
    C -->|Lỗi| F
    D -->|Lỗi| F
```

Python gọi `object_pairs_hook` với các cặp khóa và giá trị trước khi tạo `dict`. Đây là lúc parser có thể phát hiện khóa lặp. Parser đọc số thập phân chính xác để quyết định số nào thực sự là số nguyên trước khi áp giới hạn trong schema. `TelemetryParseError.code` giúp phía gọi thống kê lỗi mà không giữ nội dung bản ghi trong thông báo chẩn đoán.

Ví dụ, khi một fixture tổng hợp có `channel` xuất hiện hai lần, parser báo `duplicate_key`. Nếu fixture chỉ có một `channel` nhưng giá trị là chuỗi `"6"`, parser đọc JSON thành công và validator trả kết quả `schema_invalid`. Giá trị `6.0` được chuẩn hóa thành số nguyên `6` theo hợp đồng v1. [Các ca kiểm thử parser](../../tests/unit/test_parser.py)

Khi mở chat mới, xem mốc đã có bằng chứng trước khi chọn workload. Ví dụ, D04 đã có test cho parser một bản ghi, còn D02 và D07 cần bằng chứng đọc file Replay, giữ thứ tự và xử lý thời gian. Sơ đồ dùng nét liền cho luồng đã kiểm chứng và nét đứt cho luồng Replay dự kiến. [Điểm bắt đầu phiên sau](../PROGRESS.md#start-the-next-session-here) · [Sơ đồ luồng](../ARCHITECTURE.md#verified-parser-and-planned-replay)

## Câu hỏi phỏng vấn

1. Vì sao schema validator không còn nhìn thấy khóa JSON bị lặp sau khi tạo `dict`?
2. Vì sao parser cần phân biệt lỗi UTF-8, lỗi cú pháp và lỗi schema?
3. Làm sao giữ `6.0` hợp lệ nhưng từ chối `6.0000000000000001` trong trường số nguyên?
4. Vì sao caller chỉ nên ghi mã lỗi và thông tin như số dòng vào log chẩn đoán?
