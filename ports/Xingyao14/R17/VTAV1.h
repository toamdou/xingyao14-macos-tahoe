#pragma once
#include <VideoToolbox/VideoToolbox.h>
// Discover the system encoder in the calling process. Do not inject into other apps.
static inline OSStatus XYCreateAV1(int32_t width, int32_t height, CFDictionaryRef spec,
        CFDictionaryRef attrs, VTCompressionOutputCallback output, void *ctx, VTCompressionSessionRef *session) {
    CFArrayRef encoders = NULL;
    OSStatus status = VTCopyVideoEncoderList(NULL, &encoders);
    if (encoders) CFRelease(encoders);
    if (status) return status;
    return VTCompressionSessionCreate(NULL, width, height, kCMVideoCodecType_AV1,
            spec, attrs, NULL, output, ctx, session);
}
