# Tổ chức repo ESP32-WIDS để làm việc nhóm

**Ranh giới thành phần** cho biết phần nào chịu trách nhiệm cho từng bước. `firmware/` tạo telemetry. `collector/` nhận và kiểm tra đầu vào. `detection/` áp quy tắc và tạo alert. `schemas/` định nghĩa dữ liệu mà các thành phần trao đổi. Khi đổi một trường trong schema, người phụ trách bên tạo và bên nhận cùng kiểm tra ảnh hưởng.

**Contract test** kiểm tra dữ liệu qua ranh giới thành phần. Bộ test ở `tests/contracts/` dùng fixture tổng hợp trong `tests/fixtures/`. Chia fixture theo định dạng giúp người viết test chọn đúng đầu vào cho từng bước. `telemetry/` chứa JSON hoặc JSONL thuần, `envelopes/` thêm thời điểm host nhận, `alerts/` chứa đầu ra của detection và `serial/` dành cho ví dụ có tiền tố `WIDS:`.

Luồng làm việc khi đổi contract là sửa schema → cập nhật fixture đúng nhóm → chạy contract test → rà ảnh hưởng ở firmware, collector, detection và Wazuh theo trường đã đổi. README tại từng thư mục chỉ ra nơi bắt đầu và tài liệu liên quan.

Ví dụ, khi kiểm tra đường dẫn Replay mẫu, `replay.example.toml` chọn một file trong `tests/fixtures/telemetry/`. Test kiểm tra file đó tồn tại từ gốc repo. Khi viết test cho framing, lấy dữ liệu từ `tests/fixtures/serial/` để có các dòng `WIDS:` và debug tổng hợp. [Chỉ mục fixture](../../tests/fixtures/README.md)

GitHub chọn README cho trang chính theo thứ tự `.github/`, thư mục gốc, rồi `docs/`. Ví dụ, nếu cả `.github/README.md` và `README.md` ở gốc đều tồn tại, khách truy cập sẽ thấy bản trong `.github/`. Repo dùng `.github/OVERVIEW.md` để vẫn mô tả được thư mục cấu hình và dành phần giới thiệu trên trang chính cho README gốc. [Quy tắc chọn README của GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)

## Câu hỏi phỏng vấn

1. Vì sao nên tách JSONL thuần khỏi fixture USB Serial có tiền tố `WIDS:`?
2. Khi sửa kiểu của một trường telemetry, bạn cần phối hợp với những phần nào và kiểm tra bằng chứng gì?
3. Cấu trúc thư mục giúp phân biệt thay đổi rule Wazuh với thay đổi quy trình triage như thế nào?
4. Vì sao README ở thư mục `.github/` có thể xuất hiện trên trang chính dù README ở gốc đã có nội dung đúng?
