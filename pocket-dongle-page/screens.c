// Licensed under the Apache License, Version 2.0; see LICENSE in the root
// directory of this source tree.
//
// Draws the page's pictures of the dongle's screen with the firmware's own
// drawing code and example values. README.md says how to run it.

#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "view.c"

static unsigned wobble(void) {   // the same on every run
    static unsigned seed = 7;
    return (seed = seed * 1103515245u + 12345u) >> 16 & 0x7fff;
}

static void save(const char *dir, const char *name, const uint8_t *frame) {
    char path[512];
    snprintf(path, sizeof(path), "%s/%s.ppm", dir, name);
    FILE *f = fopen(path, "wb");
    assert(f);
    fprintf(f, "P6 %d %d 255\n", DONGLE_W, DONGLE_H);
    for (int i = 0; i < DONGLE_FRAME_BYTES; i += 2) {
        unsigned v = frame[i] << 8 | frame[i + 1];
        fputc((v >> 11) * 255 / 31, f);
        fputc((v >> 5 & 63) * 255 / 63, f);
        fputc((v & 31) * 255 / 31, f);
    }
    fclose(f);
}

int main(int argc, char **argv) {
    assert(argc == 2);
    static uint8_t frame[DONGLE_FRAME_BYTES];
    static dongle_view_t v;
    v.state = LED_STATE_WS_CONNECTED;
    v.online = true;
    v.rssi = -52;
    memcpy(v.ip, (uint8_t[]){192, 168, 1, 23}, 4);
    v.memory_pct = 68;
    strcpy(v.title, "Muse");
    strcpy(v.ssid, "Home");
    v.uptime_min = 2 * 1440 + 5 * 60;
    v.online_min = 2 * 1440 + 4 * 60;
    v.from_bytes = 184300000;
    v.to_bytes = 96700000;
    for (int i = 0; i < DONGLE_HISTORY; i++) {   // a download, a pause, then an upload
        if (i > 18 && i < 74) v.from_kbps[i] = 5200 + wobble() % 1300;
        if (i > 92 && i < 152) v.to_kbps[i] = 3500 + wobble() % 1100;
        else v.to_kbps[i] = 30;
    }
    v.from_kbps[DONGLE_HISTORY - 1] = 210;
    v.to_kbps[DONGLE_HISTORY - 1] = 1400;
    const char *const names[] = {"home", "traffic", "device"};
    for (v.page = 0; v.page < DONGLE_PAGES; v.page++) {
        memset(frame, 0, sizeof(frame));
        dongle_draw_page(frame, &v);
        save(argv[1], names[v.page], frame);
    }
    memset(frame, 0, sizeof(frame));
    dongle_draw_prompt(frame, false);
    save(argv[1], "pair", frame);
    return 0;
}
