# 29 · Kiểm tra dữ liệu trước khi bàn giao ESP32-WIDS

Ngày 26/12/2026 · Day 7, Block 3C · [Báo cáo G08 và lệnh PowerShell](../evidence/publication-review-g08.md)

## Tại sao cả hai file demo có thể biến mất?

Lúc bắt đầu rà soát, Git đã theo dõi 126 file. README trên máy dẫn được tới [runbook](../demos/soc-demo-walkthrough.md) và [lời thuyết trình](28-soc-demo-walkthrough.md) vì cả hai đã có trên đĩa. Tuy nhiên, chúng vẫn là file **untracked**. Nếu chỉ bàn giao commit hiện tại, người nhận sẽ thiếu cả hai.

Vì vậy trước hết phải chọn chính xác tập file. Đợt này dùng bản hiện có trên máy của 126 file tracked, hai tài liệu demo và hai tài liệu G08. Mỗi liên kết phải có đích trong tập 130 file, kể cả khi một file riêng trên máy có thể làm liên kết trông như đang hoạt động.

## Ba phạm vi cần phân biệt

| Phạm vi | Câu hỏi | Ví dụ |
| --- | --- | --- |
| Working tree | Trên đĩa đang có gì? | Có thể có log lab, cấu hình riêng và bản nháp. |
| Index và commit | Nội dung nào đã được chọn cho commit kế tiếp và nội dung nào đã lưu trong lịch sử? | Index chứa phiên bản đã stage. Một file có thể được sửa tiếp sau khi stage. |
| Tập bàn giao | Người nhận sẽ có những gì? | Gồm tài liệu demo, fixture tổng hợp và HTML. Loại thư mục Git, log thô và dữ liệu riêng. |

```text
126 file tracked + 2 tài liệu demo + 2 tài liệu G08
                    ↓
           Chốt 130 đường dẫn
                    ↓
     Kiểm tra nội dung và liên kết   ←   Đối chiếu lịch sử Git
                    ↓
         Phân loại từng phát hiện
                    ↓
      Ghi bằng chứng và giới hạn
```

**Git blob** lưu nội dung một phiên bản file. **Tree** gắn tên file với blob hoặc thư mục con. **Reflog** ghi nhận thay đổi của các tham chiếu trên máy. Trong đợt này, duyệt các ref tìm thấy 18 commit. Tính cả reflog tìm thấy 22. Một blob Graphify có đường dẫn cá nhân nằm ngoài cả 22 commit. Đó là lý do chỉ chia sẻ đúng tập đã kiểm tra và giữ thư mục `.git` ở máy local.

## Vì sao dùng hai cơ chế loại trừ?

- `.gitignore` được chia sẻ với cả nhóm. Quy tắc hiện có đã bao phủ cấu hình lab, capture, khóa riêng và dữ liệu sinh tự động.
- `.git/info/exclude` chỉ áp dụng trên máy này. Hai dòng bổ sung giữ ghi chú Graphify số 13 và dự án beacon smoke trên đĩa, ngoài danh sách file mới thông thường.
- Cả hai cơ chế đều không xóa file đã tracked hoặc lịch sử cũ. Khi đóng gói bằng cách sao chép thư mục, công cụ sao chép cũng có thể lấy các file Git đang bỏ qua.

## Ví dụ phân loại một phát hiện

Một mẫu nhận diện MAC khớp trong [test firmware](../../tests/firmware/test_sensor_core.c). Đọc ngữ cảnh cho thấy test tự dựng header bằng dữ liệu tổng hợp, rồi thử cả địa chỉ bị cấm để kiểm tra hàm từ chối đầu vào. Giữ các mẫu này giúp người nhận chạy lại kiểm thử. Nếu cùng định dạng xuất hiện trong ảnh Dashboard chưa rõ nguồn gốc, cần giữ ảnh ở ngoài tập bàn giao và xác minh trước.

Tương tự, [F07](../evidence/live-to-wazuh-f07.md) giữ thời gian, ID cảnh báo, Agent và số đếm để đối chiếu. Bản xuất JSON gốc có thể chứa thông tin máy và được giữ riêng. Trường `bssid` đã ẩn trong alert không bảo đảm những phần khác của ảnh chụp cũng đã an toàn.

## Câu hỏi phỏng vấn

1. **Vì sao `git status` sạch chưa đủ để đồng ý chia sẻ cả thư mục?** Những file bị bỏ qua vẫn có trên đĩa, kể cả log và cấu hình riêng.
2. **Vì sao không xóa mọi chuỗi giống MAC?** Cần kiểm tra nguồn gốc và mục đích. Xóa dữ liệu tổng hợp có thể làm mất ca kiểm thử biên.
3. **Nếu phát hiện credential thật trong commit cũ, bước đầu tiên là gì?** Dừng công bố phần liên quan, thông báo riêng cho chủ sở hữu và phối hợp thu hồi hoặc thay khóa theo thẩm quyền. Không chép giá trị vào báo cáo. Việc sửa lịch sử cần quyết định riêng.
4. **Khi bổ sung một screenshot sau rà soát, kết quả G08 còn áp dụng cho ảnh đó không?** Ảnh nằm ngoài tập đã duyệt. Cần kiểm tra ảnh, dữ liệu nhận dạng và liên kết, rồi cập nhật phạm vi bằng chứng.
