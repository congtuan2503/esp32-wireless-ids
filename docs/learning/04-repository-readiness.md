# Đánh giá repo trước khi bắt đầu triển khai

**Data contract** mô tả dữ liệu hợp lệ ở ranh giới giữa các thành phần. Dự án có ba contract cho telemetry, host envelope và security alert. Bộ schema test giúp kiểm tra phiên bản, trường bắt buộc và cấu trúc. Parser cần thêm kiểm tra ở bước đọc JSON, vì dữ liệu có thể sai trước khi tạo được object để đưa vào validator.

**Git baseline** là commit đầu tiên được nhóm dùng làm mốc so sánh. **CI** chạy kiểm tra tự động trên các thay đổi và gắn kết quả với một phiên bản cụ thể. Repo hiện chạy được kiểm tra cục bộ. Khi có baseline và CI, thành viên khác có thể chỉ ra chính xác phiên bản nào đã qua cùng bộ kiểm tra.

Luồng ngày đầu là đầu vào tổng hợp → đọc JSON nghiêm ngặt → kiểm tra schema telemetry → trả bản ghi hợp lệ hoặc mã lý do an toàn. Bắt đầu offline để kiểm thử lặp lại được và xác định lỗi ở lớp xử lý dữ liệu trước khi có thêm biến số từ Serial, ESP32 và Wazuh.

Ví dụ, khi gặp JSON sai cú pháp, parser trả mã lý do để bộ đếm tăng. Tệp log chẩn đoán chỉ cần lý do hoặc số dòng. Cách này giúp người vận hành điều tra lỗi mà không lưu lại MAC/BSSID có thể xuất hiện trong dữ liệu đầu vào. [Framing và chính sách dữ liệu](../ARCHITECTURE.md#firmware-wire-framing)

## Tạo mốc trong Git

Tệp đang sửa đi từ working tree vào staging area trước khi tạo commit cục bộ. Ví dụ, dùng `git diff --cached --name-only` để xem danh sách tệp sẽ vào mốc đầu tiên và kiểm tra fixture tổng hợp có mặt, còn log thực tế nằm ngoài danh sách. Một lần push sau đó mới đồng bộ commit với remote đã chọn.

## Câu hỏi phỏng vấn

1. Điều gì giúp kết luận có thể bắt đầu viết parser, và bằng chứng nào cần có để nghiệm thu parser?
2. Vì sao cần xử lý lỗi lúc đọc JSON trước khi chạy schema validator?
3. `pytest` chạy đạt ở máy cá nhân khác gì với một lần chạy CI gắn với commit của nhóm?
4. Làm thế nào để kiểm thử rằng cấu hình mặc định không lưu telemetry khi `persist_identifiers` là `false`?
5. Làm sao kiểm tra những tệp sẽ được đưa vào commit và xác định commit đã có trên remote chưa?
