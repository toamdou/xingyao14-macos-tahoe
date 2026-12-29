// Link this object into the host executable at build time. Registration is process-local.
#include <VideoToolbox/VideoToolbox.h>
__attribute__((constructor)) static void XYDiscoverVideoCodecs(void) {
    CFArrayRef encoders = NULL;
    (void)VTCopyVideoEncoderList(NULL, &encoders);
    if (encoders) CFRelease(encoders);
}
