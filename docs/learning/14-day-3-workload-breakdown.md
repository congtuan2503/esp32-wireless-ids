# Workload Day 3 — Detector và JSON alert cục bộ

Ngày 01/12/2026, Asia/Saigon. Day 3 là thứ tự milestone trong kế hoạch MVP. D02 và D07 đã có bằng chứng cho Replay. Lần kiểm tra hôm nay xác nhận `main` trên GitHub ở `238dfe6`, 228 test PASS và hai định dạng Replay chạy được với fixture synthetic. [Kết quả kiểm tra](../PROGRESS.md#day-3-workload-planning)

## Workload dự kiến trong 4,5 giờ

| Thứ tự | Thời lượng | Việc cần làm | Tiêu chí hoàn thành |
| --- | ---: | --- | --- |
| 1. Chốt hành vi của rule | 30 phút | Đọc cấu hình mẫu và alert schema. Chốt ranh giới cửa sổ, khóa nhóm, cách xử lý BSSID `null`, mốc bắt đầu và kết thúc cooldown. | Mỗi quyết định có một đầu vào và kết quả kỳ vọng. Các giá trị mẫu có cấu hình và validation. |
| 2. Viết detector | 90 phút | Nhận envelope đã validate từ `iter_replay`. Theo dõi sliding window bằng `telemetry.uptime_ms`, đếm theo nhóm, reset state khi uptime của sensor giảm và áp dụng cooldown. | Quyết định của từng sensor độc lập. Thay đổi host clock giữ nguyên kết quả đếm của cùng chuỗi sự kiện. |
| 3. Kiểm thử rule | 90 phút | Thử cấu hình sai, sát ngưỡng, mép cửa sổ, uptime bằng nhau hoặc giảm, phân nhóm, và thời điểm cooldown hết hạn. | Test xác nhận sự kiện nào phát alert và lý do thông qua `event_count`, `threshold` và `window_ms`. |
| 4. Xuất local alert và chạy demo | 60 phút | Nối detector vào luồng Replay, validate alert v1, áp dụng privacy mặc định và chạy hai fixture synthetic độc lập. | Benign cho 0 alert. Positive cho đúng 1 `management_frame_burst` với count và window kỳ vọng, `evidence.bssid` là `null`, và không tạo file raw telemetry. Chạy lại pytest rồi cập nhật bằng chứng. |

Phạm vi file dự kiến gồm `detection/` cho rule và cấu hình, `collector/` cho điểm nối Replay, `tests/unit/` và `tests/fixtures/` cho kiểm thử, cùng tài liệu cấu hình và acceptance tương ứng. Ưu tiên hợp đồng [Replay](../../collector/README.md#offline-replay), [cấu hình detector](../../configs/detection.example.toml) và [schema alert v1](../../schemas/security-alert-v1.schema.json). Live adapter, RF và Wazuh thuộc các milestone sau. [Kế hoạch 7 ngày](../DELIVERY_PLAN_7_DAYS.md#daily-workload-and-exit-criteria)

## Vì sao chọn thiết kế này

Luồng dữ liệu đi từ fixture JSONL qua Replay và parser dùng chung, rồi đến detector nhận envelope hợp lệ. Detector dùng **sliding window** để đếm các sự kiện gần nhất theo `uptime_ms` trong từng phiên của sensor. Cách này giữ nguyên kết quả đếm khi cùng một tập sự kiện được import ở thời điểm khác. `received_at` là thời điểm host nhận hoặc import. `timestamp` trong alert là thời điểm host tạo alert. **Cooldown** hạn chế số alert lặp cho cùng nhóm trong khoảng đã cấu hình. BSSID dùng để phân nhóm trong bộ nhớ và được đặt thành `null` trong alert trước khi ghi theo privacy mặc định. [Kiến trúc](../ARCHITECTURE.md)

Ví dụ synthetic dùng ngưỡng 3 và cửa sổ 1.000 ms. Ba sự kiện cùng nhóm ở uptime 100, 400 và 900 ms cho `event_count = 3` và dự kiến phát một alert tại sự kiện thứ ba. Nếu sự kiện cuối ở 1.500 ms, chỉ còn một sự kiện trong cửa sổ và kết quả dự kiến là 0 alert. Alert phản ánh dấu hiệu bất thường cần triage.

## Câu hỏi phỏng vấn

1. Vì sao detector đếm bằng `uptime_ms` dù envelope đã có `received_at`?
2. Khi chuỗi của một sensor có uptime giảm, state nào cần reset và kiến trúc hiện tại phân biệt reboot với out-of-order được đến đâu?
3. Làm sao kiểm thử hai sự kiện ở đúng biên cửa sổ và đúng thời điểm cooldown kết thúc?
4. Vì sao alert hợp lệ theo JSON Schema vẫn cần bước privacy filtering trước khi ghi?
