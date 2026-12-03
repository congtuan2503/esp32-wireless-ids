#include "wids_telemetry.h"

#include <inttypes.h>
#include <stdio.h>

enum {
    MAX_SENSOR_ID_LENGTH = 64,
    MAC_STRING_CAPACITY = 18,
};

static bool ascii_alphanumeric(char value)
{
    return (value >= 'a' && value <= 'z') || (value >= 'A' && value <= 'Z') ||
           (value >= '0' && value <= '9');
}

bool wids_sensor_id_valid(const char *sensor_id)
{
    if (!ascii_alphanumeric(sensor_id[0])) {
        return false;
    }

    for (size_t i = 1; sensor_id[i] != '\0'; ++i) {
        if (i >= MAX_SENSOR_ID_LENGTH ||
            (!ascii_alphanumeric(sensor_id[i]) && sensor_id[i] != '-' && sensor_id[i] != '_')) {
            return false;
        }
    }
    return true;
}

static void format_mac(const uint8_t mac[WIDS_MAC_SIZE], char text[MAC_STRING_CAPACITY])
{
    static const char hex[] = "0123456789abcdef";
    for (size_t i = 0; i < WIDS_MAC_SIZE; ++i) {
        text[3 * i] = hex[mac[i] >> 4];
        text[3 * i + 1] = hex[mac[i] & 0x0f];
        text[3 * i + 2] = ':';
    }
    text[MAC_STRING_CAPACITY - 1] = '\0';
}

size_t wids_telemetry_format(const wids_event_t *event, const char *sensor_id, char *line, size_t capacity)
{
    if (capacity == 0) {
        return 0;
    }
    line[0] = '\0';
    const char *subtype = wids_mgmt_subtype_name(event->management.subtype);
    if (subtype == NULL || !wids_sensor_id_valid(sensor_id) || event->uptime_ms > UINT64_C(9007199254740991) ||
        event->channel < 1 || event->channel > 14 || event->rssi < WIDS_MIN_RSSI || event->rssi > WIDS_MAX_RSSI) {
        return 0;
    }

    char src[MAC_STRING_CAPACITY];
    char dst[MAC_STRING_CAPACITY];
    char bssid[MAC_STRING_CAPACITY];
    format_mac(event->management.src_mac, src);
    format_mac(event->management.dst_mac, dst);
    format_mac(event->management.bssid, bssid);

    const int length = snprintf(line, capacity,
        "WIDS:{\"schema_version\":\"1.0\",\"sensor_id\":\"%s\",\"uptime_ms\":%" PRIu64
        ",\"channel\":%u,\"rssi\":%d,\"frame_subtype\":\"%s\","
        "\"src_mac\":\"%s\",\"dst_mac\":\"%s\",\"bssid\":\"%s\"}\n",
        sensor_id, event->uptime_ms, (unsigned)event->channel, (int)event->rssi, subtype, src, dst, bssid);
    if (length < 0 || (size_t)length >= capacity) {
        line[0] = '\0';
        return 0;
    }
    return (size_t)length;
}
