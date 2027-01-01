# 30 · GitHub Actions CI cho ESP32-WIDS

Day 7 · Block 4B · 26/12/2026 · [Workflow](../../.github/workflows/ci.yml) · [Chạy lại trên Windows](../../tests/README.md#windows-ci-reproduction) · [Bằng chứng G02](../evidence/github-actions-g02.md)

## Một lần kiểm tra diễn ra thế nào?

Continuous Integration (CI) tự chạy kiểm thử khi thay đổi được đưa lên nhánh chính hoặc khi có Pull Request (PR) hướng vào nhánh đó. Runner là máy thực thi job. GitHub chuẩn bị máy Windows, tải mã và cài dependency. Phần pytest dùng dữ liệu tổng hợp. Không cần cắm ESP32 hay cấp tài khoản SIEM cho runner.

```mermaid
flowchart TD
    A["PR vào main hoặc push lên main"] --> B["Windows · Python 3.14 · venv"]
    B --> C["Cài dependency và kiểm tra pip"]
    C --> D["pytest trên dữ liệu tổng hợp"]
    D --> E["Đọc JUnit XML và mã thoát"]
    E --> F{"Các test bắt buộc có đủ và hợp lệ?"}
    F -->|Có| G["PASS · Hiển thị XFAIL nếu có"]
    F -->|Không| H["FAIL · Xem bước lỗi"]
```

**Vì sao chọn Windows?** Hai ca Ctrl+C dùng Windows console. Chạy trên hệ điều hành khác có thể bỏ qua cả hai. Dùng virtual environment giúp kiểm tra cả launcher và Python interpreter. Ca kiểm tra alias cần tạo hard link để xác minh hai đường dẫn cùng trỏ đến một file. [Block 4A](24-day-7-workload-breakdown.md#block-4a) cho thấy môi trường có thể ảnh hưởng kết quả.

## Đọc Job Summary

[Validator](../../scripts/check_ci_results.py) kiểm tra từng test trong báo cáo JUnit XML. Mỗi ca được nhận diện bằng cặp `classname` và `name`. Kiểm tra các module và ca quan trọng giúp phát hiện suite bị thiếu mà vẫn cho phép thêm test mới.

Ví dụ, hai báo cáo dưới đây đều có thể ghi một ca `skipped` trong XML.

| Điều quan sát được | Kết luận |
| --- | --- |
| Ca PowerShell pipeline mang đúng loại `pytest.xfail` và đúng lý do đã biết sau khi kiểm tra log | Có thể đạt nếu các điều kiện còn lại đều đạt. Giới hạn vẫn xuất hiện trên bảng tổng kết. |
| Ca PowerShell pipeline bị bỏ qua vì thiếu `pwsh` | FAIL. Chưa kiểm tra được hành vi trên Windows. |
| Ca này chạy thành công và không còn XFAIL | Chấp nhận. Cần xem lại môi trường trước khi kết luận đã sửa được lỗi. |

Giữ mã thoát của pytest trước khi gọi chương trình tiếp theo. Nếu pytest gặp lỗi mà XML vẫn đọc được, mã thoát khác 0 vẫn làm job thất bại. Bảng tổng kết chỉ lấy số đếm và thông báo định sẵn. XML có thể chứa thông tin máy hoặc nội dung lỗi nên được giữ trong thư mục tạm.

## Truy vết và giới hạn

Trên PR, phân biệt commit đầu nhánh mà developer đẩy lên với commit ghép tạm được checkout để kiểm thử cùng `main`. Khi đối chiếu, lưu cả hai SHA và URL của run. Một run đạt chỉ chứng minh phiên bản đã chạy. Sau khi sửa code, xem kết quả cho phiên bản mới.

G02 kiểm tra tính lặp lại của suite Python trên GitHub. [F07](../evidence/live-to-wazuh-f07.md) kiểm tra chuyển alert tới Wazuh trong lab. Một job CI xanh không chứng minh chất lượng thu sóng, hiệu năng detector hay tình trạng hiện tại của Dashboard.

## Nghiệm thu G02 ngày 01/01/2027

[Run 51939515326](https://github.com/congtuan2503/esp32-wireless-ids/actions/runs/51939515326) cho thấy GitHub ghép đầu nhánh `faa6591` với `main` tại `29fe03c`, rồi checkout bản ghép tạm `cbf71bf`. Xem [ba SHA đầy đủ và kết quả](../evidence/github-actions-g02.md#remote-evidence). Khi PR có commit mới, hãy mở check gắn với commit đó để biết chính xác phiên bản nào đã qua kiểm thử.

Ví dụ, tổng 464 ca gồm 463 PASS và một XFAIL. Validator chỉ chấp nhận ngoại lệ khi tên ca, loại kết quả và lý do đều khớp lỗi launcher đã biết. Nếu PowerShell bị thiếu và pytest bỏ qua ca này, cùng số lượng PASS vẫn có thể dẫn đến CI thất bại. Vì vậy cần đọc cả bảng validator khi nghiệm thu.

## Câu hỏi phỏng vấn

1. Tại sao pytest có thể trả mã 0 dù thiếu PowerShell 7? Validator phát hiện bằng cách nào?
2. Khi pytest thất bại nhưng đọc được XML, vì sao cần giữ cả mã thoát lẫn kết quả phân tích?
3. SHA đầu nhánh và SHA checkout của một PR khác nhau như thế nào?
4. Vì sao chỉ công bố số đếm thay vì đính kèm toàn bộ XML vào PR public?
