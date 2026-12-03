#include "wids_queue.h"

bool wids_queue_push(wids_queue_t *queue, const wids_event_t *event)
{
    if (queue->count == queue->capacity) {
        ++queue->dropped;
        return false;
    }

    const size_t tail = (queue->head + queue->count) % queue->capacity;
    queue->slots[tail] = *event;
    ++queue->count;
    return true;
}

bool wids_queue_pop(wids_queue_t *queue, wids_event_t *event)
{
    if (queue->count == 0) {
        return false;
    }

    *event = queue->slots[queue->head];
    queue->head = (queue->head + 1) % queue->capacity;
    --queue->count;
    return true;
}
