# Replay envelope đã ghi

**Received-event envelope** chứa `received_at` do host ghi và đối tượng `telemetry` của sensor. Replay dùng schema received-event v1 để kiểm tra phần bên ngoài. Tham chiếu `$ref` áp dụng telemetry v1 vào đối tượng bên trong, giúp ràng buộc các trường như `uptime_ms` và từ chối trường lạ ở đúng cấp.

Hai parser dùng chung phần giải mã JSON trước khi kiểm tra schema. Bộ giải mã phát hiện khóa trùng ở mọi cấp và giữ chính xác chữ số thập phân. Ví dụ, `uptime_ms` có giá trị `1200.0000000000000001` bị từ chối. Nếu chuyển sớm sang `float`, giá trị này có thể bị làm tròn thành `1200` trước khi validator kiểm tra.

```mermaid
flowchart LR
    Config["TOML chọn received_event_jsonl"] --> File["Đọc từng dòng theo thứ tự"]
    File --> Decode["Giải mã JSON nghiêm ngặt"]
    Decode --> Validate["Validate envelope và telemetry lồng bên trong"]
    Validate --> Output["Trả envelope với received_at đã ghi"]
```

Fixture tổng hợp chứa `received_at = 2026-10-27T02:00:00.000Z` và `uptime_ms = 1200`. Replay trả đúng một envelope giữ hai giá trị này. Test truyền hàm clock sẽ báo lỗi nếu được gọi để chứng minh nhánh recorded dùng thời gian trong file. [Fixture](../../tests/fixtures/envelopes/received-event.valid.jsonl) · [Test Replay](../../tests/unit/test_replay.py)

## Câu hỏi phỏng vấn

1. Vì sao nhánh recorded giữ `received_at` đã ghi khi thời điểm import thay đổi?
2. Schema envelope dùng `$ref` để kiểm tra `telemetry` như thế nào?
3. Vì sao cần phát hiện khóa trùng trong quá trình giải mã JSON?
4. Một giá trị thập phân có thể bị chấp nhận sai như thế nào nếu parser đổi sớm sang `float`?
