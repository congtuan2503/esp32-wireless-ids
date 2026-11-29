# Kiểm chứng build ESP-IDF

**Build** biên dịch và tạo file firmware trên máy. **Flash** ghi firmware vào bộ nhớ SPI của board. **Test UART** quan sát dữ liệu board thực sự gửi sau khi chạy. Tách ba bước giúp xác định lỗi nằm ở môi trường build, việc nạp hay luồng truyền dữ liệu.

Ví dụ, `Project build complete` và file `esp32_wids.bin` kích thước 142.112 byte xác nhận build thành công với target `esp32`. Dòng `--flash-size 2MB` mô tả cấu hình của lần build đầu. Sau khi đưa board vào Download Mode bằng nút BOOT và EN, `flash-id` xác nhận phần cứng có **4 MB**. Lần build tiếp theo đã xác nhận cấu hình và tham số nạp cùng dùng **4 MB**. [Kết quả build và đọc SPI flash](../PROGRESS.md#esp-idf-and-esp32-scaffold-build)

Luồng đã kiểm chứng là board chạy bản thử UART → COM4 → script Python bỏ tiền tố `WIDS:` → parser xác thực JSON. Lệnh kiểm tra trả `PASS` và `uptime_ms=43027`. Việc thu metadata Wi-Fi thật có tiêu chí nghiệm thu riêng.

Bản thử cục bộ phát lại một mẫu mỗi giây để máy tính có thể mở cổng sau khi board khởi động. Ví dụ, `uptime_ms` lấy từ timer của board còn `channel` và `rssi` là giá trị tổng hợp. Script bỏ tiền tố `WIDS:`, gọi parser hiện có và chỉ in kết quả ngắn. [Các bước kiểm tra UART](../PROGRESS.md#uart-only-smoke-test)

## Câu hỏi phỏng vấn

1. Vì sao một lần build đạt mới xác nhận khả năng biên dịch cho target `esp32`?
2. Phân biệt `--flash-size` trong lệnh build đề xuất với dung lượng flash đọc từ phần cứng như thế nào?
3. Một dòng `WIDS:{JSON}` tổng hợp đi qua parser giúp kiểm chứng những lớp nào của hệ thống?
