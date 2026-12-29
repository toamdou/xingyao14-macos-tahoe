#import <AVFoundation/AVFoundation.h>
#import <VideoToolbox/VideoToolbox.h>
#include <stdatomic.h>
#include <sys/sysctl.h>
static atomic_int frames;
static void output(void *ctx, void *ref, OSStatus status, VTDecodeInfoFlags flags,
                   CVImageBufferRef image, CMTime time, CMTime duration) {
    if (!status && image && CVPixelBufferGetWidth(image)==1280 && CVPixelBufferGetHeight(image)==720)
        atomic_fetch_add(&frames,1);
}
static long submits(void) {
    char data[4096]={}; size_t n=sizeof(data)-1;
    if(sysctlbyname("debug.phxvcn_stat",data,&n,NULL,0)) return -1;
    char *p=strstr(data,"submits "); return p ? strtol(p+8,NULL,10) : -1;
}
int main(int argc,char **argv) { @autoreleasepool {
    if(argc!=2) return 2;
    VTRegisterSupplementalVideoDecoderIfAvailable(kCMVideoCodecType_VP9);
    AVAsset *asset=[AVAsset assetWithURL:[NSURL fileURLWithPath:@(argv[1])]];
    AVAssetTrack *track=[asset tracksWithMediaType:AVMediaTypeVideo].firstObject;
    if(!track) return 3;
    AVAssetReader *reader=[[AVAssetReader alloc] initWithAsset:asset error:NULL];
    AVAssetReaderTrackOutput *out=[[AVAssetReaderTrackOutput alloc] initWithTrack:track outputSettings:nil];
    [reader addOutput:out]; if(![reader startReading]) return 4;
    VTDecompressionOutputCallbackRecord cb={output,NULL};
    VTDecompressionSessionRef s=NULL;
    NSDictionary *opts=@{(__bridge id)kVTVideoDecoderSpecification_EnableHardwareAcceleratedVideoDecoder:@YES,
                         (__bridge id)kVTVideoDecoderSpecification_RequireHardwareAcceleratedVideoDecoder:@YES};
    NSDictionary *attrs=@{(__bridge id)kCVPixelBufferIOSurfacePropertiesKey:@{},
                          (__bridge id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange)};
    long start=submits(); int count=0; OSStatus err=0;
    CMSampleBufferRef sample;
    while((sample=[out copyNextSampleBuffer])) {
        if (!CMSampleBufferGetNumSamples(sample) || !CMSampleBufferGetDataBuffer(sample)) { CFRelease(sample); continue; }
        CMFormatDescriptionRef fmt=CMSampleBufferGetFormatDescription(sample);
        if(!fmt) fmt=(__bridge CMFormatDescriptionRef)track.formatDescriptions.firstObject;
        if(!s) fprintf(stderr,"codec=%08x support=%d\n",CMFormatDescriptionGetMediaSubType(fmt),VTIsHardwareDecodeSupported(CMFormatDescriptionGetMediaSubType(fmt)));
        if(!s) err=VTDecompressionSessionCreate(kCFAllocatorDefault,fmt,
            (__bridge CFDictionaryRef)opts,(__bridge CFDictionaryRef)attrs,&cb,&s);
        if(err) fprintf(stderr,"session create failed %d\n",(int)err);
        if(!err) err=VTDecompressionSessionDecodeFrame(s,sample,0,NULL,NULL);
        CFRelease(sample); if(err) break; count++;
    }
    int hw=0;
    if(s){
        VTDecompressionSessionFinishDelayedFrames(s); VTDecompressionSessionWaitForAsynchronousFrames(s);
        CFTypeRef v=NULL;
        VTSessionCopyProperty(s,kVTDecompressionPropertyKey_UsingHardwareAcceleratedVideoDecoder,NULL,&v);
        hw=v && CFEqual(v,kCFBooleanTrue); if(v) CFRelease(v);
        VTDecompressionSessionInvalidate(s); CFRelease(s);
    }
    long end=submits();
    printf("%s status=%d samples=%d frames=%d hardware=%d VCN=%ld->%ld\n",argv[1],(int)err,count,atomic_load(&frames),hw,start,end);
    return err || !hw || count!=36 || atomic_load(&frames)!=36 || start<0 || end<=start || reader.status!=AVAssetReaderStatusCompleted;
} }
