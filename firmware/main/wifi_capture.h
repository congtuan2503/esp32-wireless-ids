#pragma once

#include "esp_err.h"
#include "wids_telemetry.h"

typedef struct {
    uint8_t channel;
    uint8_t bssid[WIDS_MAC_SIZE];
} wids_lab_scope_t;

/* The sink runs in the Wi-Fi driver task. Copy the event before returning. */
typedef void (*wids_event_sink_t)(const wids_event_t *event);

esp_err_t wids_capture_start(const wids_lab_scope_t *scope, wids_event_sink_t sink);
