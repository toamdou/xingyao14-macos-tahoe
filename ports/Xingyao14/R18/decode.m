#import <Foundation/Foundation.h>
#import <VideoToolbox/VideoToolbox.h>
#include <stdatomic.h>
static atomic_int decoded;
static void image(void *ctx,void *src,OSStatus err,VTDecodeInfoFlags flags,CVImageBufferRef b,CMTime pts,CMTime duration){if(!err && b && CVPixelBufferGetWidth(b)==3840 && CVPixelBufferGetHeight(b)==2160)atomic_fetch_add(&decoded,1);}
int main(int argc,char**argv){@autoreleasepool{
 if(argc>1 && strstr(argv[1],"supp")) VTRegisterSupplementalVideoDecoderIfAvailable(kCMVideoCodecType_AV1);
 if(argc>1 && strstr(argv[1],"list")){CFArrayRef a=NULL;VTCopyVideoEncoderList(NULL,&a);if(a)CFRelease(a);}

 NSData *cfg=[NSData dataWithContentsOfFile:@"frames/config"];if(!cfg)return 2;
 NSDictionary *ext=@{(__bridge id)kCMFormatDescriptionExtension_SampleDescriptionExtensionAtoms:@{@"av1C":cfg}};
 CMVideoFormatDescriptionRef fmt=NULL;if(CMVideoFormatDescriptionCreate(NULL,kCMVideoCodecType_AV1,3840,2160,(__bridge CFDictionaryRef)ext,&fmt))return 3;
 VTDecompressionOutputCallbackRecord cb={image,NULL};VTDecompressionSessionRef ses=NULL;
 NSDictionary *spec=@{(__bridge id)kVTVideoDecoderSpecification_RequireHardwareAcceleratedVideoDecoder:@YES};
 if(argc>1 && strstr(argv[1],"auto"))spec=nil;
 OSStatus rc=VTDecompressionSessionCreate(NULL,fmt,(__bridge CFDictionaryRef)spec,NULL,&cb,&ses);printf("decode create=%d\n",rc);if(rc)return 4;
 for(int i=0;i<30;i++){@autoreleasepool{
 NSData *data=[NSData dataWithContentsOfFile:[NSString stringWithFormat:@"frames/%d.obu",i]];size_t n=data.length;if(!n)return 5;
 CMBlockBufferRef b=NULL;if(CMBlockBufferCreateWithMemoryBlock(NULL,NULL,n,NULL,NULL,0,n,0,&b)||CMBlockBufferReplaceDataBytes(data.bytes,b,0,n))return 6;
 CMSampleTimingInfo ti={CMTimeMake(1,30),CMTimeMake(i,30),kCMTimeInvalid};CMSampleBufferRef buf=NULL;if(CMSampleBufferCreateReady(NULL,b,fmt,1,1,&ti,1,&n,&buf))return 7;
 rc=VTDecompressionSessionDecodeFrame(ses,buf,0,NULL,NULL);CFRelease(buf);CFRelease(b);if(rc)break;
 }}VTDecompressionSessionFinishDelayedFrames(ses);VTDecompressionSessionWaitForAsynchronousFrames(ses);CFTypeRef hw=NULL;VTSessionCopyProperty(ses,kVTDecompressionPropertyKey_UsingHardwareAcceleratedVideoDecoder,NULL,&hw);printf("rc=%d frames=%d hw=%d\n",rc,atomic_load(&decoded),hw==kCFBooleanTrue);VTDecompressionSessionInvalidate(ses);CFRelease(ses);CFRelease(fmt);return rc||atomic_load(&decoded)!=30||hw!=kCFBooleanTrue;}}
