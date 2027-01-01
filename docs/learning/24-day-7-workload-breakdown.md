# Day 7 — Demo lại và bàn giao MVP

<a id="ke-hoach-2027-01-01"></a>
## Kế hoạch 01/01/2027

Giờ Việt Nam. [Bản rà soát](../PROGRESS.md#january-1-day-7-workload-review) ghi nhận `main` đạt 46/50 và [PR #2](https://github.com/congtuan2503/esp32-wireless-ids/pull/2) đạt 47/50 theo checklist. [GitHub Actions](https://github.com/congtuan2503/esp32-wireless-ids/actions/runs/51939515326) đã chạy thành công. Có thể dùng kết quả đó để xét G02. Mốc 48/50 phụ thuộc việc cập nhật bằng chứng và checklist trên nhánh PR.

**Đề xuất 90 phút tập trung** tính từ khi bắt đầu, chưa gồm thời gian chờ duyệt hoặc chạy benchmark. Các bước G05 và G09 dưới đây là phần chuẩn bị cho bàn giao.

| Phút | Ưu tiên | Công việc | Tiêu chí hoàn thành |
| --- | --- | --- | --- |
| 0–15 | P0 · 4B | Ghi head SHA, SHA GitHub checkout, link job và kết quả vào [hồ sơ G02](../evidence/github-actions-g02.md). Đối chiếu với [checklist](../ACCEPTANCE_CHECKLIST.md). | Có thể truy từ G02 đến đúng job, giải thích 463 PASS và 1 XFAIL. Đếm lại sau khi cập nhật. |
| 15–25 | P0 · 4C | So sánh danh sách 135 file với [phạm vi G08](../evidence/publication-review-g08.md). Rà các thay đổi sau lần kiểm tra trước. | Liệt kê file thay đổi và kết quả rà dữ liệu nhạy cảm, đường dẫn, liên kết. |
| 25–40 | P0 · 4C | Tách bằng chứng Replay, ESP32 thật, Live dùng Serial mô phỏng tới Wazuh và CI. | Mỗi kết luận có nguồn, ngày và giới hạn. Ghi cách tránh gián đoạn qua PowerShell pipeline khi cần summary. |
| 40–60 | P1 · G05 | Soạn phương án đo Replay synthetic. Xác định cỡ dữ liệu, tỷ lệ burst, máy đo, điểm bắt đầu và kết thúc, số lần lặp và ngưỡng đề xuất. | Có bảng để duyệt throughput (record/s), latency p95 (ms) và số alert mong đợi. Chờ duyệt trước khi đo. |
| 60–80 | P1 · G09 | Đối chiếu 41 mục A–F và 9 mục G với bằng chứng. | Có bản nháp đủ 50 dòng, nêu rõ mục còn thiếu và điều kiện để đóng. Nếu G05 chưa đo, ghi OPEN. |
| 80–90 | P1 · 4C | Rà lại tài liệu vừa sửa, kiểm tra liên kết, số liệu và phạm vi G08. | Xác định bản sẵn sàng để review và các việc còn chờ. Nếu cập nhật PR, đối chiếu CI trên SHA mới. |

**Vì sao phải phân biệt hai SHA?** GitHub thử ghép head `faa6591` của PR với base `29fe03c`, rồi chạy test trên bản ghép tạm `cbf71bf`. Job thành công cho biết bộ test chạy được trên bản đó. PR vẫn mở. Nếu head thay đổi, cần xem run tương ứng để kết luận về phiên bản mới.

**Ví dụ cho G05.** Replay 19 frame cho 0 alert và 20 frame cho 1 alert giúp kiểm tra ranh giới phát hiện. Để đo tốc độ, cần giữ kết quả mong đợi khi tăng số bản ghi và quy định rõ có tính thời gian đọc file, ghi alert hay không. p95 là mốc mà khoảng 95% số lần xử lý hoàn thành trong thời gian đó hoặc nhanh hơn. Thời gian chạy cả bộ pytest bao gồm cả khởi tạo môi trường test và các ca dừng tiến trình.

### Đối chiếu trên Windows 11

Chạy PowerShell tại thư mục gốc repo với Git và GitHub CLI đã đăng nhập. Hai lệnh Git đầu xem trạng thái local. Các lệnh GitHub đọc PR và run đã kiểm tra.

```powershell
git status --short --branch
git diff --stat main...HEAD
gh pr view 2 --json state,baseRefOid,headRefOid,statusCheckRollup
gh run view 51939515326 --json headSha,status,conclusion,url
gh run view 51939515326 --log | Select-String 'HEAD is now at|passed, .*xfailed|Windows offline regression - PASS'
Select-String -Path docs/ACCEPTANCE_CHECKLIST.md -Pattern '^- \[ \] [A-G][0-9]{2} '
```

### Câu hỏi phỏng vấn ngày 01/01

1. Cần đối chiếu những SHA nào để biết CI đã thử phiên bản nào của PR?
2. Vì sao 463 PASS và một XFAIL vẫn có thể đáp ứng G02 nhưng chưa đủ để đánh giá G05?
3. Khi trình bày F07, phần nào dùng dữ liệu mô phỏng và phần nào đã được xác minh trong lab?

## Mốc ban đầu ngày 12/12/2026

Ngày 12/12/2026, Asia/Saigon. GitHub `main` và local `HEAD` khớp commit `ccaf080`. Day 6 đã có bằng chứng F01–F06. Bằng chứng Live ngày 05/12 ghi nhận một beacon từ ESP32 qua USB Serial. Bằng chứng Wazuh ngày 11/12 đi từ synthetic Replay qua Agent và Manager tới Dashboard riêng. Lần rà soát hôm nay chạy lại được 366 pytest trên Python 3.14.2. [Tiến độ và bằng chứng](../PROGRESS.md#december-12-day-7-workload-review)

## Block 4A

**26/12/2026 · Đề xuất làm CI offline ở Block 4B.** Chưa phát hiện lỗi chặn kịch bản demo đã duyệt. [Nhật ký, số liệu và lệnh PowerShell](../PROGRESS.md#december-26-day-7-block-4a) · [Kịch bản demo](../demos/soc-demo-walkthrough.md)

### Vì sao có XFAIL mà vẫn có thể demo?

**Regression test** kiểm tra hành vi đã hoạt động sau khi hệ thống thay đổi. Lượt đầu trong sandbox bị Windows từ chối tạo hard link. Test cần hai đường dẫn trỏ tới cùng một file để xác minh collector từ chối ghi đè cấu hình. Chạy lại toàn bộ suite ngoài sandbox trên cùng máy, giữ nguyên code và dùng thư mục tạm mới, cho kết quả 436 PASS và 1 XFAIL. Bỏ test này sẽ làm mất một kiểm tra bảo vệ dữ liệu.

**Graceful shutdown** là dừng có kiểm soát, đóng tài nguyên và báo kết quả cho bên gọi. Khi dừng Live trong lúc chờ, cần xem riêng file alert, mã thoát của từng tiến trình và phần tổng kết trên console. Trong ba cặp kiểm tra bổ sung, cả sáu file đều giữ nguyên dòng cũ và có đúng một alert mới hợp lệ.

| Cách dừng Live khi đang chờ | Kết quả 3 lượt | Ảnh hưởng |
| --- | --- | --- |
| Ctrl+C trực tiếp | 3/3 có summary, mã thoát 0 | Bên gọi nhận được kết quả cuối. |
| Ctrl+C qua PowerShell pipeline | 3/3 thiếu summary. Python thoát 0, launcher trả `0xFFFFFFFF`, shell trả 1. | Automation có thể hiểu sai rằng chưa ghi được alert và gửi lại. |

**XFAIL** là lỗi đã biết mà test nhận diện theo điều kiện cụ thể. [Test Windows](../../tests/integration/test_windows_shutdown.py) kiểm tra file, traceback và trạng thái interpreter trước khi phân loại lỗi của launcher và shell. Nếu file sai hoặc Python thoát lỗi, test sẽ FAIL. Mã thoát 0 của pytest vẫn có thể đi kèm XFAIL.

```mermaid
flowchart TD
    A["Đọc kết quả regression và Replay"] --> B{"Có lỗi mới, sai alert hoặc lộ định danh?"}
    B -->|Có| C["Xác minh và ưu tiên sửa lỗi chặn"]
    B -->|Không| D{"Demo cần Ctrl+C qua pipeline?"}
    D -->|Có| E["Kiểm tra cách dừng và yêu cầu summary"]
    D -->|Không| F["Giữ giới hạn đã biết và đề xuất CI"]
    E -->|Cần summary và không có cách thay thế| C
    E -->|Timeout đáp ứng yêu cầu| F
```

**Ví dụ.** Shell trả 1 sau Ctrl+C nhưng alert đã nằm trong log. Nếu chạy lại ngay, cùng tình huống có thể bị ghi hai lần. Cần kiểm tra log trước khi thử lại. Khi cần summary, có thể để Live verifier kết thúc bằng timeout. Nếu ngắt lúc ghi, phải kiểm tra riêng vì không thể suy từ kết quả khi đang chờ.

**Áp dụng cho demo.** Offline và Hybrid đều chạy Replay đến hết file. Hai fixture trả về 19 record với 0 alert và 20 record với 1 alert. Hybrid chỉ thêm bước xem lại sự kiện F07 có sẵn. Nếu không truy cập được Dashboard, dùng [bằng chứng đã lưu](../evidence/live-to-wazuh-f07.md). Lỗi pipeline được xếp mức Medium vì ảnh hưởng automation nhưng không nằm trong các bước bắt buộc của demo. Chưa truy cập lại Dashboard trong Block 4A.

### Câu hỏi phỏng vấn cho Block 4A

1. Nếu shell thoát 1, Python thoát 0 và log có thêm một alert, cần kiểm tra gì trước khi retry?
2. Vì sao kiểm tra trên Ubuntu có thể xanh nhưng chưa đủ bằng chứng cho hai ca Ctrl+C của Windows?
3. Làm sao phân biệt lỗi tạo hard link của môi trường với lỗi collector cho phép ghi đè cấu hình?
4. Yêu cầu nào của buổi demo có thể khiến hạn chế PowerShell pipeline trở thành lỗi chặn?

## Kế hoạch 26/12/2026

Giờ Việt Nam. [Rà soát repo](../PROGRESS.md#december-26-day-7-workload-review) xác nhận local và GitHub `main` cùng ở `29fe03c`. Sau Block 3A và [F07](../evidence/live-to-wazuh-f07.md), [checklist](../ACCEPTANCE_CHECKLIST.md) đạt 46/50. Commit nghiên cứu multi-site giữ nguyên mục tiêu bàn giao. Các mốc dưới đây tính từ lúc bắt đầu, tổng cộng **125 phút** theo ngân sách Day 7 còn lại. Đây là kế hoạch.

| Phút | Ưu tiên | Việc cần làm | Đầu ra cần kiểm tra |
| --- | --- | --- | --- |
| 0–5 | P0 · 3B | Chọn lệnh từ [demo Replay](../../collector/README.md#local-security-alert-demo) và hai fixture. | Kịch bản ghi rõ thư mục chạy, hai file kết quả riêng và cấu hình detection. |
| 5–12 | P0 · 3B | Mô tả ngưỡng và kết quả dự kiến của từng fixture. | 19 record tạo 0 alert. 20 record tạo 1 alert hợp lệ với `evidence.bssid = null`. |
| 12–20 | P0 · 3B | Dẫn người xem từ alert tới [SOC triage](../playbooks/wids-mgmt-burst-triage.md). | Phân biệt ba nguồn bằng chứng bên dưới. Đối chiếu ID, thời gian, sensor và rule, rồi giải thích quyết định xử lý. |
| 20–28 | P0 · 3C | Lập danh sách file bàn giao và kiểm tra link nội bộ. | Các tài liệu và hình minh họa được dẫn đều có trong gói. Loại Graphify, ghi chú 13 và dự án beacon smoke. |
| 28–35 | P0 · 3C | Rà diff, log, ảnh và các file được chọn cho G08. | Ghi phạm vi đã kiểm tra và mọi điểm còn vướng. Loại secrets, định danh thật, capture thô và bản xuất Dashboard gốc. Rà lại nếu gói thay đổi. |
| 35–50 | P1 · 4 | Chọn một lỗi chặn bàn giao có thể tái lập. Nếu không có, chọn [CI offline](../../.github/workflows/README.md). | Có ca kiểm tra cụ thể cho lỗi hoặc phạm vi pytest chạy độc lập với ESP32, secrets và SIEM. |
| 50–110 | P1 · 4 | Xử lý đúng nhánh đã chọn và kiểm tra lại. | Có kết quả trước/sau cho lỗi hoặc workflow pytest. Chỉ đóng G02 khi có GitHub Actions run thành công kèm SHA và URL. |
| 110–125 | P1 · 4 | Cập nhật bằng chứng, giới hạn và trạng thái G02, G05, G08, G09. | Ghi rõ việc chưa chạy. G05 cần thống nhất workload, chỉ số và ngưỡng trước khi đo. G09 cần đối chiếu đủ 50 mục trong báo cáo cuối. |

**Nếu chỉ có 35 phút**, ưu tiên kịch bản và rà gói demo. Nếu còn file chưa rà, giữ G08 mở và ghi rõ file cần kiểm tra tiếp. Giới hạn Ctrl+C qua PowerShell pipeline đã có [bằng chứng riêng](../evidence/live-to-wazuh-f07.md#windows-shutdown). Chỉ ưu tiên xử lý khi ảnh hưởng cách demo đã chọn.

### Prototype trước Block 3B

Prototype là phiên bản chạy được để kiểm chứng một giả thuyết. Ở đây, liệu metadata từ sensor có đủ để nhận ra một cụm frame bất thường và đưa cho SOC một cảnh báo giải thích được? MVP còn cần người khác chạy lại được, hiểu giới hạn và xử lý alert an toàn. Các block 3B–4C cùng phục vụ một prototype.

**Ai ra quyết định?** [Live](../../collector/live.py) và [Replay](../../collector/replay.py) đưa dữ liệu qua bước kiểm tra schema rồi dùng cùng [detector Python](../../detection/burst.py). Detector đếm frame bằng `uptime_ms` của sensor, nên đọc file nhanh hay chậm vẫn giữ được khoảng cách thời gian giữa các frame. [Bộ tạo alert](../../collector/alerts.py) chỉ xuất các trường được chọn. [Rule Wazuh](../../wazuh/rules/esp32-wids_rules.xml) nhận diện JSON đã có kết luận của detector và gán level. Analyst đối chiếu với lịch kiểm thử, log AP và ảnh hưởng tới người dùng.

**Vì sao chọn thuật toán này?** Với [cấu hình mẫu](../../configs/detection.example.toml), SOC có thể giải thích từng quyết định bằng nhóm, số đếm và thời gian. Cửa sổ trượt giữ các frame trong 10 giây gần nhất mỗi khi có event mới. Hàng đợi bỏ frame cũ nhất trước, bộ đếm cập nhật riêng theo sensor, BSSID và subtype. Cooldown hạn chế alert lặp trong cùng nhóm. Các giá trị 20, 10 giây và 30 giây dùng để kiểm thử, chưa được tối ưu cho môi trường thực tế.

| Thay đổi một yếu tố trong dữ liệu tổng hợp | Kết quả kiểm tra trong bộ nhớ ngày 26/12 | Lý do |
| --- | --- | --- |
| Dừng ở frame 19 rồi so với fixture 20 | 0 và 1 quyết định | Frame thứ 20 ở `2.000 ms` đạt ngưỡng. BSSID trong alert là `null`. |
| Chia 20 frame thành 10 deauthentication và 10 disassociation | 0 quyết định | Mỗi subtype có bộ đếm riêng. |
| Dời frame cuối tới `10.100 ms` | 0 quyết định | Frame đầu ở `100 ms` vừa hết hạn tại biên trái, còn 19 frame. |
| Thêm frame 21 ở `2.100 ms` vào fixture 20 ban đầu | Vẫn chỉ có 1 quyết định | Cùng nhóm đang trong cooldown. |

Các biến thể được tạo trong bộ nhớ, giữ nguyên fixture trên đĩa. [Mô hình tương tác](25-wids-flow.html) minh họa từng bước bằng dữ liệu tổng hợp. Xem thêm [F07](../evidence/live-to-wazuh-f07.md) để hiểu đường tự động ghi alert của Live.

| Block | Lý do chọn và thứ tự thực hiện |
| --- | --- |
| 3B · Kịch bản SOC | Xác định người xem phải giải thích được điều gì, từ lý do phát hiện đến quyết định triage. Đây là kịch bản thuyết trình dùng công cụ sẵn có. |
| 3C · Rà bản bàn giao | Khi đã biết demo dùng file nào, có thể rà chính xác dữ liệu được chia sẻ. Dù alert đã ẩn BSSID, ảnh Dashboard vẫn có thể lộ hostname. |
| 4A · Xác định lỗi chặn | Dùng kịch bản để quyết định mức độ ảnh hưởng. Lỗi Ctrl+C của PowerShell pipeline chỉ chặn phần trình diễn cần chính cách dừng đó và kết quả cuối. |
| 4B · Sửa lỗi hoặc CI | Ưu tiên khôi phục bước demo bị hỏng. Khi luồng ổn định, GitHub Actions có thể kiểm tra hồi quy bằng pytest offline trên từng commit. |
| 4C · Tổng kết | Gắn mỗi tuyên bố với bằng chứng đúng phạm vi. Một lần chạy CI có thể chứng minh test đạt trên runner. G05 còn cần mục tiêu và phép đo hiệu năng riêng. |

**Câu hỏi phỏng vấn về thiết kế**

1. Vì sao dùng `uptime_ms` để đếm frame và dùng UTC để truy vết alert giữa các hệ thống?
2. Nếu bỏ phân nhóm theo subtype, ví dụ 10 + 10 sẽ thay đổi thế nào?
3. Nếu detector đã tạo alert nhưng Dashboard không có bản ghi, cần kiểm tra lần lượt những điểm nào?

### Phân biệt bằng chứng khi chuẩn bị demo

Replay ghi **snapshot**, tức kết quả riêng của một lượt chạy. Live dùng **append** để thêm từng alert vào log mà Agent theo dõi. Phân biệt hai cách ghi giúp xác định bước nào đã được tự động hóa và SOC thực sự nhận được gì.

| Bằng chứng đã có | Phạm vi kết luận |
| --- | --- |
| [ESP32 ngày 23/12](../PROGRESS.md#live-to-wazuh-block-4-offline-verification) | 129 record thật qua USB Serial, 0 alert. Phiên này chỉ kiểm chứng tiếp nhận thụ động. |
| [Replay ngày 11/12](../PROGRESS.md#december-11-block-3-live-wazuh-verification) | Người vận hành đưa alert tổng hợp từ snapshot vào log. Agent chuyển tới Manager và Dashboard. |
| [F07 ngày 23/12](../evidence/live-to-wazuh-f07.md) | Serial mô phỏng → Live collector → tự động append → Agent → Manager và Dashboard thật. Hai nơi khớp cùng alert khi Live còn chạy. |

**Ví dụ.** Với cấu hình mẫu, record thứ 20 cùng nhóm trong 10 giây tạo `WIDS-MGMT-BURST`. Trong F07, Manager và Dashboard khớp rule `110100`, level `7`. SOC có thể đóng ca kiểm thử khi sensor và thời gian khớp phiên mô phỏng đã lên lịch. Với một burst chưa rõ nguồn gốc, cần đối chiếu thêm log AP và tác động tới client trước khi kết luận.

### Kiểm tra lại mốc lập kế hoạch

Từ thư mục gốc repo trong Windows 11 PowerShell, dùng các lệnh sau để xem trạng thái tại thời điểm chạy. Lệnh truy vấn remote cần quyền đọc GitHub.

```powershell
git rev-parse HEAD
git ls-remote origin refs/heads/main
git status --short --untracked-files=all
git ls-files .github/workflows
git grep -c -F -- '- [x]' docs/ACCEPTANCE_CHECKLIST.md
git grep -F -- '- [ ]' docs/ACCEPTANCE_CHECKLIST.md
```

### Câu hỏi phỏng vấn ngày 26/12

1. Vì sao file Replay có một alert hợp lệ vẫn chưa đủ để xác nhận Dashboard đã nhận alert đó?
2. F07 và phiên ESP32 có 129 record kiểm chứng những phần nào của hệ thống?
3. Khi pytest local đã đạt, cần thêm bằng chứng gì để đóng G02? Vì sao thời gian chạy pytest chưa đủ cho G05?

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
