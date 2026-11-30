# Nghiệm thu Offline Replay Day 2

**Smoke check** chạy CLI qua điểm vào mà người dùng sử dụng và đối chiếu kết quả cùng exit code. **Kiểm thử xác định** cố định các đầu vào có thể thay đổi, như đồng hồ host, để đối chiếu chính xác `received_at`. Kết hợp hai cách giúp kiểm tra cả cấu hình CLI lẫn giá trị trong envelope mà CLI chỉ đếm.

Luồng kiểm tra đi từ TOML và fixture tổng hợp, qua parser và iterator, đến số bản ghi được CLI báo cáo. Pytest kiểm tra thêm thứ tự, timestamp, lỗi file và việc đường dẫn đầu ra không tạo file telemetry. Đối chiếu kết quả với checklist trước khi đánh dấu D02 và D07. [Lệnh PowerShell và bằng chứng](../PROGRESS.md#day-2-replay-acceptance)

Ví dụ, `telemetry_jsonl` trả hai envelope theo thứ tự `uptime_ms = 1200` rồi `1250`. Clock cố định gắn `2026-11-30T02:00:00.123Z` vào cả hai envelope. `received_event_jsonl` trả một envelope giữ giờ đã ghi `2026-10-27T02:00:00.000Z`. Hai lượt CLI đều thoát mã `0` và chỉ in số bản ghi hợp lệ.

## Câu hỏi phỏng vấn

1. Vì sao kết quả `Accepted records: 2` cần đi kèm test kiểm tra thứ tự và timestamp?
2. Dùng clock cố định để xác minh hai loại JSONL khác nhau như thế nào?
3. Cần kiểm tra gì để chứng minh Replay giữ privacy mặc định khi TOML đã khai báo đường dẫn đầu ra?
4. Kết quả CLI và pytest nào chứng minh đủ điều kiện chốt D02 và D07?
