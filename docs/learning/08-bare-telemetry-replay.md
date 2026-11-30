# Offline Replay cho telemetry JSONL

**Iterator** trả từng kết quả khi caller yêu cầu. Replay dùng iterator để đọc từng dòng dạng `bytes`, tận dụng `parse_telemetry` để kiểm tra UTF-8, JSON và telemetry v1. CLI duyệt iterator và đếm các envelope. Phần triển khai này giữ metadata trong bộ nhớ và chỉ in số lượng hoặc chẩn đoán an toàn.

**Clock injection** là truyền hàm lấy thời gian vào iterator. CLI dùng đồng hồ host. Test có thể truyền thời gian cố định với timezone rõ ràng để kiểm tra toàn bộ chuỗi `received_at`. Mỗi bản ghi hợp lệ lấy thời gian một lần. `uptime_ms` vẫn là số mili giây từ lúc sensor khởi động và được giữ nguyên để dùng cho detection sau này.

```mermaid
flowchart LR
    TOML["TOML chọn file và định dạng"] --> Read["Đọc bytes theo thứ tự dòng"]
    Read --> Parse["parse_telemetry"]
    Parse -->|Hợp lệ| Event["Envelope với received_at"]
    Clock["Đồng hồ host hoặc clock test"] --> Event
    Event --> Count["CLI đếm bản ghi"]
    Parse -->|Lỗi| Diagnostic["Dừng với số dòng và mã lỗi"]
```

Fixture tổng hợp có `uptime_ms` lần lượt là `1200` và `1250`. Với clock test trả về `2026-11-30T09:00:00.123456+07:00`, cả hai envelope có `received_at = 2026-11-30T02:00:00.123Z`. Test khác đổi thứ tự thành `1250` rồi `1200` và xác nhận Replay giữ thứ tự đó. [Các ca kiểm thử](../../tests/unit/test_replay.py)

## Câu hỏi phỏng vấn

1. Vì sao mở JSONL ở binary mode khi ứng dụng cần kiểm tra UTF-8?
2. Clock injection giúp kiểm tra những đặc tính nào của `received_at`?
3. Replay phải xử lý thế nào nếu `uptime_ms` ở dòng sau thấp hơn dòng trước?
4. Vì sao chẩn đoán nên chứa số dòng và mã lỗi thay vì nội dung bản ghi?
