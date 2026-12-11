# Đề xuất kiến trúc ESP32-WIDS cho nhiều site

Ngày 11/12/2026, Asia/Saigon. Đây là đề xuất để duyệt. Kiến trúc hiện tại đã có bằng chứng thu một beacon trong lab qua USB Serial và tạo alert từ Replay synthetic. Day 6 kiểm chứng luồng alert qua Wazuh. [Kiến trúc hiện tại](../ARCHITECTURE.md) · [Kế hoạch Day 6](22-day-6-workload-breakdown.md)

## Ba phương án

| Phương án | Lợi thế | Chi phí hoặc giới hạn |
| --- | --- | --- |
| ESP32 gửi telemetry đến một collector trung tâm | Dùng một detector Python. Dễ cập nhật rule và có thể đối chiếu dữ liệu nhiều nguồn tại một chỗ. | WAN mang toàn bộ sự kiện đã lọc. Collector trung tâm phải chịu tải tăng theo số sensor. Khi site mất đường truyền, phân tích tại trung tâm bị gián đoạn cho site đó. |
| ESP32 tự detect và gửi alert thẳng đến Wazuh | Lưu lượng WAN phụ thuộc số alert. Mỗi sensor có thể tự đưa ra quyết định cho luồng nó thu được. Phù hợp để thử tại điểm ít sensor và thiếu gateway. | Phải duy trì detector C tương đương detector Python, cấu hình và firmware theo từng thiết bị, cùng chính sách retry và đồng hồ UTC cho alert. Syslog trực tiếp cần đường truyền riêng được bảo vệ. Wazuh chỉ có dữ liệu mà thiết bị gửi lên để điều tra. |
| Gateway phân tích tại từng site, Wazuh tập trung | Tái sử dụng detector Python, giới hạn telemetry trong site và gửi alert đã lọc về một nơi. Có thể tăng số gateway theo site hoặc chia một site lớn thành nhiều vùng thu. | Cần gateway chạy liên tục, theo dõi sức khỏe và dung lượng hàng đợi. Gateway hỏng làm gián đoạn các sensor đang phụ thuộc vào nó. |

Gửi telemetry nghĩa là chuyển các trường metadata cần cho detection qua mạng ứng dụng. Giữ dữ liệu thu trong phạm vi lab được phép và xuất alert theo chính sách ẩn BSSID hiện có. [Giới hạn sensor](../ARCHITECTURE.md#firmware-wire-framing) · [Alert schema](../../schemas/security-alert-v1.schema.json)

## Kiến trúc đề xuất

Chọn gateway tại từng site khi các site có mạng nội bộ và đường truyền riêng về Wazuh. Gateway là máy chạy collector, detector và Wazuh Agent. Site có thể là một chi nhánh hoặc một khu vực quản trị có đường mạng chung. [Kênh truyền của Wazuh Agent](https://documentation.wazuh.com/current/getting-started/components/wazuh-agent.html)

```mermaid
flowchart LR
    subgraph A["Site A"]
        A1["ESP32 tại các vùng trong site"]
        GA["Gateway A<br/>Collector → Python detector → Alert JSONL → Wazuh Agent"]
        A1 -->|"Metadata qua USB hoặc mạng LAN"| GA
    end
    subgraph B["Site B"]
        B1["ESP32 tại các vùng trong site"]
        GB["Gateway B<br/>Collector → Python detector → Alert JSONL → Wazuh Agent"]
        B1 -->|"Metadata qua USB hoặc mạng LAN"| GB
    end
    subgraph C["SOC trung tâm"]
        M["Wazuh Manager → Indexer → Dashboard"]
    end
    GA -->|"Alert qua đường mạng riêng"| M
    GB -->|"Alert qua đường mạng riêng"| M
```

- **Sensor đến gateway.** Dùng USB Serial cho demo hiện tại. Nếu khoảng cách trong site cần kết nối qua LAN, bổ sung đầu vào IP dùng chung validator và detector. Với ESP32-WROOM-32U, bố trí sensor theo băng 2,4 GHz và kênh/AP cần phủ. Số lượng sensor tăng độ phủ theo vị trí và kênh. [ESP32-WROOM-32U RF characteristics](https://documentation.espressif.com/esp32-wroom-32d_esp32-wroom-32u_datasheet_en.pdf#page=29) · [Wire contract](../ARCHITECTURE.md#firmware-wire-framing)
- **Gateway đến Wazuh.** Ánh xạ `sensor_id` đến site/vùng qua inventory. Detector giữ cửa sổ riêng cho từng sensor và có thể xử lý tiếp trong site khi WAN gián đoạn, miễn là đường sensor → gateway còn hoạt động. Nếu yêu cầu giữ alert qua thời gian mất WAN, thiết kế hàng đợi alert có dung lượng và thời hạn lưu cấu hình được. Đo số alert chờ, đã gửi lại, trùng và bị bỏ. [Detector contract](../../detection/README.md#management_frame_burst-contract)
- **Chuyển tiếp nhiều hop.** Dùng hạ tầng IP của site cho khoảng cách giữa các khu vực và đường truyền riêng cho các chi nhánh. Cân nhắc ESP-WIFI-MESH ở vùng thiếu phủ sóng hạ tầng nếu đo được độ phủ và tải đủ dùng. Mesh chuyển metadata qua nhiều hop và cần một root để đi ra mạng IP. [ESP-WIFI-MESH](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/network/esp-wifi-mesh.html)

Giữ detection theo từng sensor vì `uptime_ms` chỉ có ý nghĩa trong một phiên sensor. Hai sensor có thể cùng quan sát một frame. Nối hai dòng telemetry và cộng đếm có thể tạo burst giả. Dashboard có thể đối chiếu các alert theo site và thời gian UTC. Correlation cấp frame giữa các sensor cần thiết kế định danh và đồng bộ thời gian riêng.

## Ví dụ thiết kế và cách kiểm chứng

Giả sử 100 sensor, mỗi sensor gửi 10 metadata event/giây với khoảng 250 byte/event. Gửi toàn bộ về trung tâm tạo khoảng 250 kB/giây, tương đương 21,6 GB/ngày ở tầng ứng dụng, trước overhead và với tải không đổi. Đây là phép tính dung lượng theo giả định. Muốn biết tải triển khai cần đo tốc độ metadata và alert trong lab.

Trong pilot synthetic, cho sensor A và B mỗi sensor 12 sự kiện trong cùng cửa sổ 10 giây với ngưỡng 20. Cả hai đều cho 0 alert. Đưa riêng A đến 20 thì dự kiến có một alert mang `sensor_id` của A. Kiểm tra tiếp tải sự kiện tại gateway, tỷ lệ bỏ, độ trễ đến Dashboard và hành vi khi ngắt rồi nối lại WAN. Đối chiếu kết quả với đường Replay hiện có. [Ví dụ Replay](../../collector/README.md#local-security-alert-demo)

## Câu hỏi phỏng vấn

1. Vì sao đặt detection tại site giảm tải WAN dù sensor vẫn tạo cùng số metadata event?
2. Nếu hai sensor thấy cùng một frame, correlation ở trung tâm cần thêm thông tin gì trước khi đếm chung?
3. Gateway hỏng và WAN mất ảnh hưởng khác nhau thế nào đến detection tại site và alert trên Dashboard?
4. Bạn sẽ chọn detector trên ESP32 thay cho gateway trong điều kiện triển khai nào?
