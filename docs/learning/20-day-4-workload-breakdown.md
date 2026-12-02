# Workload Day 4 — Live adapter với serial giả lập

Ngày 02/12/2026, Asia/Saigon. Day 4 là thứ tự milestone trong kế hoạch MVP. GitHub `main` và local `HEAD` cùng ở `5153eed`. Baseline hôm nay PASS 315 test, Replay mẫu nhận 2 record, và demo Day 3 cho 0 alert với fixture benign, 1 alert với fixture positive. [Kết quả kiểm tra](../PROGRESS.md#day-4-workload-planning)

## Kế hoạch 4 giờ

| Thứ tự | Thời lượng | Việc cần làm | Tiêu chí hoàn thành |
| --- | ---: | --- | --- |
| 1. Chốt hợp đồng serial | 30 phút | Hoàn tất [hợp đồng serial](../ARCHITECTURE.md#live-serial-adapter-contract) và [Live config mẫu](../../configs/live.example.toml). | Có đầu vào và kết quả kỳ vọng cho framing, timeout, lỗi mở cổng, reconnect và shutdown. |
| 2. Viết adapter | 90 phút | Đọc bytes theo thứ tự nhận với bộ đệm có giới hạn. Tách dòng LF hoặc CRLF, bỏ qua debug line, lấy UTC khi nhận đủ dòng có prefix, bỏ đúng một `WIDS:` rồi gọi `parse_telemetry` và tạo `ReceivedEvent`. | Cùng một record hợp lệ cho telemetry như Replay và giữ nguyên `uptime_ms`. Test nhận dòng qua nhiều lần đọc, chỉ lấy prefix ở byte đầu và xác minh `received_at` bằng clock được inject. |
| 3. Kiểm thử lỗi và reconnect | 60 phút | Giả lập timeout giữa dòng, JSON lỗi, dòng vượt giới hạn, lỗi mở/đọc cổng, mất kết nối rồi kết nối lại và dừng. | Timeout giữ phần dòng trong phiên hiện tại. Dòng quá dài bị bỏ đến LF, record hợp lệ kế tiếp được nhận. Reconnect xóa phần dòng và state window/cooldown, kể cả khi uptime tăng. Shutdown đóng transport. Diagnostics chỉ chứa mã lỗi hoặc bộ đếm an toàn. |
| 4. Kiểm thử Live/Replay parity | 60 phút | Chạy cùng fixture synthetic qua serial giả lập và JSONL Replay. Cho cả hai luồng dùng detector hiện có, cố định clock và dùng serializer hiện có để đối chiếu alert trong bài test. | Benign cho 0 quyết định và positive cho đúng 1 quyết định ở cả hai mode, cùng rule, count, threshold, window và triggering uptime. Alert mẫu hợp lệ theo schema v1, `evidence.bssid` là `null` và không sinh file raw telemetry. Chạy full pytest rồi ghi kết quả PowerShell vào progress. |

Phạm vi file dự kiến gồm `collector/live.py` cho adapter, `tests/unit/test_live.py` cho serial giả lập và parity, cùng cập nhật `configs/live.example.toml`, `collector/README.md` và `docs/PROGRESS.md` theo kết quả triển khai. Xem D01, D03 và D05 để đối chiếu bằng chứng. Bài kiểm thử này xác minh đường xử lý Live trên host với đầu vào giả lập. [Kế hoạch MVP](../DELIVERY_PLAN_7_DAYS.md#daily-workload-and-exit-criteria) · [Acceptance checklist](../ACCEPTANCE_CHECKLIST.md#d--collector-and-replay-mode)

## Prototype Day 4 kiểm chứng điều gì?

Trong milestone này, **prototype** là phiên bản đầu tiên có thể chạy và kiểm thử của đường nhận dữ liệu Live trên host. Nguồn serial giả lập điều khiển được bytes trả về, vị trí chia dòng, timeout và thời điểm ngắt kết nối. Parser, detector và serializer dùng trong bài test là các thành phần đã có từ Day 1–3. Cách này giúp xác định lỗi nằm ở đường nhập mới hay ở kết quả xử lý chung. [Thiết kế Live và Replay](../ARCHITECTURE.md#live-and-replay-mode-design)

| Khối | Vì sao cần làm |
| --- | --- |
| **1. Chốt hợp đồng serial** | Một lần đọc bytes và một record là hai đơn vị khác nhau. Bảng đầu vào và đầu ra kỳ vọng giúp chốt các quy ước dễ hiểu khác nhau, như giới hạn dòng tính từ byte nào và lần đọc hết timeout ảnh hưởng thế nào đến dòng đang dở. |
| **2. Viết adapter** | Adapter chuyển đầu vào serial thành đúng kiểu `ReceivedEvent` mà detector đã nhận từ Replay. Framing xác định ranh giới record. Parser xác định JSON và schema có hợp lệ hay không. Việc dùng chung parser tránh để hai mode áp dụng quy tắc validation khác nhau. |
| **3. Kiểm thử lỗi và reconnect** | Có hai loại state cần xét khi kết nối đổi phiên. Buffer giữ bytes của dòng còn dở. Detector giữ các sự kiện trong sliding window và trạng thái cooldown. Xóa cả hai ở ranh giới reconnect ngăn ghép nhầm record, cộng dồn nhầm burst hoặc để cooldown cũ chặn alert của phiên mới. |
| **4. Kiểm thử Live/Replay parity** | Đưa cùng chuỗi sự kiện và cấu hình rule qua hai đường nhập để kiểm tra adapter có làm rơi, lặp hoặc đảo thứ tự record hay không. So sánh cả thời điểm kích hoạt theo uptime và evidence vì hai run có thể cùng cho một alert nhưng ghi nhận khác sự kiện kích hoạt. Clock inject giúp tái lập kết quả kiểm thử. |

## Luồng dữ liệu và lý do thiết kế

PySerial cung cấp luồng bytes. **Framing** dùng LF để xác định điểm kết thúc dòng và prefix `WIDS:` để nhận diện telemetry. Một lần đọc có thể trả về một phần dòng, nên adapter giữ phần đó trong bộ đệm có giới hạn cho tới lần đọc tiếp theo trong cùng kết nối. Khi nhận đủ dòng có prefix, adapter lấy thời điểm UTC của host. Nếu JSON telemetry qua parser dùng chung, adapter tạo `ReceivedEvent` với `received_at` đã lấy. Detector dùng `uptime_ms` của sensor để tính sliding window. Hai adapter chia sẻ parser và detector để fixture giống nhau cho quyết định giống nhau trong cùng điều kiện phiên. [Live và Replay](../ARCHITECTURE.md#live-and-replay-mode-design)

Trong ví dụ synthetic, nguồn giả lập gửi một debug line rồi gửi một dòng `WIDS:` hợp lệ thành hai phần với một lần timeout ở giữa. Adapter bỏ qua debug line, giữ phần đầu qua timeout và phát một envelope sau khi nhận LF. Nếu transport ngắt giữa hai phần, adapter bỏ phần đầu và reset state trước khi đọc phiên mới. Điều này ngăn ghép bytes và cộng dồn burst qua hai kết nối.

Ví dụ kiểm tra detector dùng ngưỡng minh họa `3` trong cửa sổ `1.000 ms`. Ba sự kiện cùng nhóm ở uptime `100`, `400` và `900 ms` trong cùng phiên sẽ kích hoạt một alert ở sự kiện thứ ba. Nếu Live reconnect giữa `400` và `900 ms`, sự kiện `900 ms` là sự kiện đầu tiên của phiên mới nên count là `1`. Vì vậy bài parity dùng cùng điều kiện phiên. Trường hợp reconnect có test riêng cho việc reset state.

## Quyết định đã duyệt ở khối 1

- `max_line_bytes` tính theo bytes của `WIDS:` và JSON, trước LF hoặc CRLF. Ví dụ dòng đúng 4.096 bytes được đưa sang parser với cả hai kiểu kết dòng. Dòng 4.097 bytes bị bỏ tới LF để khôi phục ranh giới cho record kế tiếp.
- Timeout giữ bytes đang đọc dở trong phiên hiện tại. Lỗi mở cổng ban đầu dừng để người dùng xử lý cấu hình hoặc kiểm tra cổng. Mất kết nối sau khi đã mở sẽ xóa buffer, window và cooldown trước khi thử mở lại cùng cổng.
- Mặc định reconnect thử tối đa ba lượt, chờ một giây trước mỗi lượt. Giới hạn lượt thử giúp chương trình báo lỗi rõ ràng khi thiết bị vẫn chưa sẵn sàng. `Ctrl+C` hủy lượt thử còn lại và đóng cổng đang mở. [Cấu hình Live](../../configs/README.md#day-4-live-serial-configuration)

## Rà soát coverage của hợp đồng

Coverage ở khối 1 là mỗi hành vi đã duyệt có đầu vào và kết quả đủ rõ để viết test. Bảng tăng từ 12 lên 21 ca sau khi bổ sung ranh giới CR và UTF-8, nhiều record trong một lần đọc, timeout hoặc reconnect khi đang bỏ dòng quá dài, cấu hình sai hoặc tùy chỉnh và dừng trong lúc chờ retry. [Bảng tình huống](../ARCHITECTURE.md#expected-outcomes-for-simulated-serial-input)

Trong ca kiểm tra reset, đặt threshold `3`, window `1000 ms` và cooldown `1000 ms`. Cùng một nhóm nhận các uptime `100`, `400`, `600 ms`, reconnect rồi nhận `700`, `800`, `900 ms`. Kết quả kỳ vọng là hai alert tại `600` và `900 ms`, mỗi alert có count `3`. Uptime vẫn tăng qua reconnect nên ca này chỉ PASS nếu đường Live thực sự reset cả window lẫn cooldown ở ranh giới kết nối.

## Khối 2 — Adapter cho một phiên serial

`LiveSettings` kiểm tra cấu hình trước khi mở cổng. `iter_live` nhận bytes từ PySerial hoặc nguồn giả lập, giữ phần dòng đang ghép trong `bytearray` có giới hạn, rồi lấy JSON sau `WIDS:` để gọi parser chung. **Framing** xác định ranh giới record trên luồng bytes. **ReceivedEvent** là envelope chuyển tiếp telemetry đã validate cùng thời điểm UTC mà host nhận đủ dòng. Sau khi vượt giới hạn, adapter chỉ tìm LF để quay về đầu record kế tiếp. Cách này tránh đưa phần đuôi của dòng đã loại vào parser và giữ bộ nhớ theo giới hạn đã cấu hình. [API và ví dụ serial giả lập](../../collector/README.md#live-serial-adapter)

Ví dụ fixture có `uptime_ms = 1200`. Nguồn giả lập trả `WID`, một lần timeout rỗng, phần còn lại đến `\r`, rồi `\n`. Khi nhận LF, adapter lấy một timestamp và gọi parser. Với clock giả lập ở `12:00:00.123456` UTC+7, `received_at` trong envelope là `05:00:00.123Z` và uptime vẫn là `1200`. Caller dùng `contextlib.closing` để đóng cổng khi dừng đọc. Lỗi đọc cũng kết thúc phiên và đóng cổng.

### Câu hỏi phỏng vấn cho khối 2

1. Adapter xử lý CR ở đúng mép giới hạn thế nào khi LF có thể tới ở lần đọc tiếp theo?
2. Vì sao lấy clock trước khi gọi parser, và vì sao `received_at` có thể khác `uptime_ms`?
3. Vì sao consumer cần đóng generator khi chỉ đọc một phần luồng serial?

## Khối 3 — Reconnect và reset state

`iter_live_decisions` ghép adapter một phiên với detector hiện có. **Retry budget** là số lượt tối đa được thử mở lại sau một lần mất kết nối. Khi đọc được timeout rỗng, cùng phiên tiếp tục xử lý và giữ buffer. Khi gặp lỗi đọc cổng, adapter đóng cổng, phần dòng còn dở và trạng thái bỏ dòng quá dài kết thúc cùng phiên. Khi mở lại thành công, một detector mới xử lý các event tiếp theo để cửa sổ và cooldown của phiên cũ không ảnh hưởng quyết định mới. Hàm chờ giả lập giúp kiểm tra đúng số lượt và thời gian cấu hình mà test không phải ngủ. [API Live reconnect](../../collector/README.md#live-reconnect-and-detection)

Trong bài test, các event `100`, `400`, `600 ms` kích hoạt decision tại `600 ms`. Cổng ngắt khi buffer còn `WID`. Lượt mở lại đầu tiên thất bại, lượt thứ hai thành công. Phiên mới bỏ phần đuôi lẻ của dòng cũ, rồi đếm `700`, `800`, `900 ms` và kích hoạt decision tại `900 ms`. Hai decision đều có count `3`. Test cũng xác nhận cổng cũ được đóng trước khi bắt đầu chờ reconnect.

### Câu hỏi phỏng vấn cho khối 3

1. Vì sao lỗi mở cổng ban đầu dừng ngay còn lỗi đọc sau khi đã kết nối dùng retry budget?
2. Làm sao một ca có uptime tăng qua reconnect phát hiện detector chỉ reset window hoặc chỉ reset cooldown?
3. Trong test, làm sao chứng minh `Ctrl+C` lúc chờ hủy lượt mở tiếp theo và cổng cũ đã đóng?

## Khối 4 — Đối chiếu Live và Replay

**Parity** ở đây là cùng chuỗi telemetry, cấu hình rule và điều kiện phiên cho cùng quyết định. Replay đọc fixture JSONL. Live thêm `WIDS:` vào mỗi dòng rồi nhận qua serial giả lập. Cả hai đi qua parser và detector hiện có. Test kiểm tra số record được xử lý và các mã từ chối trước khi so toàn bộ `BurstDecision`, để kết quả 0 alert của benign có bằng chứng rằng cả 19 record đã đi qua adapter.

Fixture positive có record thứ 20 ở `uptime_ms = 2000`. Hai luồng trả cùng `WIDS-MGMT-BURST` với count `20`, threshold `20` và window `10000 ms`. Uptime của sự kiện kích hoạt được kiểm tra ở `BurstDecision`. Sau đó writer dùng clock tạo alert cố định để so JSONL theo từng byte. Payload alert có `evidence.bssid = null`, qua schema v1 và thư mục tạm chỉ chứa hai file alert. Fixture benign cho hai file rỗng. [Lệnh tái hiện](../../collector/README.md#live-and-replay-parity)

### Câu hỏi phỏng vấn cho khối 4

1. Vì sao kiểm tra số record xử lý và mã từ chối khi cả hai luồng cho 0 alert?
2. Vì sao phải so `BurstDecision` trước khi so JSONL, và kiểm tra `uptime_ms` ở đâu?
3. Clock nhận record và clock tạo alert có vai trò gì trong test parity?

## Câu hỏi phỏng vấn

1. Vì sao một lần timeout của PySerial có thể xảy ra giữa một record và bộ đệm nên xử lý thế nào?
2. Vì sao phải bỏ dữ liệu tới LF sau khi vượt giới hạn dòng để khôi phục framing?
3. Vì sao reconnect cần xóa cả bộ đệm framing và window/cooldown dù `uptime_ms` vẫn tăng?
4. Làm sao so sánh quyết định Live/Replay khi host nhận hai đầu vào ở thời điểm khác nhau?
