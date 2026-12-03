# ESP-IDF application component

| File | Responsibility |
| --- | --- |
| `main.c` | Validate local settings, synchronize queue access across the Wi-Fi driver and application tasks, and write telemetry and diagnostics to the configured UART console. |
| `wifi_capture.c` | Filter management RX, check driver status, channel and length, and attach metadata supplied by the driver and monotonic uptime. |
| `wids_mgmt.c` | Decode the supported management subtypes and address fields within the lab BSSID scope. |
| `wids_queue.c` | Copy events into a fixed-capacity FIFO, drop incoming events at capacity, and count those drops. |
| `wids_telemetry.c` | Validate the event's serialization bounds and format a complete `WIDS:` line with LF termination. |

`Kconfig.projbuild` defines the receiver switch with RF off by default, the logical sensor ID, the primary lab channel, the AP BSSID, and queue capacity. The starting queue depth is 32 events. Diagnostics use plain console lines with counters or error codes. Telemetry uses the configured console baud rate, which is 115200 on the verified scaffold configuration. [Firmware build and offline checks](../README.md) · [Wire contract](../../docs/ARCHITECTURE.md#firmware-wire-framing)
