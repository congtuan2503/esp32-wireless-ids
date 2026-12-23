# 25 · Từ sóng Wi-Fi đến cảnh báo

[Mở mô hình tương tác](25-wids-flow.html) trong trình duyệt từ bản sao repo trên máy. Trang chạy offline với dữ liệu tổng hợp. Nút **Dữ liệu** hiển thị bản ghi tại lớp đang xem. Nút **Cách xử lý** giải thích vì sao bản ghi đi tiếp hoặc dừng lại. Liên kết dưới mỗi lớp mở tệp mã nguồn tương ứng trong repo.

## Thử trong một phút

1. Chọn **Live mô phỏng** và **Burst · 20 frame**. Chọn bo mạch, sau đó chọn USB. So sánh metadata trong hàng đợi với dòng Serial đã thêm `sensor_id`, `schema_version` và tiền tố `WIDS:`.
2. Chọn **Collector**, rồi đổi sang **Replay**. So sánh hai envelope ở cùng số thứ tự. Cả hai đường dùng chung parser và detector. Đồng hồ UTC của ví dụ được cố định để dễ đối chiếu.
3. Bấm **Chạy 20 frame**. Ở frame 19, detector chưa trả về quyết định. Ở frame 20, xem `BurstDecision`, rồi chuyển sang **Alert** và tìm `evidence.bssid`.
4. Chọn **Dưới ngưỡng · 19**. Mở **Wazuh SOC** để xem vì sao lớp này không có dữ liệu đầu vào. Thử thêm **UTC đã ghi** và **Sai schema** ở Collector.

## Sáu lớp làm gì?

| Lớp | Đầu vào và xử lý | Đầu ra |
| --- | --- | --- |
| [Cảm biến](../../firmware/main/wifi_capture.c) | ESP32 nhận thụ động management frame. Callback kiểm tra trạng thái thu, kênh, RSSI và độ dài. [Bộ giải mã](../../firmware/main/wids_mgmt.c) kiểm tra header, subtype và BSSID của lab. | Metadata trong `wids_event_t`. Trang diễn giải cấu trúc C dưới dạng JSON dễ đọc. Không chuyển payload vào hàng đợi. |
| [USB Serial](../../firmware/main/wids_telemetry.c) | Task UART lấy sự kiện theo FIFO, tức vào trước ra trước. Hàng đợi có giới hạn để callback không phải đợi ghi Serial. Khi đầy, sự kiện mới bị bỏ và bộ đếm tăng. | Mỗi dòng gồm `WIDS:`, một đối tượng telemetry v1 và LF. |
| [Collector](../../collector/parser.py) | [Live](../../collector/live.py) loại dòng debug và tách tiền tố. [Replay](../../collector/replay.py) đọc JSONL theo đúng định dạng đã chọn. Parser kiểm tra cú pháp và schema. | Envelope gồm `schema_version`, `received_at` và `telemetry`. Nếu lỗi, báo mã và bỏ dòng đó. |
| [Detection](../../detection/burst.py) | Theo [cấu hình mẫu](../../configs/detection.example.toml), đếm riêng từng bộ sensor, BSSID và subtype. Hai subtype được xét là `deauthentication` và `disassociation`. | Trả về `BurstDecision` khi đủ ngưỡng và ngoài cooldown. Trường hợp còn lại trả về `None`. |
| [Alert](../../collector/alerts.py) | Tạo đối tượng mới theo schema alert. Bỏ MAC nguồn và đích, giữ `sensor_id`, đặt `evidence.bssid` thành `null`. | Một dòng JSON cho mỗi quyết định khi xuất alert. Replay thay tệp snapshot sau khi ghi xong. |
| [Wazuh SOC](../../wazuh/rules/esp32-wids_rules.xml) | Trong [quy trình demo](../../wazuh/deployment/README.md), nối alert vào log riêng được Agent theo dõi. Manager giải mã JSON và so khớp các trường theo XML. | Với mẫu dương tính, rule dự kiến là `110100`, level `7`. Analyst cần đối chiếu thêm log AP và lịch bảo trì. |

