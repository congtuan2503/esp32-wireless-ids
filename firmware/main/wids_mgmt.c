#include "wids_mgmt.h"

#include <string.h>

enum {
    MAC_TEXT_LENGTH = 17,
    SUBTYPE_SHIFT = 4,
    VERSION_AND_TYPE_MASK = 0x0f,
    DS_DIRECTION_MASK = 0x03,
    HT_CONTROL_FLAG = 0x80,
    HT_CONTROL_SIZE = 4,
    DESTINATION_OFFSET = 4,
    SOURCE_OFFSET = 10,
    BSSID_OFFSET = 16,
};

static const char *const subtype_names[] = {
    [WIDS_ASSOCIATION_REQUEST] = "association_request",
    [WIDS_ASSOCIATION_RESPONSE] = "association_response",
    [WIDS_REASSOCIATION_REQUEST] = "reassociation_request",
    [WIDS_REASSOCIATION_RESPONSE] = "reassociation_response",
    [WIDS_PROBE_REQUEST] = "probe_request",
    [WIDS_PROBE_RESPONSE] = "probe_response",
    [WIDS_BEACON] = "beacon",
    [WIDS_DISASSOCIATION] = "disassociation",
    [WIDS_AUTHENTICATION] = "authentication",
    [WIDS_DEAUTHENTICATION] = "deauthentication",
    [WIDS_ACTION] = "action",
};

const char *wids_mgmt_subtype_name(wids_mgmt_subtype_t subtype)
{
    const unsigned index = (unsigned)subtype;
    return index < sizeof(subtype_names) / sizeof(subtype_names[0]) ? subtype_names[index] : NULL;
}

static int hex_digit(char digit)
{
    if (digit >= '0' && digit <= '9') {
        return digit - '0';
    }
    if (digit >= 'a' && digit <= 'f') {
        return digit - 'a' + 10;
    }
    if (digit >= 'A' && digit <= 'F') {
        return digit - 'A' + 10;
    }
    return -1;
}

bool wids_bssid_parse(const char *text, uint8_t bssid[WIDS_MAC_SIZE])
{
    static const uint8_t zero[WIDS_MAC_SIZE] = {0};
    uint8_t parsed[WIDS_MAC_SIZE];
    if (strlen(text) != MAC_TEXT_LENGTH) {
        return false;
    }

    for (size_t octet = 0; octet < WIDS_MAC_SIZE; ++octet) {
        const size_t offset = 3 * octet;
        const int high = hex_digit(text[offset]);
        const int low = hex_digit(text[offset + 1]);
        if (high < 0 || low < 0 || (octet + 1 < WIDS_MAC_SIZE && text[offset + 2] != ':')) {
            return false;
        }
        parsed[octet] = (uint8_t)(high * 16 + low);
    }
    if ((parsed[0] & 1) != 0 || memcmp(parsed, zero, sizeof(parsed)) == 0) {
        return false;
    }

    memcpy(bssid, parsed, sizeof(parsed));
    return true;
}

bool wids_mgmt_decode(const uint8_t *frame, size_t length,
                      const uint8_t lab_bssid[WIDS_MAC_SIZE], wids_mgmt_metadata_t *metadata)
{
    if (frame == NULL || length < WIDS_MANAGEMENT_HEADER_SIZE ||
        (frame[0] & VERSION_AND_TYPE_MASK) != 0 || (frame[1] & DS_DIRECTION_MASK) != 0) {
        return false;
    }
    if ((frame[1] & HT_CONTROL_FLAG) != 0 && length < WIDS_MANAGEMENT_HEADER_SIZE + HT_CONTROL_SIZE) {
        return false;
    }

    const wids_mgmt_subtype_t subtype = (wids_mgmt_subtype_t)(frame[0] >> SUBTYPE_SHIFT);
    if (wids_mgmt_subtype_name(subtype) == NULL || memcmp(frame + BSSID_OFFSET, lab_bssid, WIDS_MAC_SIZE) != 0) {
        return false;
    }

    metadata->subtype = subtype;
    memcpy(metadata->src_mac, frame + SOURCE_OFFSET, WIDS_MAC_SIZE);
    memcpy(metadata->dst_mac, frame + DESTINATION_OFFSET, WIDS_MAC_SIZE);
    memcpy(metadata->bssid, frame + BSSID_OFFSET, WIDS_MAC_SIZE);
    return true;
}
