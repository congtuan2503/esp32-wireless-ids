# Xử lý lỗi và privacy mặc định trong Replay

**Lỗi bản ghi** xảy ra khi nội dung một dòng sai UTF-8, JSON hoặc schema. JSONL có ranh giới theo dòng nên Replay có thể bỏ dòng đó và đọc tiếp. **Lỗi I/O** xảy ra khi hệ thống không mở được file hoặc không đọc được dữ liệu. Iterator trả `OSError` về caller vì chưa đọc hết file.

API dùng callback hoặc logger để báo số dòng cùng mã lỗi. Lượt CLI có dòng bị loại nhận mã thoát `1` sau khi đọc hết file. Script gọi CLI có thể dùng mã thoát để nhận biết vấn đề về chất lượng dữ liệu và đọc phần tổng kết để biết bao nhiêu dòng đã được xử lý.

```mermaid
flowchart TD
    File["Mở file hoặc đọc dòng tiếp theo"] -->|Hợp lệ| Event["Trả envelope trong bộ nhớ"]
    File -->|Dòng sai| Skip["Báo số dòng và mã lỗi"]
    File -->|Lỗi I/O| Failure["Trả OSError về caller"]
    File -->|Hết file| Summary["CLI tổng kết số dòng"]
    Event --> File
    Skip --> File
```

Ví dụ, file có `uptime_ms = 1200`, một dòng JSON hỏng, rồi `uptime_ms = 1250`. Replay trả `1200` rồi `1250`, báo `Replay skipped line 2 (invalid_json).` và tổng kết hai dòng hợp lệ, một dòng bị loại. Privacy mặc định giữ envelope trong bộ nhớ, kể cả khi TOML chứa `collector.output_path`. Kết quả CLI chỉ có số lượng và chẩn đoán an toàn. [Test Replay](../../tests/unit/test_replay.py)

## Câu hỏi phỏng vấn

1. Vì sao có thể bỏ qua một dòng JSONL lỗi và vẫn giữ thứ tự sự kiện?
2. Vì sao lỗi đọc file giữa chừng cần trả về caller?
3. Script gọi CLI có thể xác định lượt chạy có dòng bị loại bằng cách nào?
4. Làm sao chứng minh `collector.output_path` không tạo file trong chế độ privacy mặc định?
