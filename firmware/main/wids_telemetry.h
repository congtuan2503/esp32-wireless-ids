#pragma once

#include "wids_mgmt.h"

enum {
    WIDS_LINE_CAPACITY = 320,
    WIDS_MIN_RSSI = -127,
    WIDS_MAX_RSSI = 0,
};

typedef struct {
    uint64_t uptime_ms;
    wids_mgmt_metadata_t management;
    uint8_t channel;
    int8_t rssi;
} wids_event_t;

bool wids_sensor_id_valid(const char *sensor_id);

/* Return the wire length, including LF and excluding the string terminator. */
/* Return zero on failure and discard any truncated output. */
size_t wids_telemetry_format(const wids_event_t *event, const char *sensor_id, char *line, size_t capacity);
