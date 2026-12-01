# Đặc tả rule burst đã duyệt

Ngày 01/12/2026, Asia/Saigon. Đầu việc 1 chốt cách đếm và mốc phát alert của `management_frame_burst`. Bảng kết quả kỳ vọng trong đặc tả dùng để viết detector và test ở các block tiếp theo. [Đặc tả tiếng Anh](../../detection/README.md#management_frame_burst-contract)

## Từ sự kiện đến quyết định

**Sliding window** là cửa sổ trượt theo `uptime_ms` của phiên sensor. Sự kiện vừa đúng `window_ms` tuổi rời cửa sổ, còn sự kiện hiện tại được thêm vào. Cách này xác định rõ số đếm ở mép cửa sổ và giữ quyết định ổn định khi Replay chạy nhanh hoặc chậm hơn. Uptime giảm reset cửa sổ và cooldown của sensor tương ứng. Gói đến sai thứ tự có thể gây reset vì chưa có boot ID.

**Khóa nhóm** mặc định gồm sensor, BSSID và subtype. Khi dùng BSSID làm khóa, sự kiện có `bssid = null` vẫn cập nhật phiên nhưng bị bỏ qua khi đếm. Điều này tránh gộp các BSSID chưa xác định thành một burst. Cấu hình bỏ BSSID khỏi khóa sẽ đếm gộp theo sensor và subtype. `evidence.bssid` được đặt thành `null` trước khi ghi alert theo privacy mặc định.

**Cooldown** giữ khoảng cách giữa các alert của cùng nhóm. Sự kiện đến trong cooldown vẫn vào cửa sổ và các sự kiện cũ vẫn được loại theo thời gian. Khi cooldown kết thúc, một sự kiện mới có thể phát alert nếu số đếm còn đủ ngưỡng. Cách này giữ tín hiệu về burst kéo dài.

```mermaid
flowchart TD
    A["Envelope hợp lệ theo thứ tự Replay"] --> B["Cập nhật phiên sensor và reset state nếu uptime giảm"]
    B --> C{"Subtype và BSSID đủ điều kiện theo cấu hình?"}
    C -->|Không| D["Đọc sự kiện tiếp theo"]
    C -->|Có| E["Chọn nhóm, loại sự kiện hết hạn, thêm sự kiện hiện tại"]
    E --> F{"Đủ ngưỡng và hết cooldown?"}
    F -->|Không| D
    F -->|Có| G["Phát alert và lưu uptime làm mốc cooldown"]
    G --> D
```

## Ví dụ chạy tay

Nhóm synthetic có ngưỡng 3, cửa sổ 1.000 ms và cooldown 500 ms. Sau các sự kiện ở `100` và `400` ms, ta thêm bốn sự kiện sau.

| Uptime (ms) | Số đếm | Kết quả kỳ vọng |
| ---: | ---: | --- |
| 1100 | 2 | Sự kiện `100` vừa hết hạn. Chưa đủ ngưỡng. |
| 1200 | 3 | Phát alert và bắt đầu cooldown. |
| 1699 | 3 | Vẫn đếm sự kiện này. Còn 1 ms cooldown. |
| 1700 | 4 | Cooldown vừa hết. Phát alert vì số đếm vẫn đủ ngưỡng. |

## Câu hỏi phỏng vấn

1. Vì sao sự kiện cách thời điểm hiện tại đúng `window_ms` bị loại khỏi cửa sổ?
2. Vì sao vẫn cập nhật số đếm trong cooldown và điều gì xảy ra tại đúng mốc hết cooldown?
3. Khi dùng BSSID làm khóa nhóm, bỏ bản ghi BSSID `null` khỏi số đếm giúp tránh trường hợp nào?
4. Vì sao detector cần cập nhật phiên trước khi lọc subtype và BSSID?
