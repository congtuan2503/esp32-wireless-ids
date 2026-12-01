# JSON alert cục bộ từ Replay

Ngày 01/12/2026, Asia/Saigon. Bật rule bằng `replay.detection_config_path` và chọn file JSONL bằng `alerts.output_path`. Cả bare telemetry và recorded envelope đi qua cùng parser, detector và writer. [Cấu hình Replay alert](../../configs/README.md#day-3-replay-alert-output)

```mermaid
flowchart LR
    I["Replay JSONL"] --> V["Validate từng envelope"]
    V --> D["Detector đếm theo uptime_ms"]
    D -->|BurstDecision| A["Alert v1 · UTC lúc tạo · BSSID null"]
    A --> S["Validate schema rồi ghi JSONL tạm"]
    S -->|Đọc hết input| O["Thay file alert đích"]
    D -->|None| N["Đọc bản ghi tiếp theo"]
```

**JSONL** lưu mỗi JSON object trên một dòng. `BurstDecision` giữ bằng chứng trong bộ nhớ. Serializer chọn từng trường theo cấu trúc alert v1, đặt `evidence.bssid` thành `null` và thêm `timestamp` lúc host tạo alert. `received_at` vẫn mô tả lúc host nhận bản ghi. Bộ đếm của rule dùng `uptime_ms` để quy trình Replay tái lập quyết định theo thời gian sensor.

**Snapshot theo lượt chạy** là file kết quả của lần Replay vừa hoàn tất. Writer ghi từng alert vào file tạm trong cùng thư mục đích, đóng file rồi mới thay file đích. Chạy lại positive vẫn có một alert. Chạy benign vào cùng đường dẫn cho file rỗng. Khi I/O hoặc alert validation lỗi, file đích của lượt trước được giữ.

## Ví dụ đã kiểm thử

Với ngưỡng 20 và cửa sổ 10.000 ms, fixture benign có 19 bản ghi cùng nhóm cho **0 alert**. Fixture positive có 20 bản ghi cùng nhóm cho **1 alert** với `event_count = 20`, `threshold = 20`, `window_ms = 10000` và `bssid = null`. Cả hai lượt chỉ ghi file alert và giữ telemetry envelope trong bộ nhớ.

Nếu chèn một dòng JSON lỗi vào fixture positive, CLI báo số dòng và mã lỗi, ghi alert từ 20 bản ghi hợp lệ và trả exit code `1`. Khi nguồn gặp lỗi đọc trước EOF, lượt đó dừng và giữ snapshot trước. [Demo PowerShell](../../collector/README.md#local-security-alert-demo)

## Câu hỏi phỏng vấn

1. Vì sao alert cần `timestamp` theo host UTC dù envelope có `received_at` và `uptime_ms`?
2. Vì sao đặt BSSID thành `null` trước khi validate và ghi JSONL?
3. Việc ghi file tạm rồi thay file đích giúp gì khi Replay lỗi giữa chừng hoặc khi chạy lại?
4. Vì sao exit code `1` vẫn có thể đi kèm một file alert mới trong ca có dòng input bị loại?
