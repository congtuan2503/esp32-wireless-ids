# Bài 00 — Nền tảng dự án ESP32-WIDS

Ngày: 27/10/2026, múi giờ Asia/Saigon.

## Phạm vi nhiệm vụ đầu tiên

Thư mục ban đầu trống và chưa được khởi tạo thành Git repository. Nhiệm vụ này tạo quy tắc làm việc, roadmap, nhật ký tiến độ và checklist nghiệm thu. Chưa có firmware, Python backend hoặc Wazuh integration để chạy thử.

## Khái niệm cốt lõi

- **WIDS (Wireless Intrusion Detection System):** hệ thống quan sát hoạt động mạng không dây và phát hiện dấu hiệu đáng ngờ để hỗ trợ điều tra.
- **Passive monitoring:** quan sát các frame nhận được mà không tạo lưu lượng tấn công. Dự án không phát deauthentication frames hoặc thực hiện packet injection.
- **Management frame:** frame phục vụ quản lý kết nối Wi-Fi, ví dụ beacon, deauthentication và disassociation. Một frame deauthentication có thể xuất hiện hợp lệ; chỉ riêng sự hiện diện của nó chưa chứng minh có tấn công.
- **Telemetry:** dữ liệu quan sát tối thiểu được sensor gửi đến collector. Dự án chỉ cần metadata phục vụ detection, không thu credentials hoặc user payload.
- **JSON Lines (JSONL):** mỗi dòng chứa một JSON value; hợp đồng dự án sẽ yêu cầu mỗi dòng telemetry là một JSON object. Ranh giới dòng giúp đọc luồng serial và phát lại từ file, nhưng parser vẫn cần xử lý dòng hỏng hoặc bị cắt.
- **Versioned schema:** hợp đồng dữ liệu có phiên bản, giúp producer và consumer nhận biết dữ liệu có tương thích hay không.
- **Detection engine:** thành phần áp dụng rule lên các event hợp lệ để tạo alert có bằng chứng giải thích được.
- **SIEM / SOC:** SIEM tập trung và hỗ trợ phân tích security events; SOC sử dụng dữ liệu đó để triage, điều tra và quyết định xử lý. Trong dự án, Wazuh đảm nhiệm phần SIEM.
- **Acceptance Criteria:** điều kiện có thể kiểm chứng để kết luận một nhiệm vụ đạt yêu cầu. Một checkbox chỉ được đánh dấu khi có bằng chứng tương ứng.

## Vì sao chọn kiến trúc này?

ESP32 phụ trách quan sát và gửi metadata; Python phụ trách parsing, detection và alert output. Cách chia này giúp thay đổi rule và kiểm thử trên máy tính mà không phải nạp lại firmware cho mọi thay đổi thuật toán.

Live Mode và Replay Mode đi qua cùng parser/detection để các tình huống đã kiểm thử bằng replay có ý nghĩa đối với đường xử lý live. Replay Mode cho phép tạo input có kết quả kỳ vọng rõ ràng khi chưa có phần cứng hoặc SIEM.

Wazuh nhận alert để phục vụ SOC workflow. Việc Python tạo được file alert và việc Wazuh hiển thị được alert là hai mốc cần bằng chứng riêng. Tương tự, build firmware thành công chưa chứng minh firmware đã chạy trên ESP32.

Trong nhiệm vụ này chưa lựa chọn thuật toán detection cụ thể. Roadmap dự kiến bắt đầu bằng rule đếm các frame liên quan trong một time window, với tham số cấu hình và kiểm thử boundary trước khi tích hợp.

## Luồng dữ liệu dự kiến

