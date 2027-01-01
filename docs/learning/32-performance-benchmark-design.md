# 32 · Thiết kế benchmark cho Python Replay

Ngày 01/01/2027 · [Thiết kế G05](../benchmarks/performance-design.md) · [Cấu hình Balanced](../../configs/benchmark.example.toml)

**G05 còn mở.** Mọi con số về hiệu năng dưới đây là mục tiêu đã duyệt hoặc ví dụ giải thích. Chưa có kết quả đo. Câu hỏi cần trả lời là máy Windows 11 xử lý được bao nhiêu bản ghi mỗi giây trong khi vẫn tạo đúng cảnh báo và giữ kín định danh.

## Ba cách nhìn cùng một luồng

```mermaid
flowchart TD
    A["Cùng một file JSONL tổng hợp"] --> B["Khởi động một lượt"]
    B --> C["Đo throughput cả luồng"]
    C --> D["Đo latency từng bản ghi ở lượt riêng"]
    D --> E{"Đủ 5 cặp?"}
    E -->|Chưa| C
    E -->|Đủ| F["Đo bộ nhớ với tracemalloc một lượt"]
    F --> G["Đối chiếu kết quả của từng lượt với lịch dự kiến"]
```

Mỗi lượt dùng detector mới và file đầu ra riêng. Kết thúc từng lượt phải kiểm tra cả vị trí phát hiện lẫn nội dung alert. Không cộng dữ liệu của lần trước vào lần sau.

- **Throughput** tính từ lúc vào `write_alerts` đến khi thay xong file snapshot. Reader đọc tuần tự khi writer yêu cầu quyết định. File có 10.000 bản ghi xử lý trong 20 giây sẽ đạt 500 bản ghi/giây. Đây là ví dụ tính toán.
- **Processing latency** tính từ ngay trước khi đọc bản ghi kế tiếp đến ngay sau khi `observe` trả kết quả. Với 10.000 mẫu đã xếp từ nhỏ đến lớn, p95 là mẫu thứ 9.500 và p99 là mẫu thứ 9.900. Chi phí ghi file nằm ngoài khoảng này.
- **Peak allocation** là đỉnh bộ nhớ do `tracemalloc` theo dõi ở lượt riêng. Công cụ này cũng tốn chi phí nên cần tách khỏi hai phép đo thời gian. Không thể lấy số này làm tổng RAM của tiến trình.

## Vì sao lịch W04 chỉ sinh một alert mỗi chu kỳ?

Trong [detector](../../detection/burst.py), `uptime_ms` giảm khiến trạng thái sensor được khởi tạo lại. Nếu chỉ nối nhiều bản sao của cùng fixture, phép thử có thể bỏ qua chính tình huống cooldown cần kiểm tra.

| Mốc thời gian của sensor | Điều kiện dự kiến ở W04 |
| --- | --- |
| 100 ms | Bản ghi đầu tiên của chu kỳ 1 |
| 2.000 ms | Bản ghi 20 đạt ngưỡng trong cửa sổ 10 giây, sinh alert |
| 2.100–10.000 ms | 80 bản ghi cùng nhóm đến khi cooldown vẫn còn hiệu lực |
| 32.000 ms | Hết cooldown tính từ alert đầu, không tự phát sinh alert |
| 40.100 ms | Chu kỳ 2 bắt đầu khi các quan sát cũ đã hết hạn |
| 42.000 ms | Bản ghi thứ 120 của file tạo alert thứ hai |

Thời gian trên thuộc dữ liệu. Replay không cần đợi 42 giây. Host dùng UTC để gắn thời điểm tiếp nhận và dùng `perf_counter_ns()` để đo thời gian xử lý.

## Đọc kết quả như thế nào?

Với mỗi workload, throughput trung vị của 5 lượt phải đạt **500 records/s**. Xét riêng p95 ≤ **2 ms** và p99 ≤ **5 ms**, mỗi tiêu chí cần ít nhất 4/5 lượt đạt. Đỉnh cấp phát Python phải ≤ **128 MiB**. Ghi lại cả lượt chậm nhất để điều tra biến động.

W01 kiểm tra chi phí khi không có alert. W02 xen dữ liệu thường với burst, W03 tăng tỷ lệ alert, W04 kiểm tra suppression. W05 tăng số chu kỳ W02 gấp mười và giữ nguyên số sensor. So sánh W02 với W05 giúp xem ảnh hưởng của độ dài file. Muốn kết luận về nhiều sensor cần thiết kế khác.

Nếu thiếu alert ở dòng 20 và tạo dư ở dòng 21, tổng số vẫn có thể đúng. Vì vậy mọi lượt đều phải khớp 100% vị trí và nội dung dự kiến, không được có bản ghi bị từ chối, cảnh báo trùng, sai schema hoặc lộ định danh. Đạt trên dữ liệu tổng hợp vẫn chưa cho biết độ chính xác ngoài môi trường RF.

[Kiểm tra cấu hình bằng PowerShell](../benchmarks/performance-design.md#design-checks-on-windows) chỉ đối chiếu lịch và thông số. Bước tiếp theo mới là thiết kế chi tiết runner và kiểm thử cách đo.

## Câu hỏi phỏng vấn

1. Vì sao thời gian chạy pytest và khoảng cách hai timestamp trong F07 không thể thay thế latency của Replay?
2. Nếu 5 lượt đều đạt throughput nhưng p99 vượt 5 ms ở 2 lượt, G05 có thể đạt không?
3. Tại sao W03 và W04 cùng có 10.000 bản ghi liên quan đến detector nhưng lại kỳ vọng lần lượt 500 và 100 alert?
4. Làm cách nào phát hiện một alert bị bỏ sót khi tổng số alert đầu ra vẫn đúng?
