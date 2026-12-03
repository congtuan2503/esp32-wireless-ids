#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum {
    WIDS_MAC_SIZE = 6,
    WIDS_MANAGEMENT_HEADER_SIZE = 24,
};

typedef enum {
    WIDS_ASSOCIATION_REQUEST = 0,
    WIDS_ASSOCIATION_RESPONSE = 1,
    WIDS_REASSOCIATION_REQUEST = 2,
    WIDS_REASSOCIATION_RESPONSE = 3,
    WIDS_PROBE_REQUEST = 4,
    WIDS_PROBE_RESPONSE = 5,
    WIDS_BEACON = 8,
    WIDS_DISASSOCIATION = 10,
    WIDS_AUTHENTICATION = 11,
    WIDS_DEAUTHENTICATION = 12,
    WIDS_ACTION = 13,
} wids_mgmt_subtype_t;

typedef struct {
    wids_mgmt_subtype_t subtype;
    uint8_t src_mac[WIDS_MAC_SIZE];
    uint8_t dst_mac[WIDS_MAC_SIZE];
    uint8_t bssid[WIDS_MAC_SIZE];
} wids_mgmt_metadata_t;

const char *wids_mgmt_subtype_name(wids_mgmt_subtype_t subtype);
bool wids_bssid_parse(const char *text, uint8_t bssid[WIDS_MAC_SIZE]);

/* Decode a complete management header matching an explicitly configured BSSID. */
bool wids_mgmt_decode(const uint8_t *frame, size_t length,
                      const uint8_t lab_bssid[WIDS_MAC_SIZE], wids_mgmt_metadata_t *metadata);
