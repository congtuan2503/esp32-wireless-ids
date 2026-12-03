#pragma once

#include "wids_telemetry.h"

typedef struct {
    wids_event_t *slots;
    size_t capacity;
    size_t head;
    size_t count;
    uint32_t dropped;
} wids_queue_t;

/* A fixed-capacity FIFO. Callers serialize access to the queue. */
bool wids_queue_push(wids_queue_t *queue, const wids_event_t *event);
bool wids_queue_pop(wids_queue_t *queue, wids_event_t *event);
