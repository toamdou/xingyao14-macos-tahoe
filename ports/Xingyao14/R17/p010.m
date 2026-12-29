#include "VTAV1.h"
#import <Foundation/Foundation.h>
#import <VideoToolbox/VideoToolbox.h>
#include <stdatomic.h>
#include <sys/sysctl.h>
static atomic_int packets;
static void output(void *ctx,void *ref,OSStatus err,VTEncodeInfoFlags flags,CMSampleBufferRef buf){
    if(!err && buf && CMSampleBufferDataIsReady(buf) && CMSampleBufferGetTotalSampleSize(buf)>0)
        atomic_fetch_add(&packets,1);
}
static long submits(void){
    char b[4096]={}; size_t n=sizeof(b)-1;
    if(sysctlbyname("debug.phxvcn_stat",b,&n,NULL,0)) return -1;
    char *p=strstr(b,"submits "); return p?strtol(p+8,NULL,10):-1;
}
int main(int argc,char **argv){ @autoreleasepool {
    if(argc!=2) return 2;
    CMVideoCodecType codec=!strcmp(argv[1],"av1")?kCMVideoCodecType_AV1:
        !strcmp(argv[1],"hevc")?kCMVideoCodecType_HEVC:kCMVideoCodecType_H264;
    NSDictionary *spec=@{(__bridge id)kVTVideoEncoderSpecification_RequireHardwareAcceleratedVideoEncoder:@YES};
    NSDictionary *attrs=@{(__bridge id)kCVPixelBufferIOSurfacePropertiesKey:@{},
        (__bridge id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_420YpCbCr10BiPlanarVideoRange)};
    long begin=submits(); VTCompressionSessionRef s=NULL;
    OSStatus err=codec==kCMVideoCodecType_AV1 ? XYCreateAV1(3840,2160,(__bridge CFDictionaryRef)spec,(__bridge CFDictionaryRef)attrs,output,NULL,&s) : VTCompressionSessionCreate(NULL,3840,2160,codec,(__bridge CFDictionaryRef)spec,
        (__bridge CFDictionaryRef)attrs,NULL,output,NULL,&s);
    if(err){ printf("%s create=%d\n",argv[1],(int)err); return 1; }
    VTSessionSetProperty(s,kVTCompressionPropertyKey_RealTime,kCFBooleanTrue);
    VTSessionSetProperty(s,kVTCompressionPropertyKey_AllowFrameReordering,kCFBooleanFalse);
    err=VTSessionSetProperty(s,kVTCompressionPropertyKey_ProfileLevel,codec==kCMVideoCodecType_HEVC?kVTProfileLevel_HEVC_Main10_AutoLevel:CFSTR("AV1_Main10_AutoLevel"));
    if(err){printf("profile rejected %d\n",err);return 3;}
    err=VTCompressionSessionPrepareToEncodeFrames(s);
    for(int i=0;i<30 && !err;i++){
        CVPixelBufferRef px=NULL;
        err=CVPixelBufferCreate(NULL,3840,2160,kCVPixelFormatType_420YpCbCr10BiPlanarVideoRange,(__bridge CFDictionaryRef)attrs,&px);
        if(err) break;
        err=CVPixelBufferLockBaseAddress(px,0);
        if(!err){
            for(int plane=0;plane<2;plane++) {
                uint16_t *p=CVPixelBufferGetBaseAddressOfPlane(px,plane);
                size_t words=CVPixelBufferGetHeightOfPlane(px,plane)*CVPixelBufferGetBytesPerRowOfPlane(px,plane)/2;
                for(size_t k=0;k<words;k++) p[k]=(plane?512:65+i*28)<<6;
            }
            CVPixelBufferUnlockBaseAddress(px,0);
            err=VTCompressionSessionEncodeFrame(s,px,CMTimeMake(i,30),CMTimeMake(1,30),NULL,NULL,NULL);
        }
        CVPixelBufferRelease(px);
    }
    OSStatus drain=VTCompressionSessionCompleteFrames(s,kCMTimeInvalid);
    CFTypeRef prop=NULL;
    VTSessionCopyProperty(s,kVTCompressionPropertyKey_UsingHardwareAcceleratedVideoEncoder,NULL,&prop);
    int hw=prop && CFEqual(prop,kCFBooleanTrue); if(prop) CFRelease(prop);
    VTCompressionSessionInvalidate(s); CFRelease(s);
    long end=submits();
    printf("%s encode=%d flush=%d packets=%d hardware=%d VCN=%ld->%ld\n",argv[1],(int)err,(int)drain,atomic_load(&packets),hw,begin,end);
    return err || drain || !hw || atomic_load(&packets)!=30 || begin<0 || end<=begin;
} }
