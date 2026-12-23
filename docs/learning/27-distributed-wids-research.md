# Sau MVP · Distributed WIDS cho doanh nghiệp nhiều chi nhánh

Ghi nhận ngày 23/12/2026, Asia/Saigon. Đây là ghi chú nghiên cứu để lựa chọn hướng pilot. Các đề xuất dưới đây chưa được duyệt triển khai và không thay đổi tiêu chí bàn giao MVP.

**Câu hỏi quyết định** — Với cùng vùng phủ và chất lượng cảnh báo, doanh nghiệp có thể giảm bao nhiêu chi phí vận hành mỗi chi nhánh khi dùng sensor độc lập và tận dụng gateway, SIEM hiện có?

Đọc cùng [ba phương án kiến trúc](23-multi-site-wids-architecture.md), [luồng Live và Wazuh](26-live-to-wazuh.md) và [hồ sơ F07](../evidence/live-to-wazuh-f07.md).

## Điểm xuất phát đã kiểm chứng

- **Phần cứng.** Trong phiên thụ động 15,11 giây, ESP32 chuyển 126 beacon và 3 probe response hợp lệ qua USB. Không có frame đủ điều kiện của rule. [Kết quả Block 4](../PROGRESS.md#live-to-wazuh-block-4-offline-verification)
- **Pipeline SOC.** Với Serial mô phỏng, 19 event tạo 0 alert, 20 event tạo 1 alert. Manager và Dashboard thật khớp cùng bản ghi khi Live còn mở. F07 xác nhận đường chuyển cảnh báo. Độ chính xác phát hiện ngoài thực địa, vận hành nhiều chi nhánh và khả năng phục hồi sau mất WAN vẫn cần đo riêng.
- **Giới hạn phần cứng.** ESP32-WROOM-32U hiện dùng băng 2,4 GHz. Cần khảo sát AP, channel và vùng phủ trước khi chọn số sensor. Nếu tài sản quan trọng dùng 5/6 GHz, đưa sensor hỗ trợ các băng tần đó vào pilot ngay từ đầu. [Datasheet Espressif, mục RF characteristics](https://documentation.espressif.com/esp32-wroom-32d_esp32-wroom-32u_datasheet_en.pdf#page=29)

## Ai đang giải quyết cùng bài toán?

Các nhận xét dựa trên tài liệu công khai của từng dự án hoặc nhà cung cấp. Chưa chạy benchmark đối đầu. Khi lập pilot, ghi lại phiên bản, giấy phép và điều kiện triển khai thực tế của từng phương án.

| Giải pháp và nguồn | Năng lực được mô tả | Quyết định cần kiểm chứng |
| --- | --- | --- |
| Nzyme · [Architecture](https://docs.nzyme.org/getting-started/architecture/) · [Locations](https://docs.nzyme.org/configuration/locations/) · [Network monitoring](https://docs.nzyme.org/wifi/monitoring/network-monitoring/) | Tap phân tán, quản lý theo địa điểm và ngưỡng phát hiện bất thường về frame ngắt kết nối. | Đối chứng trực tiếp cho multi-site. Đo công cài đặt, tải WAN, khả năng tự vận hành khi mất mạng và công sức chuyển cảnh báo sang SOC. |
| Kismet · [Remote capture](https://www.kismetwireless.net/docs/readme/remotecap/remotecap/) · [Alerts](https://www.kismetwireless.net/docs/readme/alerts/alerts/) | Thu nhận từ xa, phát hiện theo dấu hiệu và xu hướng bất thường. | Thử adapter nhận cảnh báo từ Kismet trước khi tự viết thêm driver. Đo phạm vi băng tần theo adapter thực tế và kiểm tra khả năng lọc định danh. |
| Cisco Meraki · [Air Marshal](https://documentation.meraki.com/Wireless/Operate_and_Maintain/User_Guides/Monitoring_and_Reporting/Air_Marshal) | Giám sát, cảnh báo và quản lý chính sách đối với AP trái phép trong hệ sinh thái Meraki. | Nếu site đã có sẵn chức năng này, đo phần quan sát tăng thêm và chi phí tích hợp log hiện có trước khi mua sensor mới. |
| HPE Aruba · [RAPIDS, Central on-premises 2.5.4](https://help.centralon-prem.arubanetworks.com/2.5.4/documentation/online_help/content/nms-on-prem/access-points/rogue-ap-mgmt/mon_security.htm) | Phát hiện và phân loại thiết bị rogue. Tài liệu phiên bản này nêu giới hạn với triển khai single-node. | Kiểm tra đúng model, phiên bản và quyền sử dụng tại site. Không suy rộng một cấu hình cho toàn bộ dòng sản phẩm. |
| Embedded · [M5 Deauth Detector](https://github.com/stewmoss/m5-deauth_detector) · [DetectWifiHack](https://github.com/CraftyZA/DetectWifiHack) · [M5StickC Plus detector](https://github.com/hoffmann-topos-lab/deauth_detector) | Các ví dụ cảnh báo trên thiết bị. Dự án M5Stack Cardputer còn mô tả ghi SD và gửi sự cố tới API. | Việc phát hiện trên vi điều khiển và gửi cảnh báo từ xa đã có tiền lệ. So sánh thêm khả năng quản lý đội thiết bị, kiểm thử tái lập và truy vết từng alert. |

[Wazuh](https://documentation.wazuh.com/current/getting-started/architecture.html) là nền tảng tiếp nhận và điều tra hiện có. Firewall, EDR và các nguồn log mạng khác có thể cung cấp ngữ cảnh để SOC kiểm tra sự cố. Cần xác định khoảng trống quan sát RF của từng khách hàng trước khi đề xuất thêm thiết bị.

## Hướng kiến trúc nên thử trước

Ưu tiên thử tại doanh nghiệp có nhiều hãng AP, có khu vực 2,4 GHz quan trọng và có sẵn gateway hoặc Wazuh. Ví dụ phù hợp để khảo sát là kho hàng, chuỗi bán lẻ và SME nhiều chi nhánh. Đây là giả thuyết về nhu cầu thị trường.

```mermaid
flowchart LR
    subgraph Site["Mỗi chi nhánh"]
        S["ESP32 và sensor khác"] --> V["Gateway · xác thực nguồn và schema"]
        V --> D["Detector riêng từng sensor và phiên"]
        D --> C["Đối chiếu alert trong site"]
        C --> Q["Hàng đợi bền vững"]
    end
    Q --> R["Đầu nhận trung tâm"]
    R --> W["Wazuh và SOC"]
    R -.->|Xác nhận lưu bền vững| Q
    V -.->|Sức khỏe và phiên bản| M["Quản lý tập trung"]
    M -.->|Cấu hình đã xác thực| V
```

- **Detection tại site.** Giữ metadata cần thiết trong site, gửi alert đã lọc và trạng thái sức khỏe. Với điểm đặt xa gateway, ưu tiên đánh giá Ethernet để đường truyền không phụ thuộc radio đang quan sát. USB vẫn phù hợp cho pilot gần gateway.
- **Tách trạng thái.** Gắn sensor với site và vùng qua inventory đã xác thực. Dùng `uptime_ms` theo từng phiên, dự kiến bổ sung `boot_id` và số thứ tự. Dùng UTC của gateway cho đối chiếu giữa nguồn, có tính đến sai lệch đồng hồ.
- **Ví dụ đếm trùng.** Hai sensor cùng thấy 12 frame. Với ngưỡng 20, mỗi detector phải tạo 0 alert. Cộng thành 24 sẽ báo sai. Nếu cả hai cùng vượt ngưỡng, SOC có thể nhóm hai alert thành một incident và giữ nguyên từng bằng chứng.
- **Mất WAN.** Pilot đầu giữ đường JSONL → Agent đã kiểm chứng. Nếu yêu cầu lưu và chuyển lại qua mất mạng, thử hàng đợi trên đĩa, ID ổn định và đầu nhận có xác nhận lưu bền vững. Kiểm tra riêng việc index vào Wazuh. Một lần flush local chưa chứng minh SOC đã nhận. Đo cả độ sâu queue, tuổi alert cũ nhất, bản trùng và số bị bỏ khi đầy đĩa.
- **Quản trị.** Theo dõi heartbeat và lần cuối nhận telemetry hợp lệ. Sensor còn phản hồi nhưng mất khả năng quan sát RF phải có trạng thái riêng. Thử rollout cấu hình có version, rollback và phân quyền theo site trước khi xây dashboard quản trị đầy đủ.

## Pilot để quyết định tự xây, tích hợp hay dừng

| Thứ tự | Thử nghiệm đề xuất | Dữ liệu cần có để quyết định |
| --- | --- | --- |
| 1. Khảo sát | Chọn hai site đại diện, kiểm kê AP, băng tần, gateway, SIEM và tính năng đã mua. Trao đổi với IT và SOC về sự cố gần đây. | Vùng thiếu quan sát, chi phí hiện tại và ví dụ cụ thể về quyết định mà dữ liệu RF sẽ giúp thay đổi. |
| 2. Đối chứng | So sánh giải pháp sẵn có, Nzyme, Kismet và ESP32-WIDS trên cùng phạm vi được phép. Dùng fixture có nhãn cho tình huống bất thường, quan sát thụ động cho baseline. | Precision, recall trên dữ liệu có nhãn, cảnh báo sai/site/ngày, tỷ lệ bỏ event, P95/P99 và phút triage. Tách kết quả synthetic và quan sát thật. |
| 3. Độ tin cậy | Một gateway với nhiều sensor thật và một site mô phỏng. Kiểm tra restart, mất sensor, mất WAN rồi nối lại và tải kéo dài. Mốc 72 giờ là đề xuất ban đầu. | Khả năng phát hiện mất quan sát, thời gian khôi phục, alert mất/trùng, CPU, RAM, đĩa và băng thông. |
| 4. Kinh tế | Tính chi phí cho cùng vùng phủ và cùng thời gian vận hành. So sánh hai kịch bản có sẵn gateway và phải mua mới. | Chi phí/site/tháng, thời gian triển khai/site, số site mỗi người quản trị được và chi phí xử lý cảnh báo sai. |

**Quy tắc quyết định.** Chốt ngưỡng cùng đội vận hành trước khi chạy. Nếu WLAN hiện có đã đủ, ưu tiên tích hợp log. Nếu Kismet hoặc Nzyme đáp ứng vùng phủ và giảm công vận hành, ưu tiên adapter hoặc dùng trực tiếp. Chỉ đầu tư phát triển fleet riêng khi sensor độc lập chứng minh được giá trị tăng thêm về vùng phủ, chi phí hoặc khả năng phục hồi.

**Ví dụ TCO để thay bằng báo giá thực.** Giả định 30 site, mỗi site 4 sensor giá 400.000 đồng, gateway 3 triệu đồng và phụ kiện, triển khai 1 triệu đồng/site. Chi phí ban đầu là 168 triệu đồng nếu mua gateway mới hoặc 78 triệu đồng nếu tận dụng được toàn bộ gateway. Chưa tính điện, lưu trữ, cloud, bảo trì, thay thiết bị, giấy phép và công SOC. Đây là phép tính giả định, chưa phải giá thị trường hay bằng chứng tiết kiệm.

## Câu hỏi phỏng vấn và thảo luận thiết kế

1. Site đã có WIDS trên AP. Bằng chứng nào đủ để quyết định mua thêm sensor độc lập?
2. Khi WAN mất, làm sao phân biệt alert đã ghi local, đã lưu ở trung tâm và đã xuất hiện trong SIEM?
3. Làm sao phân biệt sensor offline với sensor vẫn gửi heartbeat nhưng không còn quan sát được AP?
4. Vì sao cần so sánh chi phí trên cùng vùng phủ thay vì chỉ so giá mỗi board?
