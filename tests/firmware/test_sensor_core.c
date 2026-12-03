#include "wids_queue.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

/* Synthetic addresses and header bytes for offline decoding only. */
static const uint8_t lab_bssid[WIDS_MAC_SIZE] = {0x02, 0, 0, 0, 0, 0x01};
static const uint8_t station[WIDS_MAC_SIZE] = {0x02, 0, 0, 0, 0, 0xab};
static const uint8_t broadcast[WIDS_MAC_SIZE] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
static const uint8_t header[WIDS_MANAGEMENT_HEADER_SIZE] = {
    0x80, 0x00, 0x00, 0x00,
    0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
    0x02, 0, 0, 0, 0, 0xab,
    0x02, 0, 0, 0, 0, 0x01,
    0x00, 0x00,
};

static void test_scope_configuration(void)
{
    uint8_t parsed[WIDS_MAC_SIZE];
    assert(wids_bssid_parse("02:00:00:00:00:AB", parsed));
    assert(memcmp(parsed, station, WIDS_MAC_SIZE) == 0);
    assert(!wids_bssid_parse("", parsed));
    assert(!wids_bssid_parse("02-00-00-00-00-01", parsed));
    assert(!wids_bssid_parse("02:00:00:00:00:XX", parsed));
    assert(!wids_bssid_parse("02:00:00:00:00:01\n", parsed));
    assert(!wids_bssid_parse("00:00:00:00:00:00", parsed));
    assert(!wids_bssid_parse("ff:ff:ff:ff:ff:ff", parsed));
    assert(!wids_bssid_parse("01:00:00:00:00:01", parsed));
}

static void test_header_decoding(void)
{
    uint8_t input[WIDS_MANAGEMENT_HEADER_SIZE + 4] = {0};
    memcpy(input, header, sizeof(header));
    wids_mgmt_metadata_t metadata;
    assert(wids_mgmt_decode(input, sizeof(header), lab_bssid, &metadata));
    assert(metadata.subtype == WIDS_BEACON);
    assert(memcmp(metadata.src_mac, station, WIDS_MAC_SIZE) == 0);
    assert(memcmp(metadata.dst_mac, broadcast, WIDS_MAC_SIZE) == 0);
    assert(memcmp(metadata.bssid, lab_bssid, WIDS_MAC_SIZE) == 0);

    assert(!wids_mgmt_decode(NULL, sizeof(input), lab_bssid, &metadata));
    for (size_t length = 0; length < sizeof(header); ++length) {
        assert(!wids_mgmt_decode(input, length, lab_bssid, &metadata));
    }
    assert(!wids_mgmt_decode(input, sizeof(header), station, &metadata));

    input[0] = 0x88;
    assert(!wids_mgmt_decode(input, sizeof(input), lab_bssid, &metadata));
    input[0] = 0x81;
    assert(!wids_mgmt_decode(input, sizeof(input), lab_bssid, &metadata));
    input[0] = 0x80;
    input[1] = 0x01;
    assert(!wids_mgmt_decode(input, sizeof(input), lab_bssid, &metadata));

    input[0] = 0xd0;
    input[1] = 0x80;
    assert(!wids_mgmt_decode(input, sizeof(input) - 1, lab_bssid, &metadata));
    assert(wids_mgmt_decode(input, sizeof(input), lab_bssid, &metadata));
    assert(metadata.subtype == WIDS_ACTION);

    const char *const names[16] = {
        "association_request", "association_response", "reassociation_request", "reassociation_response",
        "probe_request", "probe_response", NULL, NULL,
        "beacon", NULL, "disassociation", "authentication", "deauthentication", "action", NULL, NULL,
    };
    input[1] = 0;
    for (size_t subtype = 0; subtype < sizeof(names) / sizeof(names[0]); ++subtype) {
        input[0] = (uint8_t)(subtype << 4);
        const bool decoded = wids_mgmt_decode(input, sizeof(header), lab_bssid, &metadata);
        assert(decoded == (names[subtype] != NULL));
        if (decoded) {
            assert(strcmp(wids_mgmt_subtype_name(metadata.subtype), names[subtype]) == 0);
        }
    }
    memcpy(input + 16, broadcast, WIDS_MAC_SIZE);
    input[0] = 0x40;
    assert(!wids_mgmt_decode(input, sizeof(header), lab_bssid, &metadata));
}

