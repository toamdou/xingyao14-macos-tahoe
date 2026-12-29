#import <AVFoundation/AVFoundation.h>
#import <VideoToolbox/VideoToolbox.h>
int main(int argc,char **argv){@autoreleasepool{
 if(argc!=2)return 2;
 NSString *mode=[NSString stringWithUTF8String:argv[1]];
 if([mode isEqual:@"list"]){CFArrayRef list=NULL;VTCopyVideoEncoderList(NULL,&list);if(list)CFRelease(list);}
 NSURL *url=[NSURL fileURLWithPath:[mode stringByAppendingString:@".mov"]];NSError *error=nil;
 AVAssetWriter *w=[[AVAssetWriter alloc]initWithURL:url fileType:AVFileTypeQuickTimeMovie error:&error];if(!w){NSLog(@"%@",error);return 3;}
 NSDictionary *settings=@{AVVideoCodecKey:@"av01",AVVideoWidthKey:@3840,AVVideoHeightKey:@2160,AVVideoEncoderSpecificationKey:@{(__bridge id)kVTVideoEncoderSpecification_RequireHardwareAcceleratedVideoEncoder:@YES}};
 if(![w canApplyOutputSettings:settings forMediaType:AVMediaTypeVideo]){puts("AVFoundation rejected AV1 settings");return 4;}
 AVAssetWriterInput *in=[AVAssetWriterInput assetWriterInputWithMediaType:AVMediaTypeVideo outputSettings:settings];
 NSDictionary *attrs=@{(__bridge id)kCVPixelBufferIOSurfacePropertiesKey:@{},(__bridge id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange),(__bridge id)kCVPixelBufferWidthKey:@3840,(__bridge id)kCVPixelBufferHeightKey:@2160};
 AVAssetWriterInputPixelBufferAdaptor *a=[AVAssetWriterInputPixelBufferAdaptor assetWriterInputPixelBufferAdaptorWithAssetWriterInput:in sourcePixelBufferAttributes:attrs];
 [w addInput:in];if(![w startWriting]){NSLog(@"%@",w.error);return 5;}[w startSessionAtSourceTime:kCMTimeZero];
 for(int i=0;i<30;i++){
 for(int j=0;j<300&&!in.readyForMoreMediaData&&w.status==AVAssetWriterStatusWriting;j++)[NSThread sleepForTimeInterval:.01];
 if(!in.readyForMoreMediaData||!a.pixelBufferPool){NSLog(@"%@",w.error);return 6;}
 CVPixelBufferRef b=NULL;if(CVPixelBufferPoolCreatePixelBuffer(NULL,a.pixelBufferPool,&b))return 7;
 if(CVPixelBufferLockBaseAddress(b,0))return 8;
 for(int k=0;k<2;k++)memset(CVPixelBufferGetBaseAddressOfPlane(b,k),k?128:16+i*7,CVPixelBufferGetBytesPerRowOfPlane(b,k)*CVPixelBufferGetHeightOfPlane(b,k));CVPixelBufferUnlockBaseAddress(b,0);
 BOOL ok=[a appendPixelBuffer:b withPresentationTime:CMTimeMake(i,30)];CVPixelBufferRelease(b);if(!ok){NSLog(@"%@",w.error);return 9;}}
 [in markAsFinished];dispatch_semaphore_t done=dispatch_semaphore_create(0);[w finishWritingWithCompletionHandler:^{dispatch_semaphore_signal(done);}];if(dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10*NSEC_PER_SEC)))return 10;
 NSLog(@"status=%ld error=%@",(long)w.status,w.error);return w.status!=AVAssetWriterStatusCompleted;}}
