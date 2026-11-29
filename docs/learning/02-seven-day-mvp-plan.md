# Lập kế hoạch MVP ESP32-WIDS trong 7 ngày

## Khái niệm và cách chọn thứ tự

- **MVP** là phiên bản nhỏ nhất có thể chứng minh luồng hữu ích. Với ESP32-WIDS, kết quả offline đầu tiên là đọc dữ liệu tổng hợp, đánh giá quy tắc và tạo JSON alert hợp lệ có thể tái lập.
- **Critical path** là chuỗi việc phải xong để đạt một kết quả. Với demo offline, chuỗi này đi qua parser, Replay Mode, detection và alert output. Wazuh cần alert đầu ra, còn việc chuẩn bị môi trường Wazuh có thể bắt đầu sớm.
- **Acceptance criteria** mô tả kết quả quan sát được. Ví dụ, chạy replay với fixture lành tính phải tạo 0 alert. PASS của schema chỉ cho thấy bản ghi đúng cấu trúc. Logtest xác nhận rule khớp. Dashboard cung cấp bằng chứng ingestion.

Chọn Replay trước vì fixture tổng hợp giúp lặp lại ca kiểm thử và kiểm soát thời gian mà chưa cần board hay SIEM. Replay và Live đi vào cùng phần validation và detection để một quy tắc cho kết quả nhất quán trên cùng dữ liệu. Cửa sổ phát hiện dùng `uptime_ms` trong phiên sensor. `received_at` phục vụ truy vết thời điểm máy nhận và giữ nguyên nếu file replay đã có giá trị.

## Luồng và ví dụ

Fixture JSONL → parser/validator → detection theo thời gian sensor → áp chính sách ẩn định danh → JSON alert → Wazuh Agent → dashboard riêng tư. Live Mode thay đầu vào bằng USB Serial và dùng lại phần còn lại.

Ví dụ, dùng fixture tổng hợp với ngưỡng **20 quan sát trong 10 giây**. Kiểm tra hai lượt độc lập với 19 và 20 quan sát của cùng nhóm trong cùng cửa sổ. Lượt đầu kỳ vọng 0 cảnh báo. Lượt sau kỳ vọng một alert hợp lệ và `evidence.bssid` bằng `null` theo cấu hình mặc định. Đây là kỳ vọng kiểm thử được đề xuất, chưa phải kết quả chạy detector. [Cấu hình phát hiện mẫu](../../configs/detection.example.toml)

## Câu hỏi phỏng vấn

1. Vì sao triển khai Replay Mode trước Live Mode và cách chứng minh hai chế độ dùng cùng logic phát hiện?
2. Vì sao dùng `uptime_ms` để tính cửa sổ phát hiện? Điều gì xảy ra khi uptime giảm sau khi sensor khởi động lại?
3. Bạn cần bằng chứng gì để phân biệt một JSON alert hợp lệ, rule khớp trong Logtest và cảnh báo đã được ingest vào Wazuh?
4. Nếu ngày cuối vẫn thiếu anten hoặc Wazuh lab, bạn báo trạng thái nghiệm thu như thế nào và demo được phần nào?