static void test_queue(void)
{
    wids_event_t slots[2];
    wids_queue_t queue = {.slots = slots, .capacity = 2};
    wids_event_t event = {0};
    wids_event_t output;

    event.uptime_ms = 1;
    assert(wids_queue_push(&queue, &event));
    event.uptime_ms = 2;
    assert(wids_queue_push(&queue, &event));
    event.uptime_ms = 3;
    assert(!wids_queue_push(&queue, &event));
    assert(queue.dropped == 1);
    assert(wids_queue_pop(&queue, &output) && output.uptime_ms == 1);
    event.uptime_ms = 4;
    assert(wids_queue_push(&queue, &event));
    assert(wids_queue_pop(&queue, &output) && output.uptime_ms == 2);
    assert(wids_queue_pop(&queue, &output) && output.uptime_ms == 4);
    assert(!wids_queue_pop(&queue, &output));
    assert(queue.dropped == 1);
}

static void test_telemetry(void)
{
    char line[WIDS_LINE_CAPACITY];
    char longest_id[66];
    memset(longest_id, 'a', sizeof(longest_id) - 1);
    longest_id[65] = '\0';
    assert(!wids_sensor_id_valid(longest_id));
    longest_id[64] = '\0';
    assert(wids_sensor_id_valid(longest_id));
    assert(!wids_sensor_id_valid(""));
    assert(!wids_sensor_id_valid("-first"));
    assert(!wids_sensor_id_valid("lab\"sensor"));
    assert(!wids_sensor_id_valid("lab\nsensor"));

    wids_event_t event = {.uptime_ms = UINT64_C(9007199254740991), .channel = 14, .rssi = -127};
    assert(wids_mgmt_decode(header, sizeof(header), lab_bssid, &event.management));
    event.management.subtype = WIDS_REASSOCIATION_RESPONSE;
    const size_t longest = wids_telemetry_format(&event, longest_id, line, sizeof(line));
    assert(longest > 0 && line[longest - 1] == '\n');
    assert(strstr(line, "\"uptime_ms\":9007199254740991") != NULL);
    assert(wids_telemetry_format(&event, longest_id, line, longest) == 0);
    assert(line[0] == '\0');
    assert(wids_telemetry_format(&event, longest_id, line, longest + 1) == longest);
    assert(wids_telemetry_format(&event, longest_id, line, 0) == 0);

    ++event.uptime_ms;
    assert(wids_telemetry_format(&event, "lab-sensor-01", line, sizeof(line)) == 0);
    event.uptime_ms = 1200;
    event.channel = 0;
    assert(wids_telemetry_format(&event, "lab-sensor-01", line, sizeof(line)) == 0);
    event.channel = 11;
    event.rssi = -128;
    assert(wids_telemetry_format(&event, "lab-sensor-01", line, sizeof(line)) == 0);
    event.rssi = 1;
    assert(wids_telemetry_format(&event, "lab-sensor-01", line, sizeof(line)) == 0);

    uint8_t synthetic_header[sizeof(header)];
    memcpy(synthetic_header, header, sizeof(header));
    synthetic_header[0] = 0xc0;
    event.rssi = -47;
    assert(wids_mgmt_decode(synthetic_header, sizeof(synthetic_header), lab_bssid, &event.management));
    const size_t length = wids_telemetry_format(&event, "lab-sensor-01", line, sizeof(line));
    assert(length > 0 && length == strlen(line) && line[length - 1] == '\n');
    assert(strcmp(line, "WIDS:{\"schema_version\":\"1.0\",\"sensor_id\":\"lab-sensor-01\",\"uptime_ms\":1200,"
                        "\"channel\":11,\"rssi\":-47,\"frame_subtype\":\"deauthentication\","
                        "\"src_mac\":\"02:00:00:00:00:ab\",\"dst_mac\":\"ff:ff:ff:ff:ff:ff\","
                        "\"bssid\":\"02:00:00:00:00:01\"}\n") == 0);
    assert(fwrite(line, 1, length, stdout) == length);
}

int main(void)
{
#ifdef _WIN32
    assert(_setmode(_fileno(stdout), _O_BINARY) != -1);
#endif
    test_scope_configuration();
    test_header_decoding();
    test_queue();
    test_telemetry();
    return 0;
}
