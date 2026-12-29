#import <AVFoundation/AVFoundation.h>
#import <VideoToolbox/VideoToolbox.h>
int main(int argc,char**argv){@autoreleasepool{
 if(argc!=2)return 1;
 NSURL *url=[NSURL fileURLWithPath:@"sample.mov"];NSError *err=nil;
 if(strcmp(argv[1],"write")){
 if(!strcmp(argv[1],"list")){CFArrayRef a=NULL;VTCopyVideoEncoderList(NULL,&a);if(a)CFRelease(a);}
 AVURLAsset *asset=[AVURLAsset URLAssetWithURL:url options:nil];AVAssetTrack *track=[asset tracksWithMediaType:AVMediaTypeVideo].firstObject;if(!track)return 8;
 AVAssetReader *reader=[[AVAssetReader alloc] initWithAsset:asset error:&err];
 AVAssetReaderTrackOutput *out=[AVAssetReaderTrackOutput assetReaderTrackOutputWithTrack:track outputSettings:@{(__bridge id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange)}];
 [reader addOutput:out];[reader startReading];int n=0; CMSampleBufferRef sample;
 while((sample=[out copyNextSampleBuffer])){if(CMSampleBufferGetImageBuffer(sample))n++;CFRelease(sample);}
 NSLog(@"frames=%d err=%@",n,reader.error);return n!=30;}
 NSData *cfg=[NSData dataWithContentsOfFile:@"frames/config"];if(!cfg)return 2;
 NSDictionary *ext=@{(__bridge id)kCMFormatDescriptionExtension_SampleDescriptionExtensionAtoms:@{@"av1C":cfg}};
 CMVideoFormatDescriptionRef fmt=NULL;if(CMVideoFormatDescriptionCreate(NULL,kCMVideoCodecType_AV1,3840,2160,(__bridge CFDictionaryRef)ext,&fmt))return 3;
 AVAssetWriter *writer=[[AVAssetWriter alloc] initWithURL:url fileType:AVFileTypeQuickTimeMovie error:&err];
 AVAssetWriterInput *input=[AVAssetWriterInput assetWriterInputWithMediaType:AVMediaTypeVideo outputSettings:nil sourceFormatHint:fmt];
 if(!writer){NSLog(@"%@",err);return 9;}[writer addInput:input];[writer startWriting];[writer startSessionAtSourceTime:kCMTimeZero];
 for(int i=0;i<30;i++){@autoreleasepool{
 NSData *data=[NSData dataWithContentsOfFile:[NSString stringWithFormat:@"frames/%d.obu",i]];size_t n=data.length;if(!n)return 5;
 CMBlockBufferRef b=NULL;if(CMBlockBufferCreateWithMemoryBlock(NULL,NULL,n,NULL,NULL,0,n,0,&b)||CMBlockBufferReplaceDataBytes(data.bytes,b,0,n))return 6;
 CMSampleTimingInfo ti={CMTimeMake(1,30),CMTimeMake(i,30),kCMTimeInvalid};CMSampleBufferRef buf=NULL;if(CMSampleBufferCreateReady(NULL,b,fmt,1,1,&ti,1,&n,&buf))return 7;
 if(i){CFMutableDictionaryRef a=(CFMutableDictionaryRef)CFArrayGetValueAtIndex(CMSampleBufferGetSampleAttachmentsArray(buf,true),0);CFDictionarySetValue(a,kCMSampleAttachmentKey_NotSync,kCFBooleanTrue);}
 for(int j=0;j<500&&!input.readyForMoreMediaData;j++)[NSThread sleepForTimeInterval:0.01];
 if(![input appendSampleBuffer:buf]){NSLog(@"%@",writer.error);return 10;}CFRelease(buf);CFRelease(b);}}
 [input markAsFinished];dispatch_semaphore_t done=dispatch_semaphore_create(0);[writer finishWritingWithCompletionHandler:^{dispatch_semaphore_signal(done);}];if(dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10*NSEC_PER_SEC)))return 11;NSLog(@"write %@",writer.error);return writer.status!=AVAssetWriterStatusCompleted;}}
