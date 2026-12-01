# Prototype detector Day 3 · Block 2

Ngày 01/12/2026, Asia/Saigon. Prototype nhận envelope đã validate từ `iter_replay` và trả `BurstDecision` trong bộ nhớ khi rule kích hoạt. Quyết định giữ `sensor_id`, subtype, uptime và bằng chứng số đếm. BSSID dùng cho phân nhóm nội bộ. Bước xuất alert JSON và gắn timestamp UTC thuộc block 4. [Cách gọi API](../../detection/README.md#offline-prototype)

## Luồng dữ liệu và lý do chọn thiết kế

```mermaid
flowchart LR
    Config["TOML hợp lệ"] --> Detector["Burst detector"]
    Input["JSONL synthetic"] --> Replay["Replay và validation"]
    Replay --> Detector
    Detector --> State["Phiên sensor, cửa sổ và cooldown"]
    Detector --> Decision["BurstDecision khi rule kích hoạt"]
```

- **`BurstConfig`** đọc TOML một lần và báo lỗi theo tên trường. Các giới hạn dùng chung với alert v1 được đọc từ schema hiện có để cấu hình và bằng chứng đầu ra dùng cùng contract.
- **`ManagementFrameBurstDetector.observe`** nhận một envelope hợp lệ mỗi lần. Detector dùng `telemetry.uptime_ms` nên việc đổi tốc độ Replay hay thời gian host không đổi kết quả đếm. Uptime giảm thay toàn bộ state của sensor đó, kể cả khi sự kiện báo hiệu phiên mới bị lọc theo subtype hoặc BSSID.
- **FIFO** là hàng đợi vào trước ra trước. Trong cùng phiên, uptime tăng hoặc giữ nguyên, nên observation hết hạn nằm ở đầu hàng đợi. Một hàng đợi thứ hai theo dõi deadline cooldown. Detector cập nhật bộ đếm theo nhóm trước khi kiểm tra cooldown, nên các sự kiện đến trong khoảng chờ vẫn đóng góp vào lần phát hiện tiếp theo. Mỗi sensor giữ một phiên trong bộ nhớ đến hết vòng đời detector.

API tách khỏi cách đọc file và cách xuất JSON. Nhờ vậy test có thể đưa cùng chuỗi envelope vào rule để kiểm tra từng quyết định. Một burst vẫn là tín hiệu cần triage vì hoạt động hợp lệ cũng có thể vượt ngưỡng. [Đặc tả rule](../../detection/README.md#management_frame_burst-contract)

## Ví dụ đã kiểm thử

Sáu frame synthetic thuộc cùng sensor, BSSID và subtype. Rule có ngưỡng **3 frame**, cửa sổ **1.000 ms** và cooldown **500 ms**. [Test Replay và detector](../../tests/unit/test_detection.py)

```mermaid
flowchart TD
    A["100 ms · còn 100 · đếm 1"] --> B["400 ms · còn 100, 400 · đếm 2"]
    B --> C["1100 ms · loại 100 vì vừa đủ 1000 ms tuổi<br/>Còn 400, 1100 · đếm 2"]
    C --> D["1200 ms · còn 400, 1100, 1200 · đếm 3<br/>Phát quyết định · cooldown đến 1700 ms"]
    D --> E["1699 ms · loại 400, thêm 1699<br/>Còn 1100, 1200, 1699 · đếm 3 · chờ 1 ms"]
    E --> F["1700 ms · còn 1100, 1200, 1699, 1700 · đếm 4<br/>Cooldown vừa hết · phát quyết định tiếp"]
    classDef trigger fill:#e1f4ec,stroke:#006652,color:#063c30
    classDef wait fill:#fff0d9,stroke:#854600,color:#673700
    class D,F trigger
    class E wait
```

Tại `1100 ms`, cửa sổ là `(100, 1100]`. Dấu ngoặc tròn loại frame ở `100 ms`. Tại `1699 ms`, cooldown ngăn phát quyết định và frame mới vẫn vào bộ đếm. Vì vậy, tại `1700 ms`, số đếm tăng lên **4** đúng lúc cooldown kết thúc.

## Câu hỏi phỏng vấn

1. Vì sao `observe` có thể nhận dữ liệu từ Replay hoặc Live qua cùng kiểu envelope?
2. Vì sao hàng đợi FIFO phù hợp để loại observation hết hạn theo uptime trong một phiên sensor?
3. Nếu cooldown đã hết mà số đếm tụt dưới ngưỡng thì detector trả về gì?
4. Vì sao cần cập nhật trạng thái phiên của sensor trước khi lọc subtype hoặc BSSID?
