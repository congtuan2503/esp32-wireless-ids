#include "wifi_capture.h"

#include "esp_check.h"
#include "esp_event.h"
#include "esp_timer.h"
#include "esp_wifi.h"

enum { FCS_SIZE = 4 };

static const char *const TAG = "wids_capture";
static wids_lab_scope_t lab_scope;
static wids_event_sink_t event_sink;

static void receive_management_frame(void *buffer, wifi_promiscuous_pkt_type_t type)
{
    if (type != WIFI_PKT_MGMT || buffer == NULL) {
        return;
    }

    const uint64_t uptime_ms = (uint64_t)(esp_timer_get_time() / 1000);
    const wifi_promiscuous_pkt_t *packet = buffer;
    const wifi_pkt_rx_ctrl_t *rx = &packet->rx_ctrl;
    if (rx->rx_state != 0 || rx->channel != lab_scope.channel ||
        rx->rssi < WIDS_MIN_RSSI || rx->rssi > WIDS_MAX_RSSI ||
        rx->sig_len < WIDS_MANAGEMENT_HEADER_SIZE + FCS_SIZE) {
        return;
    }

    wids_event_t event = {
        .uptime_ms = uptime_ms,
        .channel = rx->channel,
        .rssi = rx->rssi,
    };
    if (wids_mgmt_decode(packet->payload, rx->sig_len - FCS_SIZE, lab_scope.bssid, &event.management)) {
        event_sink(&event);
    }
}

esp_err_t wids_capture_start(const wids_lab_scope_t *scope, wids_event_sink_t sink)
{
    lab_scope = *scope;
    event_sink = sink;

    ESP_RETURN_ON_ERROR(esp_event_loop_create_default(), TAG, "Event loop initialization failed");

    wifi_init_config_t config = WIFI_INIT_CONFIG_DEFAULT();
    config.nvs_enable = 0;
    esp_err_t ret = ESP_OK;
    ESP_GOTO_ON_ERROR(esp_wifi_init(&config), delete_loop, TAG, "Wi-Fi initialization failed");
    ESP_GOTO_ON_ERROR(esp_wifi_set_mode(WIFI_MODE_NULL), deinit_wifi, TAG, "Passive mode setup failed");
    ESP_GOTO_ON_ERROR(esp_wifi_start(), deinit_wifi, TAG, "Wi-Fi startup failed");
    ESP_GOTO_ON_ERROR(esp_wifi_set_channel(lab_scope.channel, WIFI_SECOND_CHAN_NONE), stop_wifi,
                      TAG, "Lab channel configuration failed");

    const wifi_promiscuous_filter_t filter = {.filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT};
    ESP_GOTO_ON_ERROR(esp_wifi_set_promiscuous_filter(&filter), stop_wifi, TAG, "Management filter setup failed");
    ESP_GOTO_ON_ERROR(esp_wifi_set_promiscuous_rx_cb(receive_management_frame), stop_wifi,
                      TAG, "Receiver callback setup failed");
    ESP_GOTO_ON_ERROR(esp_wifi_set_promiscuous(true), stop_wifi, TAG, "Passive receiver startup failed");
    return ESP_OK;

stop_wifi:
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_wifi_stop());
deinit_wifi:
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_wifi_deinit());
delete_loop:
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_event_loop_delete_default());
    return ret;
}
