idf_component_register(
    SRCS "main.c" "wifi_capture.c" "wids_mgmt.c" "wids_queue.c" "wids_telemetry.c"
    INCLUDE_DIRS "."
    PRIV_REQUIRES esp_driver_uart esp_event esp_timer esp_wifi freertos
)
