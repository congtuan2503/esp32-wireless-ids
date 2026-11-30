# Hợp đồng đầu vào cho Offline Replay

**JSONL** chứa một JSON object trên mỗi dòng. **Telemetry v1** mô tả metadata mà sensor quan sát. **Received-event v1** bọc telemetry với `received_at`, thời điểm UTC do host ghi. `uptime_ms` đếm số mili giây từ lúc sensor khởi động.

Cả hai dạng dùng đuôi `.jsonl`. Khai báo `input_format` cùng `input_path` giúp adapter kiểm tra đúng schema ngay từ đầu. Đường dẫn tương đối tính từ repo root để cùng một cấu hình dùng được khi đổi thư mục chạy. Replay giữ thứ tự dòng để các sự kiện đến sau vẫn giữ vị trí khi uptime giảm do sensor khởi động lại hoặc dữ liệu đến lệch thứ tự.

## Luồng dự kiến

```mermaid
flowchart TD
    Config["TOML chọn input_path và input_format"] --> File["Đọc JSONL theo thứ tự dòng"]
    File -->|telemetry_jsonl| Bare["Validate telemetry v1"]
    Bare --> Import["Tạo envelope với received_at lúc import UTC"]
    File -->|received_event_jsonl| Recorded["Validate envelope v1 và telemetry bên trong"]
    Recorded --> Keep["Giữ received_at đã ghi"]
    Import --> Memory["Envelope hợp lệ trong bộ nhớ"]
    Keep --> Memory
```

Ví dụ, file tổng hợp có dòng 1 với `uptime_ms = 43000` và dòng 2 với `uptime_ms = 1200`. Replay đọc `43000` rồi `1200`. Với telemetry bare, clock cố định trong test có thể gắn `received_at = 2026-11-30T02:00:00.000Z`. Với envelope đã ghi, timestamp nằm sẵn trong từng dòng được giữ nguyên. [Bảng cấu hình và fixture](../../configs/README.md#day-2-replay-input-contract)

## Câu hỏi phỏng vấn

1. Vì sao khai báo `input_format` nếu cả hai fixture đều dùng đuôi `.jsonl`?
2. Vì sao Replay phải giữ thứ tự file khi `uptime_ms` giảm giữa hai dòng?
3. Khi nào Replay tạo `received_at` và khi nào cần giữ giá trị đã ghi?
