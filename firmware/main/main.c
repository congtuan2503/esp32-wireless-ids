#include "sdkconfig.h"

#include "esp_log.h"

static const char *const TAG = "wids";

#if CONFIG_WIDS_LIVE_RX

#include "driver/uart_vfs.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "wids_queue.h"
#include "wifi_capture.h"

#include <inttypes.h>
#include <stdio.h>

enum { REPORT_INTERVAL_MS = 5000 };

static wids_event_t event_slots[CONFIG_WIDS_QUEUE_DEPTH];
static wids_queue_t queue = {
    .slots = event_slots,
    .capacity = CONFIG_WIDS_QUEUE_DEPTH,
};
static portMUX_TYPE queue_lock = portMUX_INITIALIZER_UNLOCKED;
static TaskHandle_t uart_task;

static void enqueue_event(const wids_event_t *event)
{
    taskENTER_CRITICAL(&queue_lock);
    const bool enqueued = wids_queue_push(&queue, event);
    taskEXIT_CRITICAL(&queue_lock);
    if (enqueued) {
        xTaskNotifyGive(uart_task);
    }
}

static bool dequeue_event(wids_event_t *event, uint32_t *queue_dropped)
{
    taskENTER_CRITICAL(&queue_lock);
    const bool dequeued = wids_queue_pop(&queue, event);
    *queue_dropped = queue.dropped;
    taskEXIT_CRITICAL(&queue_lock);
    return dequeued;
}

static bool uart_write_line(const char *line, size_t length, bool *needs_line_break)
{
    if (*needs_line_break && (fputc('\n', stdout) == EOF || fflush(stdout) == EOF)) {
        clearerr(stdout);
        return false;
    }

    const bool wrote_line = fwrite(line, 1, length, stdout) == length;
    const bool flushed = fflush(stdout) != EOF;
    *needs_line_break = !wrote_line || !flushed;
    if (*needs_line_break) {
        clearerr(stdout);
    }
    return !*needs_line_break;
}

static void drain_telemetry(void)
{
    const TickType_t report_interval = pdMS_TO_TICKS(REPORT_INTERVAL_MS);
    TickType_t last_report_at = xTaskGetTickCount();
    uint32_t reported_queue_drops = 0;
    uint32_t format_drops = 0;
    uint32_t uart_failures = 0;
    bool needs_line_break = false;
    char line[WIDS_LINE_CAPACITY];

    for (;;) {
        uint32_t queue_drops;
        wids_event_t event;
        if (dequeue_event(&event, &queue_drops)) {
            const size_t length = wids_telemetry_format(&event, CONFIG_WIDS_SENSOR_ID, line, sizeof(line));
            if (length == 0) {
                ++format_drops;
            } else if (!uart_write_line(line, length, &needs_line_break)) {
                ++uart_failures;
            }
        } else {
            ulTaskNotifyTake(pdTRUE, report_interval);
        }

        const TickType_t now = xTaskGetTickCount();
        if (now - last_report_at >= report_interval &&
            (queue_drops != reported_queue_drops || format_drops != 0 || uart_failures != 0)) {
            last_report_at = now;
            const int length = snprintf(line, sizeof(line),
                "wids: queue_drops_total=%" PRIu32 " format_drops=%" PRIu32 " uart_failures=%" PRIu32 "\n",
                queue_drops, format_drops, uart_failures);
            if (length > 0 && (size_t)length < sizeof(line) &&
                uart_write_line(line, (size_t)length, &needs_line_break)) {
                reported_queue_drops = queue_drops;
                format_drops = 0;
                uart_failures = 0;
            }
        }
    }
}

#endif

void app_main(void)
{
#if CONFIG_WIDS_LIVE_RX
    wids_lab_scope_t scope = {.channel = CONFIG_WIDS_LAB_CHANNEL};
    if (!wids_sensor_id_valid(CONFIG_WIDS_SENSOR_ID) || !wids_bssid_parse(CONFIG_WIDS_LAB_BSSID, scope.bssid)) {
        ESP_LOGE(TAG, "Invalid local sensor configuration");
        return;
    }
    if (uart_vfs_dev_port_set_tx_line_endings(CONFIG_ESP_CONSOLE_UART_NUM, ESP_LINE_ENDINGS_LF) != 0) {
        ESP_LOGE(TAG, "UART line ending configuration failed");
        return;
    }

    uart_task = xTaskGetCurrentTaskHandle();
    const esp_err_t err = wids_capture_start(&scope, enqueue_event);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "Passive receiver startup failed: %s", esp_err_to_name(err));
        return;
    }
    drain_telemetry();
#else
    ESP_LOGI(TAG, "Passive receiver disabled by configuration");
#endif
}
