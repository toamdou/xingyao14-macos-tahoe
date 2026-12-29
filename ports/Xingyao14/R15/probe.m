// Process-local checks only. Use a fresh process for each registration path.
#import <Metal/Metal.h>
#import <CoreGraphics/CoreGraphics.h>
#import <ColorSync/ColorSync.h>
#include <dlfcn.h>
#define main encode_test
#include "../R14/encode.m"
#undef main
int main(int argc,char **argv){ @autoreleasepool {
    if(argc!=2) return 2;
    if(!strcmp(argv[1],"display")){
        CGDirectDisplayID d=CGMainDisplayID(); CGSize mm=CGDisplayScreenSize(d);
        CGColorSpaceRef space=CGDisplayCopyColorSpace(d);
        CFStringRef name=space?CGColorSpaceCopyName(space):NULL;
        NSLog(@"display %x:%x built-in=%d %.1f x %.1f mm color=%@",CGDisplayVendorNumber(d),CGDisplayModelNumber(d),CGDisplayIsBuiltin(d),mm.width,mm.height,name);
        if(name) CFRelease(name); if(space) CGColorSpaceRelease(space);
        ColorSyncProfileRef profile=ColorSyncProfileCreateWithDisplayID(d);
        if(!profile) return 6;
        CFStringRef desc=ColorSyncProfileCopyDescriptionString(profile);
        NSLog(@"ColorSync profile %@",desc);
        if(desc) CFRelease(desc); CFRelease(profile);
        return 0;
    }
    if(!strcmp(argv[1],"metal")){
        id<MTLDevice> dev=MTLCreateSystemDefaultDevice(); if(!dev) return 3;
        NSLog(@"Metal device %@",dev.name);
    } else if(!strcmp(argv[1],"local")){
        void *h=dlopen("/Library/Video/Plug-Ins/PhxAV1VideoEncoder.bundle/Contents/MacOS/PhxAV1VideoEncoder",RTLD_NOW|RTLD_LOCAL);
        void *factory=h?dlsym(h,"PhxAV1_VTEncoder_CreateInstance"):NULL;
        OSStatus (*reg)(uint32_t,CFDictionaryRef,void *)=dlsym(RTLD_DEFAULT,"VTRegisterVideoEncoderWithInfo");
        if(!factory||!reg) return 4;
        NSDictionary *info=@{@"CMClassImplementationID":@"com.wujie14.videotoolbox.videoencoder.av1.phx",@"CMClassImplementationName":@"Radeon 780M VCN AV1 HW Encoder",@"VTCodecName":@"AV1",@"VTEncoderName":@"Radeon 780M VCN AV1 HW Encoder",@"VTRating":@1000,@"VTIsHardwareAccelerated":@YES};
        if(reg(kCMVideoCodecType_AV1,(__bridge CFDictionaryRef)info,factory)) return 5;
        puts("Explicit registration in test process only");
    } else if(strcmp(argv[1],"plain")) return 2;
    char *args[]={argv[0],"av1",NULL}; return encode_test(2,args);
} }
