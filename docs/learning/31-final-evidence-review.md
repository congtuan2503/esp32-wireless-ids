# 31 · Đọc bằng chứng của prototype ESP32-WIDS

Ngày 01/01/2027 · [Bảng bằng chứng EV01–EV11](../evidence/final-evidence-review.md) · [Kịch bản SOC](28-soc-demo-walkthrough.md)

## Bằng chứng đi được đến đâu?

Mỗi dòng trong Evidence Matrix nối một kết luận với nguồn dữ liệu, cách kiểm tra, kết quả và giới hạn. Khi đọc, hãy tìm đầu vào thật sự của từng lần chạy và điểm cuối cùng đã quan sát được.

```mermaid
flowchart TD
    A["ESP32 thật · 23/12"] --> B["USB Serial · 129 bản ghi hợp lệ"]
    B --> C["Không có burst đủ ngưỡng"]
    D["JSONL tổng hợp · 01/01"] --> E["Replay · 19 hoặc 20 bản ghi"]
    E --> F["File local · 0 hoặc 1 alert"]
    G["Serial mô phỏng · 23/12"] --> H["Live ghi alert tự động"]
    H --> I["Agent → Manager → Dashboard thật"]
```

**Ví dụ.** EV02 và EV03 dùng chung một phiên thu. 126 beacon cộng 3 probe response bằng 129 bản ghi. Cộng thêm 129 lần nữa sẽ đếm trùng. EV08 dùng một phiên khác, trong đó Serial mô phỏng cung cấp burst để kiểm tra đường chuyển alert tới Wazuh. Ghép hai phiên đó thành một lần phát hiện qua RF sẽ làm sai nguồn gốc dữ liệu.

## Cách đối chiếu

1. Mở [runbook](../demos/soc-demo-walkthrough.md#before-the-clock-starts). Mỗi fixture chạy trong một tiến trình riêng để trạng thái detector của lần trước không làm thay đổi kết quả.
2. Kiểm tra 19 bản ghi cho file rỗng, 20 bản ghi cho một dòng JSON. Xem cả ngưỡng, cửa sổ thời gian và BSSID đã được thay bằng `null`.
3. Mở [F07](../evidence/live-to-wazuh-f07.md#evidence-chain). Dùng thời điểm nguồn, Agent, rule và ID của Manager để đối chiếu Dashboard. Hai alert có cùng kích thước 312 byte vẫn có thể thuộc hai lần chạy khác nhau.
4. Phân biệt thời gian chạy pytest với độ trễ của một sự kiện. Để đánh giá hiệu năng cần thống nhất điểm bắt đầu, điểm kết thúc và mục tiêu trước khi đo.

## Khi trình bày với SOC

Burst là tín hiệu cần điều tra. Kiểm tra lịch bảo trì, log AP và ảnh hưởng đến người dùng trước khi kết luận. Nếu gặp lỗi Ctrl+C qua PowerShell pipeline, hãy xem file trước khi chạy lại để tránh ghi trùng alert.

## Câu hỏi phỏng vấn

1. Vì sao thu được 129 bản ghi thật và có một alert trên Dashboard vẫn chưa chứng minh một burst đi xuyên suốt từ anten đến SOC?
2. Vì sao phải tách hai lần Replay 19 và 20 bản ghi? Cooldown có thể ảnh hưởng ra sao?
3. Những trường nào giúp phân biệt alert F07 với alert mới khi cả hai đều dài 312 byte?
4. Khi CI thành công với một XFAIL, bạn sẽ giải thích giới hạn nào cho người vận hành?
