# Bài 01 — Project Bootstrap & Architecture

Ngày: 27/10/2026, Asia/Saigon. Phạm vi: Week 1, Task 1.

## Embedded Systems và Backend Systems

**Embedded System** chạy gần phần cứng với giới hạn CPU, RAM, timing và I/O. Trong dự án, ESP32 sẽ quan sát management-frame metadata và chuyển thông tin tối thiểu qua serial. Capture path cần ngắn, có buffering hữu hạn và ghi nhận mất event; chưa triển khai các hành vi đó trong task này.

**Backend System** chạy trên host để nhận dữ liệu, kiểm tra hợp đồng, áp dụng detection và ghi alert. Python thuận tiện cho unit tests và thay đổi rule; host vẫn cần xử lý input không tin cậy, giới hạn tài nguyên và lỗi I/O.

Tách hai phía giúp kiểm thử detection bằng replay mà không phải thay firmware. Hợp đồng schema giữ cho producer và consumer có cùng cách hiểu dữ liệu. Skeleton ESP-IDF hiện chỉ có `app_main` rỗng, không gọi Wi-Fi API.

## Telemetry, Event và Security Alert

- **Telemetry:** dữ liệu quan sát được gửi từ sensor, ví dụ channel, RSSI, subtype và uptime. Nó chưa phải kết luận an ninh.
- **Event:** một lần quan sát đã được biểu diễn có cấu trúc. Trong thiết kế này, received-event envelope ghép telemetry hợp lệ với UTC reception timestamp do host gắn.
- **Security Alert:** kết quả detection rule nhận thấy điều kiện đáng ngờ, kèm `rule_id`, severity và evidence. Một event không nhất thiết tạo alert; nhiều event có thể tạo một alert.

Ví dụ: một deauthentication event có thể hợp lệ trong hoạt động Wi-Fi bình thường. Nếu nhiều event cùng nhóm xuất hiện trong time window và vượt threshold, một rule sau này có thể tạo burst alert. Alert vẫn cần SOC triage, không tự chứng minh attacker hay compromise.

## JSON, JSONL và JSON Schema

**JSON** là định dạng biểu diễn dữ liệu. Chuỗi `"1200"` và số `1200` là hai kiểu khác nhau.

**JSONL** đặt một JSON value trên mỗi dòng; dự án yêu cầu mỗi dòng là một object theo schema tương ứng. Điều này thuận tiện cho đọc luồng và replay file, nhưng chưa đảm bảo dữ liệu đúng ý nghĩa.

**JSON Schema** mô tả kiểu, field bắt buộc, enum, giới hạn và field được phép. `schema_version` là phiên bản hợp đồng của dự án, còn `$schema` chỉ dialect JSON Schema dùng để mô tả hợp đồng; hai khái niệm này khác nhau.

Ví dụ, `uptime_ms: "1200"` bị từ chối vì là string; `channel: 15` vượt giới hạn v1. Schema từ chối field `payload`, kể cả khi JSON vẫn đúng cú pháp. Với JSON Schema, số `6.0` có giá trị nguyên nên thỏa `integer`; boolean không phải integer theo validator.

