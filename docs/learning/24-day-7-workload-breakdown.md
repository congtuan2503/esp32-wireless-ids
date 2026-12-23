# Day 7 — Demo lại và bàn giao MVP

Ngày 12/12/2026, Asia/Saigon. GitHub `main` và local `HEAD` khớp commit `ccaf080`. Day 6 đã có bằng chứng F01–F06. Bằng chứng Live ngày 05/12 ghi nhận một beacon từ ESP32 qua USB Serial. Bằng chứng Wazuh ngày 11/12 đi từ synthetic Replay qua Agent và Manager tới Dashboard riêng. Lần rà soát hôm nay chạy lại được 366 pytest trên Python 3.14.2. [Tiến độ và bằng chứng](../PROGRESS.md#december-12-day-7-workload-review)

## Block 3A

Ngày 23/12/2026, Asia/Saigon. [README](../../README.md) hướng dẫn chạy Replay trên Windows 11. [Kiến trúc](../ARCHITECTURE.md#architecture-diagram) giải thích các đường dữ liệu. [Threat model](../THREAT_MODEL.md#threats-and-controls) cho biết từng biện pháp kiểm soát còn giới hạn gì. [Kết quả kiểm tra G06](../PROGRESS.md#december-23-day-7-block-3a)

### Từ file alert đến bằng chứng trên Dashboard

```mermaid
flowchart TD
    A["Replay CLI"] --> B{"Có cấu hình detector?"}
    B -->|Không| C["Đếm record hợp lệ"]
    B -->|Có| D["Ghi snapshot alert của lượt chạy"]
    D --> E{"Có alert hợp lệ?"}
    E -->|Không| F["File rỗng nếu không có burst"]
    E -->|Có| G["Đối chiếu schema và BSSID đã ẩn"]
    G -.->|Người vận hành ghi nối| H["Log do Agent theo dõi"]
    H --> I["Manager và Dashboard"]
```

**Snapshot** lưu kết quả của một lượt chạy. Replay thay file khi hoàn tất. **Append** là ghi thêm dòng vào cuối file. Lab dùng hai file riêng vì Agent theo dõi dòng mới. Xem [quy trình đã dùng trong lab](../../wazuh/deployment/README.md#publish-a-synthetic-alert). Một file snapshot có nội dung chỉ xác nhận kết quả local. Cần đối chiếu timestamp và rule tại Manager và Dashboard để xác nhận ingestion.

**Ví dụ.** Cấu hình mẫu nhận 2 record và chỉ in bộ đếm. Khi bật detection, fixture benign có 19 record và tạo file rỗng. Fixture positive có 20 record và tạo một alert với `evidence.bssid = null`. Nếu dùng lại cùng đường dẫn rồi chạy benign, snapshot mới sẽ thay kết quả positive. Demo dùng hai đường dẫn để giữ đủ bằng chứng. Lần kiểm tra Block 3A kết thúc ở file local. Mũi tên nét đứt minh họa bước riêng trong bằng chứng Wazuh ngày 11/12.

### Câu hỏi phỏng vấn cho Block 3A

1. Vì sao lệnh mặc định in `Accepted records: 2` mà không tạo file alert? Cần thêm hai đường dẫn cấu hình nào?
2. Khi Replay trả exit code `1`, làm sao phân biệt một dòng bị loại với lỗi nghiêm trọng khiến snapshot cũ còn nguyên?
3. Vì sao một beacon thật qua USB Serial và một alert Replay xuất hiện trên Dashboard chưa chứng minh đường truyền Live liên tục đến SIEM?

## Block 2A và 2B

Ngày 23/12/2026, Asia/Saigon. Đã rà 11 mục còn mở và chấp nhận thêm 6 mục. [Checklist](../ACCEPTANCE_CHECKLIST.md) đạt **44/49** trên working tree tại thời điểm kết thúc Block 2. [Bảng bằng chứng](../PROGRESS.md#december-23-day-7-blocks-2a-and-2b)

```mermaid
flowchart TD
    A["11 tiêu chí cần rà soát"] --> B["2A · Kiểm tra kỹ thuật"]
    A --> C["2B · Kiểm tra bàn giao"]
    B --> D["Đạt 5 · B05, B06, D06, E06, G01"]
    C --> E["Đạt 1 · G07 trên máy local"]
    D --> F["38 đã đạt + 6 mới = 44/49"]
    E --> F
    C --> G["Còn mở 5"]
    G --> H["G06, G08 · Sửa hướng dẫn và kiểm tra file bàn giao"]
    G --> I["G02 · Cần CI run thành công"]
    G --> J["G05 · Thống nhất mục tiêu trước khi đo"]
    G --> K["G09 · Tổng kết đủ 49 mục và nêu phần còn thiếu"]
```

**Acceptance evidence** là bằng chứng cho một tiêu chí cụ thể. Khi rà soát, đọc tiêu chí, xác định hành vi cần quan sát, tìm kết quả có thể kiểm tra lại rồi ghi rõ giới hạn. Cách này giúp phân biệt kết quả test trên máy, kết quả GitHub Actions và dữ liệu thật từ lab.

**Block 2A** kiểm tra hành vi của phần mềm và cách giải thích alert. B05 kiểm tra đồng hồ và thứ tự. B06 kiểm tra khả năng đổi cấu hình. D06 kiểm tra type hints và cách báo lỗi. E06 đối chiếu giới hạn quan sát với hướng dẫn triage. G01 dùng kết quả pytest mới trên Python 3.14.2. Lần đầu sandbox chặn thư mục tạm. Lần chạy lại đạt 366 test trong 2,98 giây.

**Ví dụ B05.** Giả sử cùng một sensor gửi ba event hợp lệ có `uptime_ms` lần lượt là `100`, `250`, `200`. Replay giữ thứ tự file. Khi gặp `200`, detector bắt đầu phiên mới vì uptime giảm. Nếu ngưỡng là 3 thì ba event này chưa tạo burst. Với telemetry v1, một frame đến muộn và một lần reboot đều có thể làm uptime giảm. [Test về frame đến muộn](../../tests/unit/test_detection.py)

**Block 2B** kiểm tra điều mà người nhận có thể tái lập. G07 đạt theo 26 bài trong thư mục học tập local. Ba bài 13, 24 và 25 chưa có trong commit `ccaf080`. Khi rà G08, cần kiểm tra file nào thực sự đi vào bản bàn giao, kể cả HTML được bài 25 liên kết. G01 có kết quả pytest local, còn G02 cần run trên GitHub gắn với SHA. Thời gian chạy pytest cũng chưa cho biết detector xử lý được bao nhiêu event mỗi giây.

### Câu hỏi phỏng vấn cho Block 2

1. Khi uptime giảm, vì sao detector xóa cửa sổ và cooldown của sensor đó? Trường nào còn thiếu để phân biệt reboot với frame đến muộn?
2. Nếu Replay bỏ qua một dòng sai và tiếp tục xử lý, làm sao caller biết dữ liệu đầu vào có lỗi mà không cần ghi nội dung dòng đó?
3. Vì sao G07 có thể đạt trên working tree trong khi G08 vẫn cần rà soát file phát hành?
4. Cần thêm bằng chứng nào để đi từ kết quả pytest local sang kết luận về CI và hiệu năng?

## Kế hoạch 23/12/2026

Trước Block 2, Day 7 còn **180 phút dự kiến** sau [Block 1](#kết-quả-block-1). GitHub `main` và local `HEAD` cùng ở `ccaf080`. [Checklist](../ACCEPTANCE_CHECKLIST.md) khi đó đã đánh dấu 38/49 mục. Ghi chú Day 7 và [minh họa luồng WIDS](25-wids-flow.md) có trong working tree, chưa nằm trong commit này.

| Ưu tiên | Phút | Công việc | Kết quả cần có |
| --- | ---: | --- | --- |
| P0 · 2a | 15 | Rà B05 về đồng hồ, restart và thứ tự event, B06 về cấu hình, D06 về type hints và xử lý lỗi, E06 về false positive và giới hạn quan sát. Đối chiếu G01 với log pytest ngày 13/12. | Mỗi mục có đường dẫn tới tài liệu, code hoặc test phù hợp và ghi rõ phần thiếu. |
| P0 · 2b | 15 | Rà G02 về CI, G05 về benchmark, G06 về hướng dẫn, G07 về ghi chú học tập, G08 về dữ liệu nhạy cảm và G09 về báo cáo. | Cả 11 mục có kết luận hoặc việc còn thiếu. G05 chờ thống nhất workload và ngưỡng trước khi đo. |
| P0 · 3a | 25 | Sửa [README](../../README.md) tiếng Anh và phần tổng kết checklist đã cũ về CLI, firmware, Live và Wazuh. Ghi trạng thái CI và trỏ tới [lệnh Replay](../../collector/README.md#local-security-alert-demo). | Người đọc tìm được setup, lệnh chạy, kết quả kỳ vọng 0/1 alert và hướng xử lý lỗi. |
| P0 · 3b | 20 | Soạn kịch bản demo Replay và [SOC triage](../playbooks/wids-mgmt-burst-triage.md). Tách beacon thật ngày 05/12 khỏi alert Replay đến Wazuh ngày 11/12. | Truy được alert tổng hợp tới rule `110100`, level `7`. Nêu rõ phạm vi của từng bằng chứng. |
| P0 · 3c | 15 | Kiểm tra file dự kiến bàn giao, liên kết và dữ liệu nhạy cảm. Ghi kết quả vào [nhật ký](../PROGRESS.md). | Không đưa secrets, định danh thật, capture thô, Graphify hay smoke project ngoài phạm vi vào gói demo. Link đến file local phải có file đích trong gói. |
| P1 · 4 | 90 | Dành 15 phút chọn lỗi chặn bàn giao, 60 phút xử lý và 15 phút kiểm tra lại. Nếu các điều kiện MVP đã đạt, dùng phần này cho GitHub Actions chạy pytest offline. | Có kết quả kiểm tra lại lỗi hoặc trạng thái CI. Chỉ đóng G02 khi có run thành công gắn với SHA. Cập nhật G09 theo kết quả thực tế. |

Nếu chỉ có **90 phút**, làm 2a đến 3c. Quy trình rà soát đi từ tiêu chí đến bằng chứng có ngày và phiên bản, rồi mới kết luận. Ví dụ, 366 test local hỗ trợ G01. G02 cần kết quả trên runner GitHub Actions. [Sơ đồ tương tác](25-wids-flow.html) giúp giải thích luồng dữ liệu, còn bằng chứng ingestion nằm ở [kết quả Wazuh](../PROGRESS.md#december-11-block-3-live-wazuh-verification).

## Breakdown 4 giờ

| Block | Thời lượng | Các bước | Tiêu chí hoàn thành |
| --- | ---: | --- | --- |
| 1. Tái lập demo offline | 60 phút | 15 phút ghi SHA, phiên bản Python và kết quả pytest. 25 phút chạy hai fixture Replay trong thư mục `.tmp/` mới theo hướng dẫn PowerShell. 20 phút đối chiếu số record, schema alert và quyền riêng tư của đầu ra. | Benign nhận 19 record, tạo 0 alert. Positive nhận 20 record, tạo 1 alert `WIDS-MGMT-BURST` hợp lệ theo security-alert v1, `evidence.bssid = null`. Cả hai kịch bản không tạo raw telemetry file. Có lệnh, kết quả và đường dẫn bằng chứng. [Demo Replay](../../collector/README.md#local-security-alert-demo) |
| 2. Đối chiếu acceptance | 30 phút | 15 phút truy vết B05, B06, D06, E06 và G01 tới tài liệu, cấu hình, mã và test. 15 phút rà G02, G05–G09, gắn bằng chứng hoặc ghi rõ phần còn thiếu cho từng mục. | Cả 11 mục đang mở có kết luận và trạng thái kiểm tra. Chỉ tick mục đã đủ bằng chứng. G01 dùng kết quả pytest đã ghi. G02 cần GitHub Actions run gắn với commit. G05 cần workload và ngưỡng mục tiêu được thống nhất trước khi đo. [Acceptance checklist](../ACCEPTANCE_CHECKLIST.md) |
| 3. Chuẩn bị bàn giao | 60 phút | 25 phút cập nhật README tiếng Anh về setup, Replay và trạng thái Live/CI. 20 phút soạn kịch bản demo từ Replay tới SOC triage, trỏ tới playbook và bằng chứng riêng cho Live, Wazuh, quyền truy cập Dashboard. 15 phút rà nội dung phát hành và ghi kết quả vào `PROGRESS.md`. | Người đọc có thể chạy lại demo từ repo root và lần theo bằng chứng được dẫn. Phần bàn giao dùng fixture tổng hợp hoặc bằng chứng đã ẩn định danh, loại credential, MAC/BSSID thật, capture thô và các artifact local ngoài phạm vi. [SOC triage](../playbooks/wids-mgmt-burst-triage.md) · [Ingestion recovery](../playbooks/wazuh-ingestion-recovery.md) |
| 4. Sửa lỗi MVP hoặc làm CI | 90 phút | 15 phút chọn lỗi tái lập cần xử lý hoặc xác nhận các tiêu chí bàn giao đã đạt. 60 phút sửa và kiểm tra lỗi ưu tiên, hoặc triển khai workflow chạy pytest offline. 15 phút xác nhận lại kết quả và cập nhật trạng thái. | Lỗi có kết quả kiểm tra lại. Nếu làm CI, G02 chỉ hoàn tất khi GitHub Actions chạy thành công cho commit xác định, không cần ESP32, secrets của dự án hay Wazuh. Ghi rõ phần còn mở nếu hết thời gian. [CI hiện tại](../../.github/workflows/README.md) |

Nếu chỉ có 90 phút, ưu tiên block 1–2 để có demo tái lập và danh sách bằng chứng còn thiếu. Firmware smoke test, Graphify và đề xuất multi-site nằm ngoài Day 7. Giữ các thay đổi local đó riêng khỏi phần bàn giao.

## Prototype Day 7

Prototype dùng CLI Replay hiện có để trình diễn một luồng hoàn chỉnh từ telemetry đến alert. Một **fixture** là file dữ liệu đầu vào có nội dung và kết quả kỳ vọng được biết trước. Hai fixture JSONL cho phép chạy lại cùng detector trên Windows với đầu vào cố định, không cần kết nối ESP32 hay Wazuh. Kết quả demo được dùng để duyệt checklist và chuẩn bị tài liệu bàn giao.

`fixture JSONL → Replay CLI → shared parser và schema → burst detector → alert JSONL đã lọc định danh`

1. **Block 1 kiểm chứng luồng chạy qua CLI.** Parser kiểm tra mỗi dòng, Replay đọc theo thứ tự file và thêm UTC `received_at` cho bare telemetry. Detector dùng `uptime_ms` để đếm metadata đủ điều kiện trong cửa sổ trượt. Cấu hình mẫu nhóm theo `sensor_id`, `bssid` và `frame_subtype` để tránh cộng dồn từ các nhóm khác nhau. Alert writer đặt `evidence.bssid = null`, kiểm tra schema và ghi JSONL. Mỗi kịch bản dùng đường dẫn mới để kết quả cũ không ảnh hưởng việc đếm alert. Cặp fixture ở hai phía của ngưỡng kiểm tra cả rule đếm lẫn đường đi từ CLI, cấu hình và parser tới file đầu ra. [Replay CLI](../../collector/README.md#local-security-alert-demo) · [Cấu hình detector](../../configs/detection.example.toml)
2. **Block 2 kiểm tra mỗi kết luận dựa trên bằng chứng nào.** Acceptance evidence gắn kết quả với lệnh chạy, môi trường và phiên bản mã. Demo Replay kiểm chứng local JSONL. G01 dựa trên bộ pytest đã chạy, G02 cần GitHub Actions run gắn với commit, còn F03 dùng bằng chứng đã đối chiếu alert qua Agent, Manager và Dashboard. Làm sau Block 1 để checklist có kết quả tái lập mới nhất. [Acceptance checklist](../ACCEPTANCE_CHECKLIST.md)
3. **Block 3 chuyển demo thành tài liệu người khác tự sử dụng được.** README giải thích setup, lệnh chạy và kết quả kỳ vọng. Playbook đặt các trường alert vào luồng SOC triage, nơi analyst rà ngữ cảnh và quyết định đóng case, theo dõi hoặc escalation. Khi trình bày, kết quả Live minh họa một beacon thực tới collector, còn kết quả Wazuh minh họa alert tổng hợp tới Dashboard. Người xem có thể lần theo từng bằng chứng mà không cần dữ liệu nhận dạng thật của lab. [SOC triage](../playbooks/wids-mgmt-burst-triage.md)
4. **Block 4 dành cho sửa lỗi chặn bàn giao hoặc tự động hóa baseline.** Nếu demo lỗi, sửa và chạy lại để khôi phục khả năng tái lập. Khi demo đã ổn định, CI có thể dùng chính bộ pytest có sẵn để kiểm tra thay đổi mã trên runner. Giữ workflow offline giúp kết quả không phụ thuộc vào board, secrets của dự án hay tình trạng SIEM. [CI hiện tại](../../.github/workflows/README.md)

## Ví dụ

Với cấu hình mẫu, fixture benign có 19 record cùng nhóm trong cửa sổ nên tạo 0 alert. Trong fixture positive, record thứ 20 của cùng nhóm đưa bộ đếm lên ngưỡng trong cửa sổ `10000 ms`. CLI tạo một alert `WIDS-MGMT-BURST` với `event_count = 20`, `threshold = 20` và `evidence.bssid = null`. Một alert là tín hiệu để SOC điều tra thêm. Hai lượt chạy cùng fixture có thể cho cùng quyết định và số record dù timestamp tạo alert thay đổi theo đồng hồ host. Khi demo phần SOC, có thể đối chiếu `rule.id = 110100`, `rule.level = 7` trong bằng chứng Wazuh ngày 11/12. [Kết quả Wazuh](../PROGRESS.md#december-11-block-3-live-wazuh-verification)

## Kết quả Block 1

Ngày 13/12/2026, Asia/Saigon. Chạy từ repo root trên Windows với commit `ccaf080` và Python `3.14.2`. Toàn bộ pytest `PASS` với 366 test trong 4.08 giây. [Bằng chứng Block 1](../PROGRESS.md#december-13-day-7-block-1-offline-replay-demo)

| Fixture | Record hợp lệ | Record bị reject | Số dòng alert | Đầu ra |
| --- | ---: | ---: | ---: | --- |
| `benign` | 19 | 0 | 0 | File `benign.alerts.jsonl` rỗng. |
| `positive` | 20 | 0 | 1 | File `positive.alerts.jsonl` có một alert `WIDS-MGMT-BURST`. |

Cả hai lượt CLI thoát với code `0`. Đối chiếu riêng file positive với security-alert v1 xác nhận `event_count = 20`, `threshold = 20`, `window_ms = 10000` và `evidence.bssid = null`. Việc kiểm tra file bổ sung bằng chứng cho các bộ đếm trên console. Hai đường dẫn raw telemetry được đặt trong cấu hình thử, và sau khi chạy cả hai file đó đều vắng mặt. `summary.json` và các log nằm trong `.tmp/day-7-block-1-952db20d/`. Để chạy lại, dùng hướng dẫn PowerShell từ repo root với thư mục demo mới. [Lệnh Replay](../../collector/README.md#local-security-alert-demo)

## Câu hỏi phỏng vấn

1. Vì sao cặp fixture 19 và 20 record kiểm tra được biên threshold của detector?
2. Cần bằng chứng gì ở từng điểm để truy một alert từ Replay đến Dashboard?
3. Có thể dùng kết quả pytest local để kết luận GitHub Actions đã chạy hay chưa? Cần bổ sung artifact nào để đóng G02?
4. Khi đóng gói demo cho người khác, bạn kiểm tra schema và quyền riêng tư của alert JSONL như thế nào?
