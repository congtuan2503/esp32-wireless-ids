# Rà soát ca biên của detector trước Block 3

Ngày 01/12/2026, Asia/Saigon. Bảng ghi **25 nhóm ca đã duyệt**, kết quả kỳ vọng và test xác minh từng nhóm. [Đặc tả rule](../../detection/README.md#management_frame_burst-contract) · [Suite detector](../../tests/unit/test_detection.py)

Detector quan sát uptime theo sensor trước khi lọc. Bản ghi đủ điều kiện đi vào cửa sổ đếm của nhóm trước khi kiểm tra cooldown. Sliding window quyết định bản ghi còn hiệu lực. Cooldown giữ khoảng cách giữa hai quyết định của cùng nhóm. Test cần kiểm tra toàn bộ chuỗi `None` và `BurstDecision`, vì một lần `None` có thể do bị lọc, thiếu số đếm hoặc đang cooldown. Số đếm ở những lần trả `None` có thể được kiểm chứng qua quyết định tiếp theo.

## Ngưỡng, cửa sổ và cooldown

Mỗi dòng bắt đầu với detector mới, ngưỡng **3**, cửa sổ **1000 ms** và cooldown **500 ms**, trừ khi ghi khác. Các mốc tính bằng `telemetry.uptime_ms`. Mọi bản ghi cùng một nhóm đủ điều kiện, trừ khi mô tả chỉ rõ khác.

| Ca | Đầu vào và kết quả kỳ vọng | Test xác minh |
| --- | --- | --- |
| Luồng rỗng, toàn bản ghi bị lọc hoặc dưới ngưỡng | Không có `BurstDecision`. `100, 400` chỉ có hai quan sát. | `test_replay_without_a_burst_returns_no_decisions` |
| Ngưỡng nhỏ nhất | Đặt `threshold = 1`. Bản ghi đủ điều kiện đầu tiên tại `0` phát với `event_count = 1`. | `test_minimum_threshold_can_trigger_on_first_observation_at_zero` |
| Hai phía của mép cửa sổ | Sau `100, 400`, thử độc lập `1099`, `1100` và `1101`. Chỉ `1099` phát với count `3`. | `test_window_excludes_events_at_and_beyond_its_older_edge` |
| Cửa sổ nhỏ nhất và nhiều bản ghi hết hạn | Với `window_ms = 1`, `threshold = 2` và `cooldown_ms = 0`, chuỗi `0, 0, 1, 1` chỉ phát ở bản ghi thứ hai và thứ tư, đều count `2`. Cả hai bản ghi tại `0` hết hạn cùng lúc. | `test_minimum_window_expires_all_observations_at_the_edge` |
| Mốc cooldown và bộ đếm trong thời gian chờ | Chuỗi `100, 400, 1100, 1200, 1699, 1700, 2199, 2200` phát tại `1200`, `1700`, `2200` với count lần lượt `3, 4, 4`. Thử thêm biến thể phát lại ở `1701` và `2201`. | `test_replay_supplies_ordered_envelopes_and_cooldown_keeps_counting` |
| Hết cooldown khi count đã giảm | `100, 101, 1099, 1599, 1600` phát ở `1099` và `1600`, đều count `3`. Tại `1599`, cooldown vừa hết và chỉ còn hai bản ghi. | `test_window_and_cooldown_must_both_allow_a_repeat[below-threshold-at-deadline]` |
| Mép cửa sổ trùng mốc hết cooldown | Với cửa sổ và cooldown cùng `1000 ms`, chuỗi `100, 200, 300, 1200, 1300, 1301` phát tại `300` và `1301`, đều count `3`. Tại `1300`, bản ghi `300` vừa hết hạn và cooldown cũng vừa hết. Count còn `2`. | `test_window_and_cooldown_must_both_allow_a_repeat[coincident-window-edge]` |
| Cửa sổ rỗng trong khi cooldown còn hiệu lực | Với `cooldown_ms = 3000`, `100, 200, 300` phát ở `300`. `1500, 1600, 1700` tạo burst mới và vẫn bị chặn. `3100, 3200, 3300` phát ở `3300`, count `3`. | `test_window_and_cooldown_must_both_allow_a_repeat[window-empty-before-deadline]` |
| Hết cooldown khi nhận frame bị lọc | Sau chuỗi đến `1699` ở trên, đưa `beacon@1700`, rồi frame hợp lệ `@1700`. Chỉ frame hợp lệ phát, với count `4`. | `test_filtered_record_at_cooldown_expiry_emits_no_decision` |
| Uptime trùng nhau và cooldown bằng 0 hoặc dương | Bốn bản ghi đủ điều kiện tại `100`. Với cooldown `0`, bản thứ ba và tư phát. Với cooldown `500`, chỉ bản thứ ba phát. | `test_equal_uptimes_count_separately` |
| Hai nhóm chung deadline | Xen kẽ hai nhóm cùng một sensor tại `100, 200, 300, 799, 800`. Mỗi nhóm phát ở `300` với count `3` và `800` với count `5`. | `test_groups_can_expire_cooldowns_at_the_same_uptime` |
| Sự kiện của nhóm này làm dữ liệu nhóm khác hết hạn | Cùng một sensor đọc `A@100, A@200, B@1000, B@1100, B@1200, A@1200, A@1201, A@1202`. B phát tại `1200`. A phát tại `1202` sau đúng ba bản ghi mới. | `test_observations_expire_across_groups_of_one_sensor` |

## Lọc, phân nhóm và ranh giới phiên

| Ca | Đầu vào và kết quả kỳ vọng | Test xác minh |
| --- | --- | --- |
| Uptime giảm trên bản ghi hợp lệ | Với `threshold = 1`, chuỗi `500, 0, 0` phát ở hai bản ghi đầu. Bản ghi `0` thứ nhất mở phiên và được tính ngay. Bản thứ hai bị cooldown. | `test_eligible_record_that_resets_uptime_counts_in_new_session` |
| Uptime giảm trên bản ghi bị lọc | Sensor X đã phát, nhận `beacon` hoặc BSSID `null` tại `50`, rồi nhận `350, 400, 450`. Detector phải phát ở `450` với count `3`. Frame `350` lớn hơn uptime trước đó, nên test buộc lần reset xảy ra tại `50`. | `test_filtered_record_resets_all_groups_of_only_its_sensor` |
| Bản ghi bị lọc làm tăng uptime gần nhất | `100, 200, beacon@400, 300, 350, 400`. Frame hợp lệ tại `300` mở phiên vì thấp hơn uptime của beacon. Chỉ phát ở frame hợp lệ cuối tại `400`. | `test_filtered_record_advances_last_observed_uptime` |
| Phạm vi reset | Cho sensor X có hai nhóm đã phát và sensor Y còn state. Reset X khi uptime giảm. Mỗi nhóm X cần đủ số quan sát mới để phát. Y giữ số đếm và cooldown theo uptime của Y. | `test_filtered_record_resets_all_groups_of_only_its_sensor` |
| Một frame đến muộn trong cùng phiên thật | File có uptime `100, 250, 200, 300`. Với Telemetry v1, detector mở phiên ở `200` và không phát quyết định. | `test_late_frames_follow_the_uptime_reset_policy[late-in-session]` |
| Bản ghi phiên cũ đến sau restart | File có uptime `10000, 10, 20, 9950, 30, 40`. Bản ghi `9950` thuộc phiên cũ. Với Telemetry v1, detector mở phiên ở `10`, rồi mở lại ở `30` và không phát quyết định. | `test_late_frames_follow_the_uptime_reset_policy[late-from-previous-session]` |
| Khóa nhóm và BSSID `null` | Mặc định tách sensor, BSSID và subtype. Khi bỏ BSSID khỏi khóa, hai BSSID đã biết khác nhau và giá trị `null` cùng được đếm nếu chia sẻ sensor và subtype. | `test_group_counts_and_cooldowns_are_independent`, `test_null_bssid_is_excluded_when_grouping_by_bssid`, `test_without_bssid_key_known_and_null_bssids_count_together` |
| Subtype và metadata ngoài khóa | Khi cấu hình chỉ chọn `deauthentication`, `disassociation` hợp lệ theo schema vẫn bị lọc. Thay đổi channel, RSSI hoặc MAC nguồn/đích vẫn giữ cùng nhóm nếu khóa không đổi. | `test_configured_subtypes_and_key_fields_control_counting` |

## Biên Replay và cấu hình

| Ca | Đầu vào và kết quả kỳ vọng | Test xác minh |
| --- | --- | --- |
| Hai định dạng Replay và host clock thay đổi | Cùng telemetry qua bare JSONL và recorded envelopes có `received_at` trùng hoặc giảm. Mỗi lượt dùng một detector mới và cho cùng toàn bộ chuỗi quyết định. | `test_replay_formats_return_identical_decisions_with_different_host_timestamps` |
| Bản ghi lỗi nằm giữa cửa sổ | `100`, `200`, rồi một record `50` có `channel = 0`, sau đó `300`. Replay báo lỗi tại dòng 3. Detector vẫn phát ở `300`, count `3`. | `test_replay_schema_error_cannot_reset_detector_session` |
| Tách state giữa các instance | Detector thứ nhất đọc `100, 200`. Detector thứ hai đọc `300` và chưa phát. Cho detector thứ nhất đọc `300` thì phát với count `3`. | `test_instances_keep_separate_state_for_the_same_sensor` |
| Giá trị số lớn nhất theo schema | Cấu hình nhận `threshold` và `window_ms` tới `2^53 − 1` và báo lỗi với giá trị vượt giới hạn. Với ngưỡng 3, đọc uptime `M − 1, M, M, M` với `M = 2^53 − 1`. Chỉ bản ghi thứ ba phát vì cooldown vẫn còn hiệu lực. | `test_toml_accepts_schema_upper_bounds_for_threshold_and_window`, `test_invalid_config_identifies_field_without_value`, `test_maximum_uptime_remains_inside_positive_cooldown` |
| TOML và bằng chứng đầu ra | Test disabled, lỗi file/UTF-8/TOML, thiếu/thừa field, kiểu số, subtype và trường grouping. `rule_id` và `severity` khác mặc định đi vào quyết định. | `test_disabled_rule_emits_no_decision`, `test_config_load_failures_are_explicit`, `test_invalid_config_identifies_field_without_value`, `test_configured_subtypes_and_key_fields_control_counting` |

Các test so vị trí trả `None` và toàn bộ `BurstDecision`, gồm `sensor_id`, `frame_subtype`, `uptime_ms`, `event_count`, `threshold` và `window_ms`. Kết quả **61 test detector** và **289 test toàn bộ** PASS là bằng chứng cho E03. JSON alert, Live Mode và độ bền dưới tải thuộc các bước xác minh tiếp theo. Detector xử lý một luồng có thứ tự và giữ phiên theo sensor đến hết vòng đời instance. Hai thiết bị dùng cùng `sensor_id` chia sẻ state theo hợp đồng hiện tại, vì vậy mỗi thiết bị trong cùng luồng cần một logical ID riêng. [Tiến độ và lệnh tái lập](../PROGRESS.md#day-3-detector-boundary-verification)

## Câu hỏi phỏng vấn

1. Vì sao một frame bị lọc vì subtype vẫn có thể làm reset state của sensor?
2. Hai ca nào cho thấy việc một cửa sổ hết hạn và việc cooldown hết hạn là độc lập?
3. Làm sao test chứng minh detector tiếp tục đếm trong cooldown qua các giá trị `None` và `BurstDecision`?
4. Vì sao `received_at` giảm và `uptime_ms` giảm dẫn tới hai hành vi khác nhau trong prototype?