`format: date-time` cần bật `FormatChecker` khi dùng Python jsonschema. Regex kiểm tra hình thức UTC chưa đủ: ngày 30/02 có thể đúng mẫu ký tự nhưng không tồn tại. Tests kiểm tra cả hai lớp. Xem [tài liệu validator](https://python-jsonschema.readthedocs.io/en/stable/validate/).

## Vì sao cần Live Mode và Replay Mode?

**Live Mode** kiểm tra đường truyền thật từ sensor: RF, capture, serial và vận hành host. Nó phụ thuộc phần cứng và điều kiện lab.

**Replay Mode** cho phép cung cấp input synthetic có kết quả kỳ vọng rõ ràng để chạy unit tests, kiểm thử boundary và tái hiện lỗi. Nó không chứng minh chất lượng anten hoặc độ đầy đủ capture. Trong Task 1 mới có thiết kế và fixtures, chưa có runner.

Hai adapter phải hội tụ tại cùng parser/validator và detection engine. Nếu mỗi mode dùng một rule riêng, tests replay có thể không phản ánh hành vi live.

## Framing và thời gian

Serial gửi `WIDS:{JSON}` mỗi dòng; `WIDS:` là framing prefix, không thuộc JSON. Dòng debug không có prefix được bỏ qua. File `telemetry_jsonl` chứa JSON thuần, vì vậy không thể áp dụng máy móc điều kiện prefix cho mọi file replay.

`uptime_ms = 1200` nghĩa là sensor đã chạy khoảng 1,2 giây từ lúc boot. Nó không cho biết ngày tháng. Python sẽ lấy UTC của host sau khi nhận đủ dòng và gắn `received_at`, ví dụ `2026-10-27T02:00:00.000Z`. Đây là thời điểm host nhận, có thể trễ so với RF capture.

Detection được thiết kế dùng uptime trong từng sensor session để không bị thay đổi cửa sổ khi đồng hồ UTC trên host được chỉnh lại. Khi uptime giảm hoặc serial reconnect, phải tách session và xóa state cũ. V1 chưa có boot ID/sequence number nên không phân biệt chắc chắn reboot, out-of-order và duplicate; giới hạn này được ghi rõ.

## Activity flow và ví dụ

1. Sensor tương lai quan sát metadata trong lab được phép, sau khi anten đã được xác nhận.
2. Live adapter bỏ prefix; Replay adapter đọc định dạng đã chọn.
3. Shared validation kiểm tra telemetry; host envelope bổ sung reception time hoặc giữ nguyên timestamp được ghi lại.
4. Detection engine tương lai đếm event theo uptime/session và config.
5. Privacy filter xử lý identifier trước khi ghi event/alert; alert được validate theo schema riêng.
6. Wazuh Agent chuyển alert đến SIEM; SOC Analyst điều tra trên dashboard riêng tư.

Ví dụ fixture chứa `src_mac = 02:00:00:00:00:01`, `uptime_ms = 1200` và `rssi = -47`. Validation chấp nhận kiểu và phạm vi; đổi uptime sang `"1200"` sẽ bị từ chối. Fixture alert có 25 event, threshold 20 và window 10000 ms chỉ minh họa hợp đồng; không có detection engine nào đã tạo ra nó, không phát frame thật và chưa gửi đến Wazuh.

Schema không biết MAC là thật hay synthetic. Nó cũng không chứng minh event_count thực sự thỏa rule; cần runtime privacy controls và detection tests ở task sau.

## Câu hỏi phỏng vấn

1. **Vì sao không đặt toàn bộ detection trên ESP32?** Tách host giúp phát triển rule, test và phân tích dễ hơn; đổi lại cần thiết kế serial contract và xử lý mất dữ liệu.
2. **Telemetry khác alert như thế nào?** Telemetry là quan sát; alert là kết quả đánh giá rule kèm evidence và mức độ ưu tiên.
3. **JSON đúng cú pháp có chắc hợp lệ với schema không?** Không; string uptime, field thiếu, subtype lạ hoặc field payload vẫn có thể là JSON đúng cú pháp nhưng bị schema từ chối.
4. **Vì sao không chuyển uptime thành Unix timestamp?** Uptime không chứa mốc UTC; reset sau reboot và không xác định ngày giờ tuyệt đối.
5. **Replay pass có chứng minh hệ thống live hoạt động không?** Không; nó kiểm tra xử lý input được cung cấp, chưa kiểm tra RF, serial loss và phần cứng.
6. **Vì sao cần schema riêng cho telemetry và alert?** Hai producer và hai mục đích khác nhau; tách contract giúp ngăn trộn metadata với kết luận detection và quản lý compatibility rõ hơn.
7. **Một schema chặt có thay thế threat model không?** Không; spoofing, clock drift, sensor visibility, quyền truy cập và privacy cần biện pháp ngoài structural validation.

Đọc thêm: [Architecture](../ARCHITECTURE.md), [Threat model](../THREAT_MODEL.md), [Progress](../PROGRESS.md).
