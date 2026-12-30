#pragma once
enum class XYPress { Ignore, Display, Sleep };
static inline XYPress xyPress(bool armed, bool closed, unsigned state, bool dark, bool blank) {
    if (!armed || closed || state > 4) return XYPress::Ignore;
    return state < 4 || dark || blank ? XYPress::Display : XYPress::Sleep;
}