## Vì sao frame thứ 20 tạo alert?

Trong [mẫu 20 frame](../../tests/fixtures/telemetry/management-burst.positive.jsonl), uptime chạy từ 100 đến 2.000 ms, mỗi lần tăng 100 ms. Cả 20 frame cùng nhóm nên tại thời điểm 2.000 ms, tất cả đều nằm trong cửa sổ trượt `(t − 10.000 ms, t]`. Tại đúng biên trái, sự kiện đã hết hạn. Detector dùng FIFO để loại các sự kiện cũ và bộ đếm để tra số lượng của từng nhóm.

[Mẫu 19 frame](../../tests/fixtures/telemetry/management-burst.benign.jsonl) dừng ở 1.900 ms. Tên mẫu chỉ mô tả kết quả dưới ngưỡng. Một burst là dấu hiệu cần điều tra, chưa đủ để kết luận có tấn công thành công. Sau một quyết định, cooldown chặn quyết định lặp cho cùng nhóm trong 30 giây nhưng vẫn cập nhật số đếm.

## Ba mốc thời gian

- **uptime_ms** là thời gian từ khi ESP32 khởi động. Detector dùng giá trị này để tính cửa sổ và cooldown. Khi uptime giảm, detector đặt lại phiên của sensor đó.
- **received_at** là UTC do host gắn khi nhận Serial hoặc nhập telemetry trần. Replay của [envelope đã ghi](../../tests/fixtures/envelopes/received-event.valid.jsonl) giữ nguyên `2026-10-27T02:00:00.000Z`.
- **timestamp** là UTC khi tạo alert. Tốc độ phát hình chỉ phục vụ việc đọc, không tham gia tính ngưỡng.

## Phạm vi và kiểm chứng

Trang nhúng kết quả chạy Python trên fixture với Serial mô phỏng và đồng hồ mẫu. Mẫu [sai schema](../../tests/fixtures/telemetry/telemetry.invalid.json) được đưa về một dòng để minh họa lỗi kiểu dữ liệu và kênh. Hình trạm biểu diễn chức năng của các lớp, không phải sơ đồ đấu dây. Thay đổi TOML hoặc XML sau này không tự cập nhật HTML.

Trang không mở cổng COM, đọc RF, ghi log hoặc truy vấn Wazuh. [Nhật ký dự án](../PROGRESS.md) lưu riêng bằng chứng thu beacon thật trên kênh 11 và bằng chứng chuyển alert Replay tổng hợp đến Dashboard. Không ghép hai lần thử này thành một lần phát hiện Live.

Từ thư mục gốc repo trong Windows 11 PowerShell, mở trang và chạy lại các bài kiểm tra logic đã có trong môi trường Python của dự án.

```powershell
$page = '.\docs\learning\25-wids-flow.html'
Start-Process -FilePath (Resolve-Path -LiteralPath $page).Path
& .\.venv\Scripts\python.exe -m pytest tests/unit -q
```

## Câu hỏi phỏng vấn

1. **Nếu Replay đọc 20 dòng trong vài mili giây thì vì sao không nhất thiết tạo burst?** Detector dùng uptime trong từng bản ghi và đếm theo nhóm. Thời gian đọc tệp không quyết định độ rộng cửa sổ.
2. **Tại sao cần tách parser khỏi bước lọc dữ liệu nhạy cảm?** Schema kiểm tra định dạng. MAC thật vẫn có thể hợp lệ, nên serializer chỉ lấy các trường cần thiết khi tạo alert.
3. **Có alert trong snapshot nhưng chưa thấy trên Dashboard thì kiểm tra gì?** Xác nhận alert đã được nối vào đúng log Agent theo dõi. Sau đó kiểm tra Agent, kết nối Manager, rule khớp và khoảng thời gian truy vấn.
4. **Có thể suy ra hệ thống an toàn khi không thấy alert không?** Chưa đủ cơ sở. Cần xem phạm vi kênh và BSSID, sự kiện bị mất ở FIFO hoặc Serial, ngưỡng và cooldown.
