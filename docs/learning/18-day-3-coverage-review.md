# Vòng đánh giá coverage Day 3 · Block 1–3

Ngày 01/12/2026, Asia/Saigon. Đối chiếu đặc tả rule, implementation trong `detection/` và [25 nhóm ca đã duyệt](17-day-3-boundary-audit.md). Đo bằng Coverage.py 7.13.4 trên Python 3.14.2. Chạy mỗi lỗi mô phỏng trong một Python subprocess, chỉ thay code lúc import rồi chạy suite detector. Một lỗi được tính là bắt được khi pytest báo test thất bại. [Suite detector](../../tests/unit/test_detection.py)

## Kết quả của hai vòng

| Phép đo | Vòng đầu | Sau bổ sung 5 test |
| --- | ---: | ---: |
| `burst.py` · dòng thực thi | 55/55 | 55/55 |
| `burst.py` · nhánh | 14/14 | 14/14 |
| `config.py` · dòng thực thi | 56/56 | 56/56 |
| `config.py` · nhánh | 26/26 | 26/26 |
| Lỗi mô phỏng được test phát hiện | 20/25 | 25/25 |
| Pytest tập trung | 61 PASS | 66 PASS |

**Line coverage** cho biết dòng nào đã chạy. **Branch coverage** cho biết các hướng đi nào của code đã chạy theo cách Coverage.py ghi nhận. Kiểm thử bằng lỗi mô phỏng đo xem assertion có phát hiện được một thay đổi sai cụ thể hay không. Kết quả `25/25` áp dụng cho 25 lỗi đã chọn, gồm mép cửa sổ, ngưỡng, cooldown, reset, grouping và validation cấu hình.

## Vì sao 100% branch coverage vẫn còn lỗ hổng

Test `cooldown_ms = -1` đã đi vào nhánh báo lỗi. Nếu vô tình đổi điều kiện kiểm tra kiểu từ `type(value) is int` thành `isinstance(value, int)`, nhánh đó vẫn được test cũ bao phủ. `True` cũng có thể lọt qua vì `bool` là lớp con của `int` trong Python. Test mới yêu cầu cả `true` và `0.5` trong TOML phải bị từ chối với lỗi đúng trường `cooldown_ms`.

Ba test còn lại yêu cầu constructor từ chối list có thể sửa cho `subtypes` và `group_by`, đồng thời yêu cầu phần tử số trong `group_by` trả `BurstConfigError`. Bản TOML có array hợp lệ vẫn được loader chuyển thành tuple trước khi tạo config. Sau khi bổ sung, chạy lại cùng 25 lỗi mô phỏng và suite đầy đủ **294 test PASS**. [Bằng chứng và lệnh PowerShell](../PROGRESS.md#day-3-coverage-review)

## Câu hỏi phỏng vấn

1. Vì sao một test về cooldown âm có thể đạt branch coverage và vẫn bỏ sót lỗi chấp nhận boolean?
2. Vì sao khi đo lỗi mô phỏng cần phân biệt test thực sự FAIL với lỗi collection?
3. Nên dùng test nào để chứng minh bộ đếm tiếp tục cập nhật trong cooldown?
4. Con số `25/25` mô tả chất lượng của tập test trên phạm vi nào?
