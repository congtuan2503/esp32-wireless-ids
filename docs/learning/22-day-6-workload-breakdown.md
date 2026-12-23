# Workload Day 6 — Wazuh và kiểm chứng SIEM

Lập ngày 08/12/2026, rà soát lại ngày 11/12/2026 theo giờ Asia/Saigon. Day 5 đã ghi bằng chứng collector nhận một beacon thật từ ESP32 qua USB–UART. Block 3 đối chiếu hai alert synthetic trên Dashboard. Block 4 ghi playbook triage và xác minh ingestion sau khi bật lại Agent. F01–F06 có bằng chứng sau khi chặn HTTPS trực tiếp và xác minh Dashboard qua SSH tunnel mới. [Tiến độ và bằng chứng](../PROGRESS.md#december-11-f05-private-dashboard-access) · [Kế hoạch 7 ngày](../DELIVERY_PLAN_7_DAYS.md#daily-workload-and-exit-criteria)

## Breakdown 4 giờ 30 phút

| Thứ tự | Thời lượng | Công việc | Tiêu chí hoàn thành |
| --- | ---: | --- | --- |
| 1. Chuẩn bị JSONL và cấu hình Agent | 45 phút | 15 phút kiểm tra vị trí, phiên bản Agent/Manager và quyền Dashboard trong lab riêng. 30 phút dùng alert positive từ Replay để thiết kế file JSONL cho Agent và mẫu `localfile` có đường dẫn cấu hình được, định dạng JSON và quyền đọc tối thiểu. | Có mẫu cấu hình, một dòng alert hợp lệ và mô tả đường đi từ file đến Agent cho F01. Ghi trạng thái quyền truy cập lab. |
| 2. Ánh xạ rule và fixture | 45 phút | 20 phút soạn rule dựa trên JSON decoder, giới hạn theo project, version và rule ID, rồi ánh xạ `severity` và `evidence` sang level và trường điều tra trong Wazuh. 25 phút chuẩn bị fixture positive và JSON đối chứng thuộc project khác, rồi thử bằng `wazuh-logtest` nếu có Manager. | Có rule mẫu, bảng ánh xạ và hai fixture. Bằng chứng F02 đối chiếu rule WIDS khớp dòng positive, trường và level đúng, dòng đối chứng không khớp rule WIDS. |
| 3. Xác minh Agent → Manager → Dashboard | 2 giờ | 30 phút nạp cấu hình và rule vào lab riêng. 60 phút chạy Replay positive và lần theo alert qua Agent, Manager, Dashboard. 30 phút chạy lại và đối chiếu alert mới theo timestamp. | Có bằng chứng đã ẩn thông tin lab cho F03, gồm Wazuh rule ID, `WIDS-MGMT-BURST`, sensor, timestamp và bộ đếm bằng chứng. |
| 4. Ghi bằng chứng và hướng xử lý lỗi | 1 giờ | 25 phút viết luồng triage, tiêu chí escalation và cách xử lý false positive. 20 phút ghi cách kiểm tra quyền đọc, trạng thái Agent và thử phục hồi nếu lab cho phép. 15 phút ẩn thông tin lab, ghi kết quả và đối chiếu checklist. | Có playbook và ghi nhận F04–F06 theo bằng chứng. `PROGRESS.md` lưu kết quả local output, rule match và Dashboard. Cập nhật checklist sau khi có bằng chứng cho từng mục. |

Nếu còn 90 phút, ưu tiên hai khối đầu. Nếu chưa có lab, giữ lại JSONL synthetic, cấu hình mẫu, ánh xạ và fixture. Ghi `NOT RUN` cho `wazuh-logtest` khi chưa có Manager và cho ingestion khi chưa xác minh đủ Agent, Manager và Dashboard. Công việc Day 7 nằm trong kế hoạch bàn giao. [Checklist F01–F06](../ACCEPTANCE_CHECKLIST.md#f--wazuh-and-soc-workflow)

Khi triển khai, đặt cấu hình mẫu và hướng dẫn Agent dưới `wazuh/deployment/`, rule và bảng ánh xạ dưới `wazuh/rules/`, dữ liệu kiểm tra dưới `tests/fixtures/alerts/`, và hướng dẫn triage dưới `docs/playbooks/`. Dùng dữ liệu synthetic đã qua security-alert v1 cho bài thử SIEM. [Alert contract](../../schemas/security-alert-v1.schema.json) · [Wazuh deployment](../../wazuh/deployment/README.md) · [Wazuh rules](../../wazuh/rules/README.md)

## Prototype Day 6

Prototype là bản thử nghiệm có thể chạy để kiểm chứng một giả thuyết kỹ thuật. Ở Day 6, giả thuyết là alert JSONL do WIDS tạo ra có thể đi qua Wazuh và hiện trên Dashboard với đủ trường để analyst điều tra. Ta dùng một loại alert, `WIDS-MGMT-BURST`, vì detector và alert schema đã có sẵn, còn Replay synthetic cho đầu vào lặp lại được. Khi có lỗi, ta biết alert đầu vào phải trông như thế nào để lần theo từng chặng. [Alert contract](../../schemas/security-alert-v1.schema.json) · [Replay demo](../../collector/README.md#local-security-alert-demo)

1. **Block 1 kiểm tra giao diện file → Agent.** `localfile` cho Agent biết đọc file nào và diễn giải mỗi dòng theo định dạng nào. Đầu ra là một dòng alert v1 từ Replay và cấu hình mẫu mô tả đường dẫn log, định dạng JSON và quyền đọc của Agent. Chọn file làm điểm bàn giao vì Replay đã tạo JSONL và Wazuh có sẵn cơ chế theo dõi file. [Cấu hình Wazuh `localfile`](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/localfile.html)
2. **Block 2 kiểm tra cách Manager hiểu alert.** JSON decoder trích các trường có sẵn. Rule nhận diện alert WIDS theo project, schema version và rule ID, rồi gán level theo bảng ánh xạ. Detector Python đã áp ngưỡng và cửa sổ thời gian. Wazuh dùng `event_count`, `threshold` và `window_ms` làm bằng chứng để điều tra. Fixture positive kiểm tra rule nhận đúng alert. Fixture JSON thuộc project khác kiểm tra phạm vi rule. [JSON decoder](https://documentation.wazuh.com/current/user-manual/ruleset/decoders/json-decoder.html) · [Wazuh rule testing](https://documentation.wazuh.com/current/user-manual/ruleset/testing.html)
3. **Block 3 kiểm tra đường đi trong lab.** `wazuh-logtest` kiểm tra decoder và rule khi đưa mẫu trực tiếp vào công cụ. Lượt chạy lab kiểm tra thêm Agent đọc file, chuyển log và alert có thể tìm thấy trên Dashboard. Hai lần chạy cho phép đối chiếu alert thứ hai với dòng mới vừa đưa vào file theo dõi. [Wazuh rule testing](https://documentation.wazuh.com/current/user-manual/ruleset/testing.html) · [Wazuh log collection](https://documentation.wazuh.com/current/user-manual/capabilities/log-data-collection/how-it-works.html)
4. **Block 4 kiểm tra khả năng vận hành.** Analyst cần biết đọc trường nào, đánh giá nghi vấn và khi nào escalation. Người vận hành cần biết kiểm tra chặng nào khi alert vắng mặt. Bằng chứng và playbook giúp người khác lặp lại demo và khoanh vùng lỗi theo từng chặng. [Checklist F01–F06](../ACCEPTANCE_CHECKLIST.md#f--wazuh-and-soc-workflow)

## Luồng dữ liệu và lý do thiết kế

Replay → detector Python → alert JSONL v1 → Wazuh Agent → Wazuh Manager → Dashboard. **JSONL** là định dạng mỗi dòng chứa một JSON object. **Agent** đọc file và chuyển log. **Decoder** tách các trường để **rule** trên Manager nhận diện alert và gán level. **Ingestion** là quá trình đưa log qua pipeline để điều tra được trên Dashboard. Dùng JSON decoder có sẵn làm điểm bắt đầu vì alert đã có schema. `wazuh-logtest` kiểm tra decode và rule trên một dòng mẫu. Lượt chạy qua Agent kiểm tra thêm đường dẫn, quyền đọc, truyền log và khả năng quan sát trên Dashboard. [JSON decoder](https://documentation.wazuh.com/current/user-manual/ruleset/decoders/json-decoder.html) · [Wazuh rule testing](https://documentation.wazuh.com/current/user-manual/ruleset/testing.html) · [Wazuh log collection](https://documentation.wazuh.com/current/user-manual/capabilities/log-data-collection/how-it-works.html)

Replay thay thế file kết quả bằng snapshot mới sau mỗi lượt. Khi làm demo, có thể nối dòng alert đã kiểm tra vào một JSONL chuyên dùng cho Agent, rồi xác minh lượt Replay tiếp theo tạo alert mới trên Dashboard. Cách này giữ hành vi snapshot của Replay và cho phép thử ổn định việc Agent theo dõi dòng mới. [Hành vi output của Replay](../../collector/README.md#local-security-alert-demo) · [Cấu hình Wazuh `localfile`](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/localfile.html)

Ví dụ trong lượt kiểm tra ngày 11/12, fixture positive sinh `WIDS-MGMT-BURST` với `severity=medium`, `event_count=20`, `threshold=20`, `window_ms=10000` và `evidence.bssid=null`. Khi triển khai, dùng rule ID phía Wazuh để tìm bản ghi trên Dashboard rồi so các trường với JSON đầu vào. Đây là tín hiệu cần triage từ dữ liệu synthetic. [Bằng chứng Replay](../PROGRESS.md#december-11-day-6-workload-review)

## Câu hỏi phỏng vấn

1. Alert JSON hợp lệ, rule match và ingestion trên Dashboard xác nhận những chặng nào?
2. Khi rule khớp trong `wazuh-logtest` nhưng Dashboard chưa có alert, bạn lần theo Agent, Manager và Dashboard theo thứ tự nào?
3. Vì sao nên kiểm tra hai lượt Replay khi Agent theo dõi file, và bạn dùng trường nào để nhận diện alert của từng lượt?
4. Các trường `event_count`, `threshold` và `window_ms` giúp analyst triage alert thế nào khi BSSID đã được ẩn?

## Block 1 trên Windows host

Windows host chạy Replay và Wazuh Agent. Replay dùng fixture synthetic để tạo alert v1. PowerShell nối dòng positive vào file JSONL dành cho Agent. **Enrollment** đăng ký Agent với Manager riêng của lab. **Logcollector** theo dõi file cục bộ và chuyển các dòng mới. Profile của dự án giới hạn việc đọc log trên host vào file này. Khi kết thúc, gỡ Agent bằng MSI đã dùng nếu Agent chỉ dành cho ESP32-WIDS, rồi dọn các file lab và bản đăng ký trên Manager theo hướng dẫn. [Triển khai và gỡ Agent](../../wazuh/deployment/README.md)

Ví dụ, lượt Replay benign để trống file snapshot, còn lượt positive tạo đúng một dòng `WIDS-MGMT-BURST` với BSSID đã ẩn. Trong lần thử trên Agent v4.9.2, Logcollector đếm một sự kiện trong file WIDS và không ghi nhận drop. Agent đang kết nối và hàng đợi gửi trống ở lần đọc tiếp theo. Qua SSH, Manager liệt kê Agent ở trạng thái `Active`. Lab tắt lưu sự kiện thô, nên bằng chứng xử lý đúng dòng JSON này cần đến bước xác minh rule của Block 2. [Bằng chứng Block 1](../PROGRESS.md#december-11-block-1-windows-host)

1. Vì sao nên chuẩn bị profile riêng trước khi Agent kết nối từ máy cá nhân?
2. Làm sao phân biệt Agent đang theo dõi đúng file với Manager đã nhận được alert?
3. Khi gỡ Agent, file thử nghiệm và bản đăng ký trên Manager được xử lý ở đâu?

## Truy cập Azure lab khi đổi mạng

**NSG** lọc inbound theo IP nguồn, giao thức và cổng. Public IPv4 nguồn là địa chỉ mạng mà Azure quan sát từ máy Windows. Public IP đích là địa chỉ của VM Azure. Khi đổi Wi-Fi hoặc VPN, kiểm tra lại IP nguồn và dùng CIDR `/32` cho rule SSH nếu muốn cấp quyền cho đúng một IPv4. Sau khi thu hẹp rule, kiểm tra bằng một kết nối SSH mới. [Azure NSG](https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview)

**SSH local forwarding** đưa kết nối từ trình duyệt Windows đến Dashboard qua phiên SSH. Ví dụ, với Dashboard lắng nghe cổng 443 trên chính VM SSH, tunnel dùng cổng `8443` trên Windows và chuyển sang `127.0.0.1:443` nhìn từ VM. Trình duyệt mở `https://127.0.0.1:8443` khi phiên SSH đang chạy. Nếu Dashboard nằm trên máy khác trong lab, đích trong tunnel là hostname hoặc IP riêng của Dashboard mà VM SSH truy cập được. [OpenSSH local forwarding](https://man.openbsd.org/ssh.1#L)

### Khi public IPv4 của mạng nhà thay đổi

Mở NSG đang áp dụng cho VM Wazuh và xem `Inbound security rules`. Dùng public IPv4 egress của máy Windows trên đúng Wi-Fi hoặc VPN mà SSH và Agent sử dụng. Ví dụ, nếu rule SSH `22/TCP` chỉ cho IP cũ `198.51.100.10/32`, thay đúng mục đó bằng IP mới `203.0.113.15/32`. Giữ các nguồn khác đang được cấp quyền. Nếu chỉ đổi địa chỉ LAN trong khi public IPv4 egress giữ nguyên, không cần cập nhật allowlist theo IPv4 public. [Quản lý NSG trong Azure Portal](https://learn.microsoft.com/en-us/azure/virtual-network/manage-network-security-group#change-a-security-rule)

- Rà rule `1514/TCP` nếu Windows Agent kết nối trực tiếp từ mạng nhà. Thay mục nguồn cũ khi rule đang giới hạn theo IP đó. `1515/TCP` phục vụ enrollment. Agent `002` đã enroll nên bước đầu là xác minh kết nối dữ liệu và keepalive mới. Nếu TCP `1514` thông nhưng Agent vẫn mất kết nối, kiểm tra log và xem bản đăng ký trên Manager có ràng buộc IP cũ hay không. [Kết nối Agent](https://documentation.wazuh.com/current/user-manual/agent/agent-management/agent-connection.html) · [Tùy chọn ràng buộc IP khi enrollment](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/auth.html#use-source-ip)
- Giữ rule F05 `Deny-Wazuh-Dashboard-Direct` trên `443/TCP`. Mở SSH tunnel mới, kiểm tra Dashboard qua loopback và xác minh public `443` vẫn bị chặn. Nếu public IP của VM Azure cũng thay đổi, đối chiếu đích SSH và `client.server.address`. Cập nhật giá trị đang trỏ tới public IP cũ của VM, hoặc kiểm tra DNS nếu dùng hostname. [Kiểm tra Dashboard riêng](../playbooks/wazuh-ingestion-recovery.md#verify-private-dashboard-access) · [Địa chỉ Manager của Agent](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/client.html#address)

Sau khi VM khởi động lại ngày 13/12, kết quả TCP do người dùng báo lần lượt là `True`, `True`, `False` cho `22`, `1514`, `443`. Tệp trạng thái trên Windows ghi Agent `connected`, có `last_keepalive` mới và `last_ack` sau đó một giây. TCP probe trả lời cổng có thông hay không. Tệp trạng thái cho biết Agent đã trao đổi thông điệp điều khiển với Manager. Để chứng minh alert mới được ingest, cần tìm alert đó ở Manager hoặc Dashboard. [Kết quả sau khi bật VM](../PROGRESS.md#december-13-verification-after-the-vm-restarted)

Khi trình duyệt báo lỗi tại `https://127.0.0.1:8443`, kiểm tra `Test-NetConnection 127.0.0.1 -Port 8443` trên Windows trước. Ngày 13/12, loopback trả về `connection refused` và không có listener. Trình duyệt vì thế chưa đi qua SSH tới VM. Agent vẫn có phản hồi mới từ Manager qua đường `1514/TCP` riêng. Kiểm tra qua SSH cho thấy Dashboard, Indexer, Manager và Filebeat đều đang chạy. Sau khi mở tunnel mới, HTTPS trả `200` tại trang đăng nhập. Nếu Windows đã có listener từ tiến trình SSH và HTTPS vẫn lỗi, kiểm tra `wazuh-dashboard` cùng cổng `443` trên VM. [Bằng chứng loopback](../PROGRESS.md#december-13-dashboard-loopback-diagnosis) · [PowerShell mở tunnel](../playbooks/wazuh-ingestion-recovery.md#verify-private-dashboard-access)

1. Vì sao rule theo IP nguồn cũ có thể làm Dashboard timeout sau khi đổi Wi-Fi?
2. Hai địa chỉ loopback trong `127.0.0.1:8443:127.0.0.1:443` thuộc về những máy nào?
3. Khi TCP 22 timeout dù rule đang cho phép, kiểm tra gì ở NSG hiệu lực, mạng nguồn và SSH service?

## Thu hẹp inbound cho Wazuh trên Azure

Phạm vi `/32` xác định một public IPv4. Nhiều máy dùng chung Wi-Fi có thể đi qua cùng một địa chỉ NAT, nên giữ xác thực SSH bằng key. Kiểm tra bằng kết nối mới vì NSG giữ trạng thái của flow đã mở. [Azure NSG](https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview)

- Dùng tunnel SSH hoặc mạng riêng cho Dashboard `443/TCP`. Nếu Dashboard và Manager ở cùng VM hoặc cùng mạng container, API `55000/TCP` có thể dùng đường nội bộ. Rà các client API trước khi thu hồi rule public.
- Giới hạn `1514/TCP` theo egress của các Agent đã đăng ký hoặc subnet VPN của chúng. `1515/TCP` phục vụ enrollment, nên chỉ cho các nguồn đang cần đăng ký và thu hồi quyền từ Internet khi xong. Lấy danh sách Agent hiện có trước khi thay đổi để giữ kết nối của lab khác. [Cổng Wazuh](https://documentation.wazuh.com/current/getting-started/architecture.html#required-ports)
- Azure xét số priority thấp trước. `AllowVnetInBound` có thể bao gồm mạng peering hoặc mạng kết nối qua gateway. Nếu cần phân đoạn các cổng Wazuh trong mạng riêng, đặt allow cho nguồn được duyệt rồi deny hẹp theo cổng với priority cao hơn rule mặc định. Kiểm tra NSG hiệu lực của NIC và subnet. [Azure service tags](https://learn.microsoft.com/en-us/azure/virtual-network/service-tags-overview) · [Thứ tự áp dụng NSG](https://learn.microsoft.com/en-us/troubleshoot/azure/virtual-network/virtual-network-troubleshoot-nsg-blocking-traffic)

Ví dụ, host Windows mới cần `1515/TCP` lúc enroll và cần `1514/TCP` khi gửi alert. Agent đã đăng ký ở VM khác vẫn cần đường riêng đến `1514/TCP`. Thử Dashboard qua tunnel trước khi thu hồi rule HTTPS public cũ.

1. Vì sao nhiều máy trong quán có thể cùng vượt qua điều kiện IP nguồn `/32`?
2. Cổng nào cần trong lúc enroll và cổng nào cần trong suốt vòng đời Agent?
3. Vì sao cần kiểm tra kết nối mới sau khi sửa rule, dù cửa sổ SSH cũ vẫn hoạt động?

## Block 2 trên Wazuh Manager

**Decoder** tách trường từ một dòng JSON. **Rule cha** là điều kiện phân loại mà rule con kế thừa. Trên Wazuh 4.9.2, rule `86600` có sẵn khớp trước khi JSON có cả timestamp và event_type. Gắn rule WIDS dưới rule này giúp bộ lọc của Wazuh xét tiếp năm trường WIDS. Phase 3 xác nhận rule số `110100` trong nhóm esp32_wids, level `7`. Trường `rule_id` trong dữ liệu ứng dụng chứa `WIDS-MGMT-BURST`. [Rule và lệnh tái hiện](../../wazuh/rules/README.md)

Ví dụ, dòng Replay positive giữ count 20, threshold 20, window 10000 ms và BSSID đã ẩn. Đổi riêng project thành OTHER-PROJECT thì JSON vẫn được giải mã, còn kết quả quay về rule cha level 0. Logtest xác nhận kết quả của phiên thử với rule trên đĩa. Block 3 kiểm tra đường Agent, Manager và Dashboard sau khi kích hoạt rule live. [Bằng chứng Manager](../PROGRESS.md#december-11-block-2-wazuh-rule)

1. Vì sao Phase 2 có thể giải mã đúng JSON nhưng Phase 3 vẫn chọn rule khác?
2. ID Wazuh 110100 và trường rule_id của ESP32-WIDS giúp điều tra theo hai cách nào?
3. Khi positive khớp trong logtest, cần thêm bằng chứng gì để xác nhận alert live xuất hiện trên Dashboard?

## Block 3 qua Agent, Manager và Dashboard

**Live ingestion** kiểm tra đúng luồng chuyển log khi hệ thống đang chạy. Sau một lần restart để nạp rule mới, Manager thấy Agent `002` trở lại `Active` và nhận keepalive mới. Hai lượt Replay tạo hai timestamp nguồn khác nhau. Mỗi lượt thêm một dòng positive vào file Agent đang theo dõi. Manager ghi hai alert có ID riêng, cùng rule `110100` và level `7`. [Bằng chứng chạy live](../PROGRESS.md#december-11-block-3-live-wazuh-verification)

File `alerts.json` trên Manager xác nhận rule đã chạy với dữ liệu Agent gửi. Dashboard đọc alert qua Indexer, vì vậy cần đối chiếu riêng kết quả truy vấn ở chặng đó. Khi điều tra, dùng ID alert và timestamp nguồn để nối bằng chứng qua các chặng. [Luồng xử lý alert của Wazuh](https://documentation.wazuh.com/current/user-manual/ruleset/index.html)

Ví dụ, cột `timestamp` trên Dashboard ghi `20:16:45.572` cho lượt Replay đầu. Giá trị này khớp với timestamp ghi alert trên Manager là `13:16:45.572 UTC` sau khi quy đổi sang giờ Việt Nam. Timestamp nguồn trong JSON của lượt đó là `13:16:40.692 UTC`. Đối chiếu giờ ghi alert cùng Agent và rule giúp nối một dòng trên Dashboard với đúng bản ghi Manager. [Bằng chứng đối chiếu](../PROGRESS.md#december-11-block-3-live-wazuh-verification)

1. Vì sao cần kiểm tra keepalive mới của Agent sau khi restart Manager?
2. Hai timestamp nguồn khác nhau giúp xác minh Agent đang theo dõi file JSONL như thế nào?
3. Nếu Manager đã có alert nhưng Dashboard chưa hiện, bạn kiểm tra các thành phần và bộ lọc nào?

## Khôi phục tài khoản Dashboard

Trong bản triển khai Wazuh trên cùng một VM, người dùng đăng nhập Dashboard bằng tài khoản `admin` do Indexer xác thực. Filebeat cũng dùng thông tin xác thực Indexer để chuyển alert từ Manager. **Keystore** là nơi dịch vụ lưu thông tin xác thực. Công cụ đổi mật khẩu của Wazuh đồng bộ thông tin cần thiết trong các keystore liên quan và khởi động lại dịch vụ. [Quản lý mật khẩu Wazuh](https://documentation.wazuh.com/current/user-manual/user-administration/password-management.html)

Ví dụ, sau khi xoay mật khẩu, cả Indexer và Dashboard trả HTTP 200 cho yêu cầu xác thực. `filebeat test output` xác nhận Filebeat kết nối được với Indexer, còn trạng thái Agent `Active` xác nhận Agent đã nối lại với Manager. Chủ lab đăng nhập và xác nhận hai alert Replay trên Dashboard để chốt F03. [Bằng chứng khôi phục quyền truy cập](../PROGRESS.md#december-11-dashboard-account-recovery)

1. Vì sao xoay mật khẩu `admin` có thể ảnh hưởng đến luồng chuyển alert của Filebeat?
2. `filebeat test output` và trạng thái Agent `Active` xác minh hai kết nối nào?
3. Sau khi đăng nhập Dashboard thành công, cần đối chiếu các trường nào để xác nhận hai alert Replay của Block 3?

## Block 4 SOC triage và phục hồi ingestion

**Triage** là bước đánh giá alert để quyết định đóng, theo dõi hay escalation. Analyst đối chiếu sensor, subtype, timestamp nguồn và số đếm với lịch test, log AP/controller cùng dấu hiệu ảnh hưởng trên client. Một burst khớp với lịch Replay có thể đóng dưới dạng bài thử. Một burst chưa rõ nguyên nhân cần thêm bằng chứng. [Playbook triage](../playbooks/wids-mgmt-burst-triage.md)

**Phục hồi ingestion** được xác nhận khi một event mới đi qua Logcollector, Agent, Manager, Filebeat và Indexer rồi truy vấn được trên Dashboard. Sau khi Agent bật lại và theo dõi file, Replay positive tạo một alert có ID Manager `1796996953.241660` và timestamp nguồn `2026-12-11T13:49:11.755Z`. Truy vấn Dashboard trả đúng một bản ghi cùng ID. Bài thử xác nhận event mới sau phục hồi. [Playbook phục hồi](../playbooks/wazuh-ingestion-recovery.md) · [Bằng chứng Block 4](../PROGRESS.md#december-11-block-4-soc-triage-and-ingestion-recovery)

1. Khi nào đóng một burst là bài thử hoặc sự kiện lành tính, và khi nào escalation?
2. Vì sao trạng thái Agent `Active` chưa đủ để chốt phục hồi ingestion?
3. Nếu `alerts.json` đã có alert mà Dashboard chưa thấy, kiểm tra Filebeat, Indexer và bộ lọc theo thứ tự nào?

## F05 Dashboard qua SSH tunnel

**NSG** xét các rule theo thứ tự priority và áp dụng rule phù hợp đầu tiên trong nhóm. Rule Deny `305` chặn TCP `443` tới đúng VM trước rule Allow `310` cũ. Browser Windows gửi HTTPS vào cổng loopback của SSH client. Kết nối qua Azure đi trên TCP `22`. Sau khi xác thực, `sshd` kết nối tới Dashboard ở loopback cổng `443` của VM. [Azure NSG](https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview) · [SSH local forwarding](https://man.openbsd.org/ssh.1#L)

Ví dụ, sau khi gỡ Allow cũ, hai kết nối TCP mới tới public `443` đều hết thời gian chờ. Một SSH session mới truy vấn được đúng alert synthetic `1796996953.241660`. Hai phép thử xác nhận chính sách chặn đường HTTPS trực tiếp và giữ quyền truy cập vận hành qua tunnel. [Bằng chứng F05](../PROGRESS.md#december-11-f05-private-dashboard-access)

1. Vì sao NSG dùng private IP của VM làm đích cho rule inbound?
2. Vì sao phải mở kết nối mới khi kiểm tra một thay đổi NSG?
3. Hai địa chỉ loopback trong lệnh SSH local forwarding thuộc những máy nào?
