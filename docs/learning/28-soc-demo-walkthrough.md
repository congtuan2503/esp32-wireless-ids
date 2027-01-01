# 28 · Từ 20 frame đến quyết định của SOC

**Kịch bản trình bày 10 phút · Day 7, Block 3B · 26/12/2026**

Mở [runbook tiếng Anh](../demos/soc-demo-walkthrough.md) bên cạnh PowerShell. Các đoạn trích dưới đây là lời gợi ý để nói. Mỗi phần có thao tác, điều cần chỉ ra và câu chuyển ý. Câu hỏi xuyên suốt buổi demo là **vì sao frame thứ 20 tạo cảnh báo, nhưng analyst vẫn có thể đóng ca?**

## Chuẩn bị trước giờ trình bày

- Từ thư mục gốc repo trên Windows 11, dùng môi trường Python của dự án. Chạy [khối chuẩn bị](../demos/soc-demo-walkthrough.md#before-the-clock-starts) một lần trong PowerShell. Giữ nguyên cửa sổ này để chạy hai lệnh ở phần 2 và 3. Nếu tập lại, chạy lại khối chuẩn bị để có thư mục mới.
- Mở [mô hình tương tác](25-wids-flow.html) từ bản sao trên máy. Chọn **Replay** và **Burst · 20 frame**. Trang minh họa bằng dữ liệu có sẵn. Kết quả chạy mới sẽ hiện trong PowerShell.
- **Offline mặc định.** Mở sẵn [hồ sơ F07](../evidence/live-to-wazuh-f07.md#evidence-chain) trong Markdown viewer trên máy. Có thể trình bày cả buổi mà không cần board, mạng hoặc SIEM.
- **Hybrid tùy chọn.** Chuẩn bị phiên Dashboard riêng đã được cấp quyền. Trước khi chia sẻ màn hình, kiểm tra quyền xem Events và khả năng tìm lại bản ghi ngày 23/12. Chỉ trình bày trường đã lọc. Nếu giao diện lộ thông tin máy, hãy chia sẻ bảng trong runbook và giữ cửa sổ Dashboard riêng tư.

## 1. Đặt bài toán · 0:00–1:00

**Thao tác.** Chỉ vào hai đường trên [sơ đồ hệ thống](../demos/soc-demo-walkthrough.md#1-explain-the-two-paths--000100). Dừng ở điểm kết thúc của từng đường.

> Khi có người báo Wi-Fi bị gián đoạn, SOC cần biết sensor đã quan sát được gì và có dấu hiệu nào đáng điều tra. ESP32 thu thụ động metadata của management frame. Python kiểm tra dữ liệu và tìm các cụm frame xuất hiện dồn dập, gọi là burst.
>
> Hôm nay em dùng hai file dữ liệu tổng hợp có kết quả dự kiến rõ ràng. Replay và Live dùng chung logic phát hiện nên mình có thể quan sát chính xác thời điểm detector đổi quyết định. Phần Wazuh sẽ dùng một phiên lab riêng đã được ghi nhận.

## 2. Dừng ngay dưới ngưỡng · 1:00–2:00

**Thao tác.** Chạy `Invoke-WidsDemoReplay -Scenario benign`. Chỉ vào hai dòng `Accepted records: 19` và `Alerts written: 0`.

> Có hai bộ đếm. Số 19 cho biết hệ thống đã đọc được 19 bản ghi hợp lệ. Số 0 cho biết chưa có nhóm nào đạt ngưỡng. Nhìn vào cả hai số giúp mình phân biệt tình huống dưới ngưỡng với tình huống chưa nhận được dữ liệu.
>
> Bây giờ em sẽ chạy một bộ dữ liệu có thêm đúng một frame cùng nhóm. Theo anh chị, detector phải đợi đủ 10 giây mới báo hay có thể báo ngay?

## 3. Quan sát frame thứ 20 · 2:00–3:00

**Thao tác.** Chạy [khối positive](../demos/soc-demo-walkthrough.md#3-reach-the-threshold--200300). Chỉ vào 20 record, 1 alert. Nếu cần minh họa, dùng **Chạy 20 frame** trong mô hình và so sánh bước 19 với bước 20.

> Detector báo ngay tại frame thứ 20, khi đồng hồ uptime của sensor chỉ 2.000 mili giây. Mười giây là khoảng nhìn lại của cửa sổ trượt. Mỗi frame đến, detector loại các frame đã hết hạn rồi kiểm tra số lượng còn lại.
>
> Mỗi lần chạy bắt đầu với bộ đếm mới. Trong từng lần, detector đếm riêng theo sensor, BSSID và subtype. Ví dụ, 10 deauthentication cộng 10 disassociation vẫn chỉ là hai nhóm có 10 frame. Sau khi báo, cooldown 30 giây hạn chế cảnh báo lặp của cùng nhóm.

**Nếu được hỏi vì sao chọn 20.** Đây là ngưỡng cấu hình để kiểm thử hai phía của một điều kiện. Để chọn ngưỡng triển khai cần quan sát baseline của mạng và đo tỷ lệ cảnh báo sai. [Thuật toán và các ca biên đã kiểm tra](24-day-7-workload-breakdown.md#prototype-trước-block-3b)

## 4. Đọc bằng chứng trong JSON · 3:00–4:30

**Thao tác.** Dùng dòng JSON vừa in trong PowerShell. Chỉ lần lượt vào `rule_id`, `sensor_id`, `timestamp` và `evidence`.

> Python đã tạo alert WIDS-MGMT-BURST cho lab-sensor-01. Con số 20 trong event_count là số đã quan sát, còn 20 trong threshold là điều kiện cấu hình. Cả hai bằng nhau trong cửa sổ 10.000 mili giây. Mức ưu tiên ứng dụng gán là medium.
>
> BSSID giúp phân nhóm trong detector. Khi tạo alert, hệ thống đặt BSSID thành null và loại MAC nguồn, MAC đích. Nhờ vậy SOC nhận được lý do cảnh báo, nhưng cần thêm dữ liệu được cấp quyền để xác định AP cụ thể.
>
> Dòng này là snapshot trên máy, tức kết quả của một lượt Replay. Timestamp là lúc máy tạo alert theo UTC. Từ đây em chuyển sang hồ sơ ngày 23/12 để xem một alert khác đã tới Wazuh như thế nào.

## 5. Truy vết F07 · 4:30–6:30

**Thao tác.** Chọn một cách xem. Dùng [bảng đối chiếu](../demos/soc-demo-walkthrough.md#5-correlate-one-historical-event--430630) cho cả hai.

| Chế độ | Thao tác và lời chuyển |
| --- | --- |
| Offline | Mở các dòng Source, Forwarding, Manager và Dashboard trong hồ sơ F07. Nói “Em đang đối chiếu kết quả đã ghi nhận trong lab ngày 23/12.” |
| Hybrid | Trong Events, chọn ngày 23/12/2026 từ 19:45 đến 19:50 giờ Việt Nam, tương ứng 12:45–12:50 UTC. Lọc `agent.id: "002" AND rule.id: "110100"`. Xác minh ID và các trường bên dưới trước khi nói “Đây là bản ghi lịch sử đang xem lại trên Dashboard.” |

> Có ba phép thử riêng. ESP32 thật đã chuyển 129 bản ghi qua USB, gồm 126 beacon và 3 probe response, không có burst. Ngày 11/12, người vận hành đã nối alert Replay vào log để thử đường chuyển log. Đến F07 ngày 23/12, đầu vào Serial được mô phỏng. Live collector tự ghi nối alert vào log trong lúc đang chạy. Agent, Manager và Dashboard đều là hệ thống thật của lab.
>
> Ở F07, em đối chiếu ID 1798029980.12275 giữa Manager và Dashboard. Thời điểm ứng dụng tạo alert là 12:46:20.044 UTC, Manager ghi nhận lúc 12:46:20.783 UTC. Sensor và bộ đếm cũng khớp. Python đã đếm frame. Wazuh nhận diện JSON theo rule 110100 và gán level 7.

**Nếu không tìm thấy sự kiện.** Nói “Em chưa xác minh lại được bản ghi qua Dashboard trong phiên này. Em sẽ dùng hồ sơ đã xác minh để giải thích cách đối chiếu.” Trở lại Offline. Không gửi lại alert. Không dùng chênh lệch hai timestamp của một ca để cam kết độ trễ.

## 6. Đóng ca hay chuyển cấp? · 6:30–9:00

**Thao tác.** Mở [sơ đồ triage và mẫu DEMO-001](../demos/soc-demo-walkthrough.md#6-make-a-triage-decision--630900). Hỏi người xem họ sẽ xử lý thế nào nếu cùng alert xuất hiện ngoài giờ kiểm thử.

> Triage là bước đánh giá cảnh báo để quyết định đóng ca, tiếp tục theo dõi hay chuyển cấp. Trong DEMO-001, sensor, thời gian và số đếm trùng với phiên mô phỏng đã lên lịch. Detector đã làm đúng nhiệm vụ. Em đề xuất đóng ca với lý do hoạt động kiểm thử dự kiến và dẫn chứng F07. Chưa có bằng chứng người dùng bị gián đoạn.

**Đổi giả định.** Giữ nguyên JSON, bỏ thông tin về buổi kiểm thử. Dựa vào [playbook](../playbooks/wids-mgmt-burst-triage.md) để giải thích sự thay đổi quyết định.

| Bằng chứng bổ sung | Cách xử lý và lý do |
| --- | --- |
| Có thay đổi cấu hình AP đã xác nhận, phù hợp thời gian và giải thích được burst | Đóng ca là hoạt động lành tính, đính kèm bản ghi thay đổi. |
| Có một burst, chưa rõ nguyên nhân hoặc tác động | Giữ ca mở, xin log AP/controller và kiểm tra phản ánh từ client. |
| Burst lặp lại có nguồn độc lập xác nhận hoặc có gián đoạn dịch vụ trùng thời điểm | Chuyển cấp cho SOC hoặc đội mạng, ghi rõ địa điểm, thời gian, tác động và điều còn chưa rõ. |

> Cùng một cảnh báo có thể dẫn đến các quyết định khác nhau vì ngữ cảnh thay đổi. Việc vượt ngưỡng đủ để mở điều tra. Muốn kết luận về nguyên nhân và tác động, analyst cần bằng chứng bổ sung.

## 7. Kết luận · 9:00–10:00

> Hôm nay em đã cho thấy một frame thay đổi quyết định của detector như thế nào. Bằng chứng phần cứng xác nhận ESP32 nhận được metadata thật. Hồ sơ F07 xác nhận Live collector tự động chuyển cảnh báo tổng hợp tới Wazuh trong lab.
>
> Phần còn phải đánh giá là khả năng nhận diện burst ngoài thực tế, tỷ lệ cảnh báo sai, hiệu năng và khả năng vận hành nhiều điểm. Điều em có thể giải thích ngay bây giờ là vì sao cảnh báo xuất hiện, nó đi tới đâu và SOC dựa vào đâu để đóng ca.

## Câu hỏi phỏng vấn

1. **Nếu Replay đọc hết file trong một giây thì cửa sổ 10 giây còn ý nghĩa gì?** Detector dùng `uptime_ms` trong từng bản ghi. Tốc độ đọc file không quyết định khoảng cách giữa các sự kiện.
2. **Tại sao không tìm alert vừa tạo bằng ID của F07?** Replay tạo snapshot mới trên máy. ID Wazuh được gán trong phiên lab trước, khi Manager nhận alert từ đường Live.
3. **Vì sao Wazuh level 7 chưa đủ để kết luận có tấn công?** Level thể hiện cách Wazuh phân loại alert. Lịch kiểm thử, sự kiện trên AP và ảnh hưởng đến client mới giúp analyst xác định nguyên nhân và mức độ tác động.
4. **Tại sao chọn Offline làm mặc định?** Kết quả kiểm thử detector có thể tái lập từ hai fixture ngay cả khi không truy cập được Dashboard. Hybrid bổ sung việc tra cứu bản ghi lịch sử trong môi trường được phép.
