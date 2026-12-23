# Live-to-Wazuh Continuous Integration

Ngày 23/12/2026, Asia/Saigon. **F07 đã nghiệm thu, tổng cộng 46/50 mục.** [Bằng chứng](../evidence/live-to-wazuh-f07.md) · [Kế hoạch](../DELIVERY_PLAN_7_DAYS.md#live-to-wazuh-continuous-integration)

## Block 6 — Evidence and Acceptance

**Nghiệm thu F07** dựa trên việc cùng một alert xuất hiện trong log, Manager và Dashboard khi Live còn mở. Alert ID `1798029980.12275` đã khớp trước khi người vận hành bấm Ctrl+C. Việc tiến trình có đóng sạch hay không được kiểm tra riêng.

```mermaid
flowchart TD
    A["Console Windows riêng · Ctrl+C khi chờ"] --> B["Chạy trực tiếp"]
    A --> C["Qua pipeline PowerShell 7.6.9"]
    B --> D["Python và launcher trả 0 · Có tổng kết"]
    C --> E["Python trả 0 · Launcher trả 0xFFFFFFFF"]
    E --> F["PowerShell trả 1 · Thiếu tổng kết"]
    D --> G["Log tạm có đúng một alert hợp lệ"]
    F --> G
```

**Launcher** là tiến trình khởi chạy Python trong môi trường ảo. Khi có nhiều tiến trình cùng nhận Ctrl+C, mã thoát mà terminal báo có thể khác mã của Python. [Test offline](../../tests/integration/test_windows_shutdown.py) kiểm tra từng tiến trình trong console riêng. Kết quả tái hiện việc mất dòng tổng kết, nhưng chưa giải thích đầy đủ mã `0xC000013A` của phiên lab.

**XFAIL** ghi nhận lỗi đã biết của pipeline khi Python thoát thành công và dữ liệu vẫn nguyên vẹn. Nếu file mất dòng cũ, có alert trùng hoặc Python gặp lỗi, test vẫn phải báo FAIL. Khi cần xác nhận mã thoát, hãy để timeout kết thúc bình thường. Nếu bị ngắt trong lúc ghi, kiểm tra file trước khi chạy lại.

### Câu hỏi phỏng vấn Block 6

1. Vì sao F07 vẫn đạt khi phiên terminal kết thúc bất thường?
2. Vì sao mô phỏng `KeyboardInterrupt` trong Python chưa đủ để kết luận về PowerShell?
3. Nếu bị ngắt ngay khi ghi, làm thế nào kiểm tra alert đã xuất hiện trước khi quyết định chạy lại?

## Block 5 — Private Lab Verification

Ngày 23/12/2026. [Runner](../../scripts/verify_live_wazuh.py) chỉ thay thiết bị Serial bằng fixture. [Quy trình](../../wazuh/deployment/README.md#verify-live-ingestion) · [Bằng chứng](../PROGRESS.md#live-to-wazuh-block-5-private-lab-verification)

```mermaid
sequenceDiagram
    participant S as Serial mô phỏng
    participant L as Live Collector
    participant F as JSONL
    participant A as Agent
    participant M as Manager
    participant D as Indexer và Dashboard
    S->>L: 19 event trong phiên benign
    L->>F: Kiểm tra file giữ nguyên
    S->>L: 20 event trong phiên positive mới
    L->>F: Append một alert và flush
    F-->>A: Dòng mới sau khi Agent theo dõi
    A->>M: Chuyển JSON
    M->>D: Rule 110100, level 7 qua Filebeat
    Note over L,D: Đối chiếu khi Live còn mở
```

**Baseline** là trạng thái log ngay trước mỗi phiên. Ví dụ, log có 5 dòng và 1.560 byte. Phiên benign phải giữ nguyên từng byte. Phiên positive phải giữ cả 5 dòng cũ và thêm đúng dòng thứ 6. Với `only-future-events=yes`, cần xác minh Agent đang theo dõi file trước khi chạy.

**Correlation** là đối chiếu cùng một sự kiện qua nhiều tầng. Dùng UTC do ứng dụng tạo, sensor ID và các bộ đếm để tìm alert trên Manager. Tiếp theo, dùng trường `id` của alert trên Manager để đối chiếu bản ghi Dashboard. Trường này khác với `rule.id` dùng chung cho nhiều alert và `_id` của tài liệu trong Indexer. `medium` là severity của ứng dụng. Level 7 do rule Wazuh quy định.

**Khi thiếu alert**, xem lần lượt số dòng tăng thêm, bộ đếm của logcollector, Manager và khoảng thời gian tìm kiếm trên Dashboard. Không chạy lại positive ngay vì lần đầu có thể đã được nhận. Khi timeout, runner chỉ kết luận về file local.

**Kết quả ngày 23/12.** Agent đọc 312 byte, tăng đúng một event và không ghi nhận drop. Dashboard và Manager cùng có alert ID `1798029980.12275`. Trong `full_log`, BSSID là JSON null và các bộ đếm là số. Trong `data.evidence`, Wazuh biểu diễn các giá trị này dưới dạng chuỗi. Khi đối chiếu, kiểm tra kiểu dữ liệu của bản gốc trước khi so sánh giá trị đã giải mã.

Ctrl+C kết thúc phiên Windows với mã `0xC000013A`. Sau đó không còn runner và không có dòng trùng. Phép thử xác nhận alert tới Dashboard trước khi dừng. Muốn xác nhận exit code 0, hãy dùng timeout trên log tạm để tránh tạo thêm alert vào SIEM.

### Câu hỏi phỏng vấn Block 5

1. Vì sao Agent báo connected nhưng chưa đủ chứng minh nó đọc đúng file?
2. Nếu hai alert cùng khớp rule 110100, dùng trường nào để phân biệt?
3. Vì sao phải giữ phiên positive mở đến khi đối chiếu xong trên Dashboard?

## Block 4 — Offline Verification

Ngày 23/12/2026. [Năm test tích hợp](../../tests/integration/test_live_offline.py) chạy qua cùng hàm `live_cli.run` với nguồn Serial mô phỏng. [Bằng chứng](../PROGRESS.md#live-to-wazuh-block-4-offline-verification) · [Lệnh PowerShell](../../tests/README.md#live-offline-verification)

```mermaid
flowchart TD
    A["ESP32 thật · 129 event"] --> C["Live parser và detector"]
    B["Serial mô phỏng · WIDS:"] --> C
    C --> D["Phiên thật · 0 alert"]
    C --> E["Phiên mô phỏng 41 event hợp lệ · 2 alert"]
    E --> F["Writer ghi từng dòng JSONL"]
    F --> G["Tiến trình khác đọc khi Live còn mở"]
    H["Replay cùng 41 event"] --> I["So sánh nội dung alert"]
    G --> I
    F -.-> J["Block 5 · Chưa kiểm tra Wazuh"]
```

**Phần cứng thật.** Trong 15,11 giây ở kênh 11, ESP32 gửi 126 beacon và 3 probe response đúng phạm vi lab. Cả 129 event hợp lệ, không có bản ghi bị từ chối. Rule chỉ đếm deauthentication và disassociation nên không phát alert. Kết quả này xác nhận đường truyền từ sensor tới collector trong phiên quan sát.

**Serial mô phỏng.** Test đưa dữ liệu tổng hợp vào đầu đọc theo từng đoạn 73 byte hoặc ngắn hơn. Khi Live yêu cầu đoạn tiếp theo, một tiến trình Python khác mở log. Cách này kiểm tra khả năng đọc trước khi writer đóng, tránh phụ thuộc vào thời gian chờ cố định. Hai phiên độc lập có 19 và 20 event lần lượt cho 0 và 1 dòng.

**Ví dụ về cooldown.** Detector dùng `uptime_ms` của sensor. Trong phiên dài, alert đầu xuất hiện lúc 2.000 ms. Đến 31.999 ms, nhóm đã có đủ 20 event mới nhưng còn 1 ms trong cooldown. Event tiếp theo ở 32.000 ms tạo alert thứ hai với count 21. Replay cho cùng kết quả khi bỏ qua thời điểm tạo alert UTC. Cả hai alert đều có `evidence.bssid = null`.

**Khi mất kết nối.** Sau 19 event, Serial bị ngắt. Event đầu tiên khi kết nối lại bắt đầu cửa sổ mới. Khi khởi động lại collector, writer vẫn giữ các dòng hoàn chỉnh trước đó. Nếu dòng cuối bị đứt, chương trình dừng trước khi mở Serial. Block 5 đã kiểm chứng Agent, Manager và Dashboard.

### Câu hỏi phỏng vấn Block 4

1. Vì sao 129 event hợp lệ vẫn có thể tạo 0 alert?
2. Vì sao cần tiến trình đọc độc lập trong lúc Live đang chạy?
3. Vì sao detector xóa cửa sổ sau reconnect nhưng writer phải giữ log sau restart?
4. Tại sao khi so sánh với Replay cần giữ nguyên uptime và bỏ qua thời điểm tạo alert?

## Block 3 — Live CLI và Runtime Validation

Ngày 23/12/2026. [Live CLI](../../collector/live_cli.py) nối [loader](../../collector/live_config.py), iterator và writer trong một tiến trình foreground. [Lệnh kiểm tra offline](../../collector/README.md#live-cli) · [Bằng chứng Block 3](../PROGRESS.md#live-to-wazuh-block-3-live-cli)

```mermaid
flowchart TD
    A["Đọc Live TOML và rule"] --> B{"Cấu hình hợp lệ?"}
    B -->|Không| C["Exit 2"]
    B -->|Có| D{"Chỉ kiểm tra cấu hình?"}
    D -->|Có| E["Exit 0, không mở COM hoặc log"]
    D -->|Không| F["Mở Writer và kiểm tra cuối file"]
    F --> G["Đọc Serial và gọi detector"]
    G -->|Decision| H["Ghi nối và flush"]
    H -->|Thành công| G
    G -->|Mất kết nối| I["Reconnect có giới hạn"]
    I -->|Đã kết nối| G
    I -->|Hết lượt| J["Dọn tài nguyên, exit 1"]
    F -->|Lỗi log| J
    H -->|Lỗi hoặc bị ngắt| J
    G -->|Dừng sạch| K["Đóng cổng và log, exit 0"]
```

**Runtime validation** kiểm tra các giá trị khi chương trình khởi động. Cú pháp TOML hợp lệ vẫn có thể chứa port mẫu, rule không đọc được hoặc đường dẫn trùng snapshot. Loader dùng lại `LiveSettings.from_mapping` để áp dụng cùng quy tắc Serial mà không đọc lại Live TOML. Thêm các đường dẫn Replay riêng vào `alerts.protected_paths` để kiểm tra cả alias và hard link đã tồn tại.

**Ví dụ.** Chạy `--check-config` với bản sao thay port mẫu bằng `COM97` cho exit code 0 dù không gắn ESP32. Bản gốc có `CHANGE_ME` trả 2. Khi chạy thật, lỗi mở cổng trả 1. Nếu Ctrl+C trong lúc đọc, iterator đóng cổng và CLI dừng sạch. Nếu ngắt khi đang ghi, cần đối chiếu log trước khi khởi động lại vì dòng đó có thể đã được ghi.

CLI chỉ tăng bộ đếm sau khi Writer trả về thành công. Record sai có mã lỗi an toàn và được đếm riêng. Debug không có tiền tố bị bỏ qua. Block 3 kiểm tra bằng Serial mô phỏng. Block 5 đã đối chiếu với Wazuh riêng.

### Câu hỏi phỏng vấn về CLI

1. Vì sao `--check-config` đạt nhưng lệnh chạy Live vẫn có thể thất bại?
2. Khi Writer lỗi giữa phiên, cơ chế nào đóng iterator và cổng Serial?
3. Vì sao phải kiểm tra cả file identity khi hai tên đường dẫn khác nhau?

## Block 1 — Hợp đồng cấu hình

Ngày 23/12/2026. [Mẫu Live](../../configs/live.example.toml) có thêm `collector.detection_config_path`. [Hợp đồng](../../configs/README.md#live-to-wazuh-configuration-contract) mô tả cách ghép cấu hình trước khi mở Serial. Hiện tại `LiveSettings` chỉ đọc bảng Serial và `collector.max_line_bytes`. Loader ở Block 3 thực thi các quy tắc còn lại. [Bằng chứng Block 1](../PROGRESS.md#live-to-wazuh-block-1-configuration-contract)

```mermaid
flowchart TD
    T["live.local.toml"] --> S["Hiện có · LiveSettings kiểm tra Serial và giới hạn dòng"]
    S --> R["Block 3 · Kiểm tra mode, privacy và nạp rule"]
    R --> P["Chuẩn hóa đường dẫn log từ repo root"]
    P --> Q{"Trùng file cấu hình hoặc snapshot đã biết?"}
    Q -->|Có| X["Từ chối trước khi mở cổng hoặc ghi file"]
    Q -->|Không| A{"Kiểm tra triển khai: đúng file và quyền Agent?"}
    A -->|Chưa| M["Sửa cấu hình local hoặc quyền truy cập"]
    A -->|Đúng| V["Sẵn sàng kiểm tra ingestion ở Block 5"]
```

**Phân chia 30 phút dự kiến.** 5 phút rà các trường hiện có, 10 phút chốt mẫu và đường dẫn, 10 phút đối chiếu ví dụ đúng/sai với cấu hình Agent, 5 phút kiểm tra offline. Đây là dự toán công việc.

**Ví dụ.** Khi Agent theo dõi file Day 6 trong `.tmp/day-6-block-1/` nhưng Live ghi vào `logs/security-alerts.jsonl`, cả hai đường dẫn đều có thể hợp lệ mà Agent vẫn không đọc được alert mới. Cần đối chiếu đường dẫn tuyệt đối theo [hướng dẫn triển khai](../../wazuh/deployment/README.md#live-log-alignment). Giữ snapshot Replay ở file riêng vì Replay có thể thay toàn bộ file khi kết thúc.

**Quyền ghi và quyền đọc.** Chỉ một tiến trình ghi nối log Live. Agent cần đọc được file và truy cập thư mục cha. Cả hai cờ privacy phải là boolean `false`. `collector.output_path` vẫn không hoạt động. Đích duy nhất cho alert là `alerts.output_path`.

### Câu hỏi phỏng vấn về cấu hình

1. Vì sao có thể đọc TOML hợp lệ nhưng vẫn phải từ chối chạy với `CHANGE_ME`?
2. Khi di chuyển file TOML sang thư mục khác, đường dẫn tương đối đến rule được tính từ đâu?
3. Vì sao kiểm tra trùng đường dẫn và quyền truy cập vẫn chưa đủ để nghiệm thu F07?

## Block 2 — Continuous Alert Writer

Ngày 23/12/2026. [LiveAlertWriter](../../collector/live_writer.py) nhận từng `BurstDecision` từ caller. [Ví dụ offline](../../collector/README.md#continuous-live-alert-writer) dùng fixture tổng hợp để minh họa API. [Bằng chứng kiểm tra](../PROGRESS.md#live-to-wazuh-block-2-continuous-alert-writer)

```mermaid
flowchart TD
    A["Mở file để đọc và ghi nối"] --> B{"File rỗng hoặc kết thúc bằng LF?"}
    B -->|Không| C["Báo lỗi và giữ nguyên file"]
    B -->|Có| D["Nhận từng BurstDecision"]
    D --> E["serialize_alert lọc định danh và kiểm tra schema"]
    E -->|Sai| F["Từ chối trước khi ghi"]
    E -->|Đạt| G["Ghi UTF-8 kèm LF và flush"]
    G -->|Thành công| H["Reader thấy dòng mới khi file còn mở"]
    H --> D
    G -->|Lỗi hoặc ghi thiếu| I["Chặn ghi tiếp và kiểm tra log"]
```

**Vì sao kiểm tra byte cuối?** LF là byte xuống dòng đánh dấu ranh giới JSONL. Nếu file cũ bị ngắt giữa một JSON object, ghi nối thêm object mới có thể làm cả dòng hỏng. Writer kiểm tra đúng một byte cuối để chi phí khởi động không tăng theo chiều dài log. Kiểm tra này chỉ xác nhận ranh giới, không xác thực các dòng cũ.

**Ví dụ lỗi.** Nếu ghi xong nhưng `flush()` báo lỗi, dòng mới có thể đã xuất hiện trong file. Ghi lại ngay có thể tạo alert trùng. Writer báo lỗi và chặn các lần ghi tiếp trên cùng instance. Cần đối chiếu log trước khi khởi động lại. Với một log chỉ có một Writer do bên triển khai bảo đảm, tiến trình khác vẫn đọc được từng dòng mới. Writer chưa khóa file giữa các tiến trình.

**Phạm vi kiểm chứng.** [Test](../../tests/unit/test_live_writer.py) dùng tiến trình Python riêng để đọc sau từng lần ghi. Đây là bằng chứng về file local. Block 3 đã nối CLI, Block 5 đã xác minh trên Wazuh thật.

### Câu hỏi phỏng vấn về Writer

1. Vì sao dùng append cho Live và thay snapshot khi Replay kết thúc?
2. Nếu file có JSON hợp lệ nhưng thiếu LF cuối cùng, vì sao Writer vẫn từ chối?
3. Khi một reader khác đã thấy alert, còn thiếu bằng chứng nào để kết luận Wazuh nhận được alert?

## Cần chứng minh điều gì?

Khi detector tạo một `BurstDecision`, collector phải tự ghi alert để Agent có thể đọc trong lúc collector vẫn chạy. Cụm từ *Continuous Integration* ở đây chỉ việc kết nối liên tục với Wazuh. GitHub Actions chạy test tự động thuộc G02.

| Bằng chứng | Kết luận được phép |
| --- | --- |
| [Beacon thật ngày 05/12](../PROGRESS.md#december-5-physical-live-lab-run) | ESP32 gửi được metadata qua USB Serial tới collector. |
| [Replay ngày 11/12](../PROGRESS.md#december-11-block-3-live-wazuh-verification) | Sau khi người vận hành ghi nối alert tổng hợp, Manager và Dashboard nhận được alert. |
| [F07 ngày 23/12](../evidence/live-to-wazuh-f07.md) | Serial mô phỏng qua Live tạo một alert mới được Agent chuyển tới Manager và Dashboard riêng trong lúc collector đang chạy. |

## Sơ đồ đã kiểm chứng

```mermaid
flowchart TD
    S["Serial mô phỏng có tiền tố WIDS:"] --> A["Live API và parser hiện có"]
    A --> B["Detector tạo BurstDecision trong RAM"]
    B --> C["Live CLI điều phối từng quyết định"]
    C --> D["serialize_alert kiểm tra schema và ẩn BSSID"]
    D --> E["Writer ghi nối một dòng và flush"]
    E --> F["File JSONL Agent đang theo dõi"]
    F --> G["Windows Wazuh Agent"]
    G --> H["Manager · Rule 110100 · Level 7"]
    H --> I["Indexer và Dashboard riêng"]
    R["Replay CLI"] --> T["Snapshot riêng của từng lượt Replay"]
    classDef proposed fill:#fef3c7,stroke:#b45309,color:#78350f
    class C,E proposed
```

Hai ô màu vàng là phần mở rộng của milestone. Writer đã có ở Block 2, Live CLI đã có ở Block 3. [Live API](../../collector/live.py) đã có `iter_live_decisions`. [Module alert](../../collector/alerts.py) đã có `serialize_alert`. Hàm `write_alerts` hiện chỉ thay snapshot sau khi đọc hết iterator. Nếu dùng nguyên hàm này với cổng Serial đang mở, Agent có thể phải chờ đến lúc chương trình dừng mới thấy kết quả.

**Append** thêm dòng vào cuối file và giữ các dòng trước. **Flush** đẩy dữ liệu khỏi bộ đệm ghi của Python để tiến trình khác có thể đọc. Sau đó vẫn phải kiểm tra Agent, Manager và Dashboard. Flush không bảo đảm dữ liệu sống sót sau mất điện hoặc mọi alert được giao đúng một lần.

## Sáu workload trong 6 giờ dự kiến

| Thứ tự | Phút | Việc cần làm và cách kiểm tra |
| --- | ---: | --- |
| 1. Hợp đồng cấu hình | 30 | Đối chiếu [Live TOML](../../configs/live.example.toml), [rule TOML](../../configs/detection.example.toml) và [file Agent](../../wazuh/deployment/README.md#prepare-the-watched-file). Chốt cách phân giải đường dẫn, quyền đọc và một tiến trình ghi. Log Live phải trùng file Agent theo dõi và tách khỏi snapshot Replay. |
| 2. Writer | 60 | Mỗi decision hợp lệ tạo một dòng UTF-8 kết thúc bằng LF. Đọc được dòng mới từ handle khác trước khi collector dừng. Giữ dữ liệu cũ qua restart. Báo lỗi khi file có dòng cuối bị đứt, ghi lỗi hoặc flush lỗi. |
| 3. Live CLI | 75 | Nối iterator với writer. Kiểm tra khởi động, reconnect, Ctrl+C, đóng file và cổng, exit code khi lỗi. Dừng và báo rõ nếu chưa biết dòng cuối đã ghi đủ hay chưa. |
| 4. Test offline | 60 | Mô phỏng Serial qua cùng runner. Kiểm tra hai biên 19/20, cooldown, debug, dữ liệu sai, lỗi I/O và Replay regression. Xác nhận không ghi telemetry thô. |
| 5. Kiểm tra lab riêng | 75 | Cho Agent theo dõi trước khi chạy. Truy cùng một alert từ file đến [Manager](../../wazuh/rules/README.md#matching-and-alert-level) và Dashboard trong lúc runner còn mở. Không chép dòng bằng tay. |
| 6. Tổng hợp bằng chứng | 60 | Ghi phiên bản, lệnh, số dòng tăng thêm, UTC nguồn, rule, kết quả và giới hạn đã ẩn định danh. Chỉ đóng [F07](../ACCEPTANCE_CHECKLIST.md#f--wazuh-and-soc-workflow) khi có đủ bằng chứng. |

**Các module đã có.** Runner trong `collector/live_cli.py`, loader trong `collector/live_config.py` và writer trong `collector/live_writer.py` dùng chung parser, detector, serializer và cơ chế reconnect. Block 4 đã kiểm chứng luồng này offline.

## Ví dụ nghiệm thu

Giả sử log có 12 dòng hoàn chỉnh trước khi thử và chỉ có một writer. Chạy hai phiên độc lập với cùng rule mẫu. Mỗi phiên bắt đầu với detector mới để tránh cộng dồn hai fixture.

1. Phiên benign có 19 event đủ điều kiện. Log vẫn có 12 dòng.
2. Phiên positive có 20 event cùng nhóm trong cửa sổ 10 giây. Giữ nguồn Serial mô phỏng mở sau event 20. Một reader khác phải thấy dòng 13 ngay trong phiên này. Một event cùng nhóm trong cooldown 30 giây không được tạo thêm dòng.
3. Kiểm tra dòng mới có `WIDS-MGMT-BURST`, severity `medium`, count và threshold bằng 20, `window_ms = 10000`, `evidence.bssid = null`. Đối chiếu timestamp UTC nguồn, sensor tổng hợp và các bộ đếm với Manager. Dùng alert ID của Manager để tìm đúng bản ghi trên Dashboard, rule `110100`, level `7`.
4. Nếu chỉ thấy dòng 13 trong log, mới có bằng chứng local. Nếu lab chưa sẵn sàng, ghi ingestion là `NOT RUN`. Nếu đã thử nhưng không thấy alert, ghi `FAIL` và [truy vết điểm cuối còn thấy dữ liệu](../playbooks/wazuh-ingestion-recovery.md#locate-the-missing-alert). Cả hai trường hợp đều giữ F07 mở.

Không cần tạo burst qua RF. F07 không đo độ chính xác ngoài thực địa, khả năng hoạt động 24/7 hoặc tốc độ xử lý. Phần benchmark thuộc G05.

## Câu hỏi phỏng vấn

1. Vì sao writer thay snapshot khi iterator kết thúc có thể vượt qua test Replay nhưng làm chậm alert Live?
2. Làm thế nào để chứng minh Agent có thể đọc alert trước khi collector đóng file?
3. Nếu flush báo lỗi, rủi ro của việc ghi lại ngay cùng một dòng là gì?
4. Một beacon thật, một burst Serial mô phỏng và một alert trên Dashboard lần lượt chứng minh được những phần nào?
