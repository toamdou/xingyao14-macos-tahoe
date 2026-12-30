#pragma once
// Only handle a display-only transition backed by recent local HID activity.
static inline bool xyRestoreNeeded(int display, int lid, int awake, int dark, int blank,
                                  int before, int after, long long idleMs, bool stalled) {
    if (display != 4 || lid != 0 || awake != 1 || idleMs < 0 || idleMs > 3000 ||
        before < 0 || after < 0 || (dark != 0 && dark != 1)) return false;
    return dark == 1 || blank == 1 || (stalled && before == after);
}