1. ESP32 quan sát management frames trong mạng lab được phép, sau khi đã xác nhận anten ngoài phù hợp.
2. Sensor gửi metadata theo từng dòng JSON có version qua USB Serial; hợp đồng Task 1 sau đó quy định tiền tố `WIDS:` trước JSON.
3. Live adapter đọc serial; Replay adapter đọc JSONL synthetic hoặc đã được sanitize.
4. Shared parser kiểm tra cấu trúc, phiên bản và giá trị trước khi đưa event vào detection engine.
5. Detection engine đánh giá rule với threshold/time window được cấu hình.
6. Alert writer ghi JSON security alerts; Wazuh Agent thu thập để chuyển đến Wazuh SIEM.
7. SOC Analyst kiểm tra bằng chứng và bối cảnh trên dashboard trong môi trường riêng tư.

Đây là luồng thiết kế, chưa phải kết quả chạy thực tế.

## Ví dụ cụ thể

Giả sử một replay fixture chứa 25 synthetic deauthentication events trong 10 giây, cùng nhóm event được rule theo dõi. Một cấu hình minh họa yêu cầu phát hiện khi có ít nhất 20 event trong cửa sổ 10 giây có thể tạo một burst alert khi đạt ngưỡng. Định nghĩa cửa sổ và cách xử lý event đúng biên cần được chốt trong hợp đồng detection sau này.

Các số 20, 25 và 10 giây chỉ minh họa, chưa phải threshold được triển khai hoặc benchmark. Fixture dùng identifier synthetic, chẳng hạn BSSID `02:00:00:00:00:01`; không cần phát frame thật để mô phỏng input cho engine. Alert biểu thị hoạt động đáng ngờ cần triage, chưa đủ kết luận có tấn công thành công.

## Trạng thái bằng chứng

- **PASS:** kiểm tra đã chạy và đạt tiêu chí đã xác định.
- **FAIL:** kiểm tra đã chạy nhưng không đạt tiêu chí.
- **SKIPPED:** kiểm tra bị bỏ qua có chủ đích hoặc do điều kiện của test runner; phải nêu lý do.
- **NOT RUN:** kiểm tra chưa được thực hiện, chẳng hạn chưa có firmware, phần cứng hoặc SIEM.

Trong nhiệm vụ này chỉ kiểm tra tài liệu. Chưa xác nhận anten ngoài phù hợp, vì vậy chưa đưa ra hướng dẫn kích hoạt RF. Không cần kết nối ESP32 để nghiệm thu bộ tài liệu.

## Câu hỏi phỏng vấn và gợi ý trả lời

1. **Vì sao ESP32 xử lý capture còn Python xử lý detection?**
   ESP32 phù hợp vai trò sensor; tách detection sang host giúp kiểm thử, cấu hình và cập nhật rule thuận tiện. Cần thiết kế hợp đồng dữ liệu và cân nhắc băng thông serial, buffering, mất event.
2. **Replay Mode giúp kiểm thử những gì và không chứng minh được điều gì?**
   Nó kiểm thử parser, time semantics, detection và alert output một cách lặp lại. Nó chưa chứng minh độ chính xác capture, chất lượng RF hoặc khả năng chạy thật trên ESP32.
3. **Vì sao cần versioned schema khi đã dùng JSON?**
   JSON chỉ cung cấp cú pháp; schema xác định ý nghĩa, kiểu và yêu cầu của dữ liệu. Phiên bản cho phép phát hiện producer/consumer không tương thích.
4. **Một deauthentication burst có đủ để kết luận bị tấn công không?**
   Không. Cần kiểm tra bối cảnh, hoạt động hợp lệ, coverage và hạn chế của sensor; rule tạo tín hiệu điều tra.
5. **Làm sao chứng minh hệ thống đã tích hợp Wazuh?**
   Cần bằng chứng alert đi qua Agent, được manager xử lý và xuất hiện với field mapping mong đợi. File JSON được tạo trên host mới chỉ chứng minh local alert output.
6. **Vì sao build thành công không đồng nghĩa với nghiệm thu hardware?**
   Build xác nhận mã được biên dịch theo cấu hình; hardware run mới kiểm tra hành vi thiết bị và đường truyền trong điều kiện thực tế.
