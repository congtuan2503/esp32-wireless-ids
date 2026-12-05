# Workload Day 5 — Firmware và build

Ngày 03/12/2026, Asia/Saigon. Day 5 là milestone tiếp theo trong kế hoạch MVP. GitHub `main` và local `HEAD` đều ở `4f31443`. Day 4 đã kiểm chứng framing, reconnect và Live/Replay parity bằng serial giả lập. Baseline hôm nay PASS 366 pytest. Firmware trong repo hiện là scaffold. [Progress](../PROGRESS.md#day-5-workload-planning) · [Kế hoạch 7 ngày](../DELIVERY_PLAN_7_DAYS.md#daily-workload-and-exit-criteria)

## Breakdown 5 giờ

| Thứ tự | Thời lượng | Công việc | Đầu ra và tiêu chí hoàn thành |
| --- | ---: | --- | --- |
| 1. Xác nhận môi trường | 30 phút | Mở terminal ESP-IDF đã cài, kiểm tra `idf.py --version`, target `esp32` và cấu hình flash của board lab. Kiểm tra scaffold build trước khi thay đổi firmware. | Lưu phiên bản SDK thực sự dùng để build, target, cấu hình flash và kết quả build baseline. Bằng chứng trước đó ghi ESP-IDF `v6.1.1`, target `esp32` và flash `4 MB`. |
| 2. Xây firmware sensor | 150 phút | Dành 60 phút cho tiếp nhận metadata management frame thụ động và kiểm tra chiều dài, 45 phút cho bounded queue và bộ đếm drop, 45 phút cho task xuất UART và cấu hình sensor. | Chỉ chuyển metadata theo allowlist telemetry v1. Đường nhận không chờ UART. Khi queue đầy hoặc đầu vào bị cắt ngắn, hành vi loại bỏ có thể kiểm tra được. Task xuất mỗi event thành một dòng `WIDS:{JSON}\n` và dùng `uptime_ms` theo thời gian kể từ lúc boot. |
| 3. Build và kiểm tra hợp đồng | 60 phút | Build firmware sensor cho `esp32`. Kiểm tra output serializer và lỗi biên bằng input synthetic qua parser/schema và đường serial giả lập có sẵn. Chạy regression suite trên host. | Có log build, phiên bản SDK và target, cùng kết quả cho dòng hợp lệ, input thiếu dữ liệu, queue đầy và lỗi serialization. Dòng hợp lệ qua parser v1, giữ `uptime_ms` và không chứa payload. |
| 4. Sửa lỗi và chốt bằng chứng | 60 phút | Sửa lỗi build hoặc kiểm thử, ghi giới hạn vùng phủ và kết quả vào progress/checklist. Dành phần thời gian còn lại cho bằng chứng Live khi đủ điều kiện, hoặc củng cố kiểm thử offline. | C01–C06 được đối chiếu với bằng chứng tương ứng. C07 và G04 cần bằng chứng Live trên lab được phép với antenna phù hợp đã xác nhận. Ghi `NOT RUN` cho phần chưa thực hiện. |

Phạm vi file dự kiến khi triển khai gồm mã C và khai báo component trong `firmware/main/`, tài liệu trong `firmware/`, kiểm thử synthetic cho hợp đồng sensor và hồ sơ tiến độ. Ưu tiên giữ nguyên telemetry v1 và API của collector. Nếu thiếu terminal SDK, tiếp tục kiểm tra hợp đồng offline và ghi build sensor `NOT RUN`. Day 6 về Wazuh nằm sau milestone firmware. [Acceptance checklist](../ACCEPTANCE_CHECKLIST.md#c--esp32-passive-sensor) · [Firmware guide](../../firmware/README.md)

## Prototype Day 5 kiểm chứng điều gì?

Prototype Day 5 là phiên bản đầu tiên của firmware passive sensor. Nó kiểm chứng đường đi từ một management frame quan sát được đến telemetry mà collector đã biết đọc. Day 4 đưa sẵn bytes vào serial giả lập để kiểm tra phía host. Lần UART smoke trên board kiểm tra đường truyền từ ESP32 bằng một record synthetic. Day 5 bổ sung nguồn tạo record từ metadata Wi-Fi, với build, kiểm thử synthetic và Live RF có bằng chứng riêng. [Day 4 parity](../PROGRESS.md#day-4-live-and-replay-parity) · [UART smoke](../PROGRESS.md#uart-only-smoke-test)

| Khối | Vì sao làm ở bước này |
| --- | --- |
| **1. Xác nhận môi trường** | Scaffold nhỏ cho một baseline trước khi thêm Wi-Fi, queue và serializer. Khi build có lỗi, phiên bản SDK, target và kết quả baseline giúp khoanh vùng lỗi toolchain hoặc cấu hình so với lỗi xuất hiện sau thay đổi mã nguồn. |
| **2. Xây firmware sensor** | Capture, queue và UART giải quyết ba vấn đề tại các điểm khác nhau của luồng. Capture lấy đúng trường khi callback nhận frame, queue giới hạn số record chờ, còn task UART tạo giao diện ổn định cho collector. Một channel cấu hình được là đề xuất MVP để thử trên điều kiện lặp lại được. Sensor chỉ có vùng quan sát trên channel đã chọn. |
| **3. Build và kiểm tra hợp đồng** | Build kiểm tra mã C có biên dịch và liên kết cho `esp32` với SDK đã xác minh. Kiểm thử dùng đầu ra serializer với dữ liệu synthetic để kiểm tra định dạng, schema và lỗi biên bằng kết quả kỳ vọng cụ thể. Parser Python hiện có kiểm tra phía nhận của hợp đồng. |
| **4. Sửa lỗi và ghi bằng chứng** | Đối chiếu kết quả build, kiểm thử synthetic và Live RF với các mục nghiệm thu tương ứng. Bằng chứng Live RF xác nhận đường nhận trên board thật trong lab đủ điều kiện. Giới hạn channel và bộ đếm drop giúp giải thích các trường hợp sensor quan sát thiếu event. |

## Vì sao firmware có ba phần?

Management frame → callback kiểm tra và lấy metadata → bounded queue → task serialize ra UART → Live adapter → parser dùng chung → detector.

1. **Capture metadata.** Callback là hàm được Wi-Fi driver gọi khi có đầu vào. Nó kiểm tra số byte sẵn có trước khi đọc trường và chỉ sao chép các trường telemetry cần dùng, chẳng hạn subtype, channel, RSSI và các địa chỉ theo hợp đồng. `uptime_ms` ghi thời điểm quan sát theo clock của sensor để detector có thể tính khoảng cách thời gian ngay cả khi các event phải chờ UART.
2. **Bounded queue.** Hàng đợi có sức chứa cố định giúp callback chuyển metadata sang task xuất mà không chờ UART. Khi nhiều frame đến trong thời gian ngắn và queue đầy, chính sách drop và bộ đếm cho biết bao nhiêu record đã bị loại ở bước này.
3. **Serialize qua UART.** Task xuất chuyển metadata thành JSON v1, đặt `WIDS:` ở đầu dòng và LF ở cuối. Collector bóc prefix, gọi parser dùng chung và gắn `received_at` theo UTC lúc host nhận đủ dòng. Đây là điểm nối trực tiếp với đường Live đã kiểm thử ở Day 4. [Wire framing](../ARCHITECTURE.md#firmware-wire-framing) · [Telemetry v1](../../schemas/telemetry-v1.schema.json)

Ví dụ synthetic, một `beacon` có `channel = 6`, `rssi = -47` và `uptime_ms = 1200`. Khi UART ghi record sau một khoảng chờ trong queue, JSON vẫn mang `uptime_ms = 1200`, còn envelope nhận UTC của host. Trong ca kiểm thử queue đầy, giả sử policy là loại record mới. Hai record đang chờ vẫn ra theo thứ tự, record mới không xuất hiện trên UART và bộ đếm drop tăng một. Ca này kiểm tra hành vi quá tải ở firmware, còn việc đọc dòng đúng định dạng thuộc bài kiểm tra serializer và parser.

## Câu hỏi phỏng vấn

1. Vì sao nên tách phần nhận metadata và task ghi UART? Nếu queue đầy, làm sao đo được số event bị mất?
2. `uptime_ms` và `received_at` được lấy ở đâu? Clock nào phù hợp cho sliding window của detector?
3. Build thành công, kiểm thử synthetic và physical Live chứng minh được những phần nào của pipeline?
4. Một sensor theo dõi một channel có giới hạn gì khi đánh giá kết quả detector?

## Block 1 baseline build

**PASS** ngày 03/12/2026. `idf.py --version` báo `ESP-IDF v6.1.1`. Build scaffold trong thư mục mới thoát mã `0` và tạo `esp32_wids.bin` có kích thước `142.112 byte`. Metadata xác nhận target `esp32` và flash cấu hình `4 MB`. [Kết quả và lệnh tái hiện](../PROGRESS.md#day-5-block-1-esp-idf-scaffold-baseline)

**Baseline build** là lần build dùng làm mốc trước khi thêm mã firmware. SDK cung cấp công cụ cấu hình, biên dịch và liên kết. `IDF_TARGET` chọn họ chip mà toolchain và framework phải build cho. `sdkconfig` chứa giá trị cấu hình project, trong đó flash size là giá trị toolchain dùng để cấu hình image. Dung lượng flash vật lý `4 MB` đến từ lần nhận diện board trước đó. [Bằng chứng nhận diện board](../PROGRESS.md#esp-idf-and-esp32-scaffold-build)

Luồng kiểm tra đi từ SDK đang chạy → bản sao `sdkconfig` → build trong thư mục mới → kiểm tra `.bin` và metadata đầu ra. Ví dụ, lần đầu CMake dừng khi Ninja gọi compiler trong sandbox. Cùng scaffold, SDK và cấu hình đã build thành công khi chạy lại ngoài sandbox. Đọc log ở bước compiler giúp khoanh vùng vấn đề vào môi trường thực thi trước khi sửa mã C. C01 sẽ dùng bằng chứng build của firmware passive sensor ở block 3.

### Câu hỏi phỏng vấn cho block 1

1. Vì sao cần build scaffold trong thư mục mới trước khi thêm firmware sensor?
2. `IDF_TARGET=esp32` và flash cấu hình `4 MB` ảnh hưởng đến build theo những cách nào?
3. Khi CMake lỗi ở bước compiler test, bạn đọc bằng chứng nào trước để phân biệt lỗi môi trường với lỗi mã nguồn?

## Block 2 firmware passive sensor

Callback RX nhận metadata từ Wi-Fi driver, kiểm tra loại frame, trạng thái nhận, channel và độ dài đủ cho header. Decoder C đọc subtype và địa chỉ từ header, rồi đối chiếu BSSID của AP lab. Giá trị `uptime_ms` được lấy ở callback. Task ứng dụng nhận một bản sao event có kích thước cố định, tạo trọn dòng `WIDS:` trong buffer và ghi qua UART. Collector tiếp tục gắn `received_at` sau khi nhận đủ dòng. [Thành phần firmware](../../firmware/main/README.md) · [Hợp đồng serial](../ARCHITECTURE.md#firmware-wire-framing)

**FIFO** lấy event theo thứ tự đưa vào. Queue nằm trong mã C thuần để kiểm tra cùng thuật toán trên host. Phần ESP-IDF dùng một vùng khóa ngắn cho thao tác sao chép hoặc đọc event, rồi báo task UART có dữ liệu bằng FreeRTOS task notification. Khi đầy, queue tăng bộ đếm drop và giữ các event cũ. Một task ứng dụng làm nhiệm vụ ghi UART, nơi thời gian chờ truyền byte nằm ngoài callback.

Ví dụ synthetic, ba event có `uptime_ms` lần lượt `1`, `2` và `3` vào queue hai chỗ khi UART đang bận. Queue giữ `1` và `2`, bỏ `3` và tăng drop lên `1`. Sau khi lấy `1`, queue có thể nhận `4` và xuất tiếp `2`, `4`. Một ca riêng lấy metadata của subtype `deauthentication` từ header synthetic rồi đưa đầu ra serializer C qua Live adapter giả lập. Các ca này kiểm tra đường mã và hợp đồng dữ liệu. Live RF cần bằng chứng từ ESP32 trong lab đủ điều kiện. [Ca kiểm thử và lệnh Windows](../../firmware/README.md#offline-sensor-checks)

### Câu hỏi phỏng vấn cho block 2

1. Vì sao callback sao chép từng trường metadata sang queue trước khi trả quyền điều khiển cho driver?
2. Với queue FIFO đã đầy, bỏ event mới ảnh hưởng thế nào đến thứ tự event và độ đầy đủ quan sát của detector?
3. Làm sao chứng minh một dòng do serializer C tạo có thể đi qua parser thật, và bằng chứng Live RF bổ sung điều gì?

## Block 3 build sạch và hợp đồng telemetry

**Build sạch** tạo lại cache CMake, file object và firmware trong thư mục build mới. Hai bản build dùng cùng mã nguồn, target `esp32` và cấu hình flash `4 MB`. Bản kiểm tra mặc định bỏ các giá trị `CONFIG_WIDS_*` khỏi đầu vào để Kconfig tự sinh trạng thái RF. Bản compile nhánh RX dùng `sensor_id`, channel và BSSID synthetic để kiểm tra biên dịch và liên kết phần receiver.

Luồng kiểm thử offline đi từ header synthetic → decoder C → queue FIFO → serializer C → Live adapter giả lập → parser và schema v1. Ví dụ, test queue hai chỗ giữ hai event đầu và tăng `dropped` đúng một khi event thứ ba đến. Test serializer dùng buffer vừa đủ và buffer thiếu một byte, rồi đưa một dòng do C tạo vào parser thật để kiểm tra `uptime_ms` và UTC `received_at`. Hai profile build và các ca synthetic cung cấp bằng chứng cho bước biên dịch và hợp đồng dữ liệu. Lần chạy trên board cung cấp bằng chứng riêng cho Wi-Fi driver, UART vật lý và phạm vi thu RF. [Bằng chứng Block 3](../PROGRESS.md#day-5-block-3-clean-build-and-wire-contract)

### Câu hỏi phỏng vấn cho block 3

1. Vì sao tạo thư mục build mới và bỏ override khỏi bản sao cấu hình khi kiểm tra giá trị mặc định của Kconfig?
2. Làm sao kiểm tra serializer xử lý đúng khi buffer thiếu một byte so với dung lượng cần thiết?
3. Qua được parser và schema với serial giả lập chứng minh điều gì, và phần nào cần lần chạy trên ESP32 để xác nhận?

## Block 4 nghiệm thu offline

**Framing** là quy ước phân định record trên luồng byte. Firmware dùng prefix `WIDS:` ở đầu dòng và LF ở cuối. Diagnostics dùng prefix `wids:` viết thường. Live adapter nhận bytes theo từng lần đọc, giữ đoạn chưa đủ dòng qua timeout, và chỉ chuyển dòng telemetry hoàn chỉnh vào parser. Kiểm thử dùng đầu ra của serializer C để đối chiếu đúng hợp đồng giữa firmware và collector. [Bằng chứng Block 4](../PROGRESS.md#day-5-block-4-offline-firmware-evidence)

Ví dụ, serial giả lập trả một diagnostic và hai byte `WI`, sau đó timeout. Lần đọc tiếp theo trả phần còn lại của record trước LF. Lần cuối trả LF và một diagnostic khác. Collector phải tạo đúng một event, giữ `uptime_ms = 1200`, gọi clock nhận đúng một lần và ghi nhận không có lỗi parser. Đây là bằng chứng offline về việc tách dòng và nhận telemetry qua các ranh giới đọc khác nhau.

Sensor quan sát một primary channel và lọc theo BSSID lab đã cấu hình. Queue chỉ đếm các event bị loại tại hàng đợi. Số frame thất lạc trước khi vào queue cần bằng chứng đo riêng. Nhận beacon từ hotspot qua driver trên ESP32 và ghi nhận dòng UART thật là hai phần của lần kiểm thử Live khi đủ điều kiện lab và anten. [Giới hạn vùng quan sát](../THREAT_MODEL.md#device-and-detection-limits)

### Câu hỏi phỏng vấn cho block 4

1. Vì sao adapter cần giữ phần prefix đang đọc dở qua một lần timeout?
2. Hai diagnostic xen quanh một record hợp lệ cần ảnh hưởng thế nào đến số lần gọi clock và số lỗi parser?
3. Bộ đếm drop của queue đo loại mất dữ liệu nào, và cần đo gì để đánh giá độ đầy đủ của thu RF?

## Kiểm thử Live trên ESP32

**Beacon** là management frame mà AP phát định kỳ để thông báo sự hiện diện của mạng. Một beacon phù hợp cho lần kiểm thử thụ động vì hotspot lab tạo sẵn nguồn tín hiệu. Anten ngoài và phạm vi lab được xác nhận trước khi quan sát. ESP32 lọc đúng channel và BSSID, chuyển metadata qua USB–UART và collector kiểm tra dòng `WIDS:` bằng parser và schema v1. [Bằng chứng Live](../PROGRESS.md#december-5-physical-live-lab-run)

Trong lần chạy ngày 05/12, collector nhận một `beacon` thật trên kênh `11` qua `COM4`. Event mang `rssi = -18 dBm` và `uptime_ms = 14018`. Windows nhận đủ dòng lúc `17:55:07.533` theo giờ Việt Nam và gắn `received_at = 2026-12-05T10:55:07.533Z`. BSSID dùng để đối chiếu trong bộ nhớ. Bằng chứng lưu lại chỉ gồm bộ đếm, thời gian, subtype, channel và RSSI. Kết quả xác nhận một lượt thu và parse hoàn chỉnh. Đánh giá độ phủ, mất frame và khả năng phát hiện cần các ca kiểm thử tương ứng.

### Câu hỏi phỏng vấn về Live

1. Bằng chứng nào xác nhận frame đã đi qua cả Wi-Fi driver lẫn USB–UART?
2. Vì sao cần đối chiếu cả BSSID và channel để xác định beacon thuộc hotspot lab?
3. Vì sao `uptime_ms = 14018` và `received_at` mô tả hai thời điểm theo hai clock khác nhau?
