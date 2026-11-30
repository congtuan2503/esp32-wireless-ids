# Kiểm chứng Day 2 với ESP32 qua USB–UART

ESP32 chạy bản UART smoke và gửi từng dòng có prefix `WIDS:`. `uptime_ms` lấy từ timer trên board. Các trường mô tả Wi-Fi là giá trị tổng hợp được định sẵn trong smoke firmware. Windows đọc cổng COM, bỏ prefix và đưa phần JSON vào parser dùng chung.

Helper đối chiếu metadata với bộ giá trị tổng hợp đã biết trước khi tạo file tạm. Nhánh bare nhận cùng telemetry và được Replay gắn giờ import từ clock cố định. Nhánh recorded mang theo `received_at` do Windows ghi lúc nhận, rồi kiểm tra Replay giữ đúng timestamp đó. Cả hai nhánh dùng cùng nguồn UART nên có thể đối chiếu nội dung và thứ tự với dữ liệu nhận từ board.

```mermaid
flowchart LR
    Board["ESP32 UART smoke"] --> USB["USB–UART đến cổng COM"]
    USB --> Check["Parser và đối chiếu metadata tổng hợp"]
    Check --> Bare["Bare JSONL tạm"]
    Check --> Recorded["Recorded JSONL tạm với giờ nhận UTC"]
    Bare --> Replay["Day 2 Replay trên Windows"]
    Recorded --> Replay
```

Trong lượt chạy, `COM4` nhận `uptime_ms = 180027` rồi `181027`. Replay giữ thứ tự này. Nhánh bare có giờ import cố định `2000-01-01T00:00:00.000Z`. Nhánh recorded giữ giờ UTC Windows đã ghi cho từng dòng. [Bằng chứng và lệnh PowerShell](../PROGRESS.md#day-2-replay-with-esp32-uart-smoke-data)

## Câu hỏi phỏng vấn

1. Phần nào của phép thử chạy trên board, phần nào chạy trên máy Windows?
2. Vì sao `uptime_ms` của ESP32 và `received_at` trên máy host cần giữ riêng?
3. Vì sao kiểm tra schema thôi chưa đủ để quyết định một bản ghi an toàn để ghi ra file tạm?
4. Cần bổ sung bằng chứng gì để nghiệm thu Live Mode với telemetry Wi-Fi thực?
