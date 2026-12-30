// Query only the availability of an in-memory CoreWiFi profile. No association or radio writes.
#import <Foundation/Foundation.h>
#import <CoreWLAN/CoreWLAN.h>
#include <dlfcn.h>
#include <unistd.h>
@protocol XYInterface <NSObject>
- (void)activate;
- (id)currentKnownNetworkProfile;
- (void)invalidate;
- (void)setTargetNetworkProfile:(id)profile;
@end
int main(void){@autoreleasepool{
 alarm(8);
 if(![CWWiFiClient sharedWiFiClient].interface.powerOn)return 1;
 if(!dlopen("/System/Library/PrivateFrameworks/CoreWiFi.framework/CoreWiFi",RTLD_LOCAL|RTLD_LAZY))return 2;
 id<XYInterface> iface=[NSClassFromString(@"CWFInterface") new];
 id<XYInterface> params=[NSClassFromString(@"CWFAutoJoinParameters") new];
 if(![iface respondsToSelector:@selector(currentKnownNetworkProfile)] || ![params respondsToSelector:@selector(setTargetNetworkProfile:)] || ![iface respondsToSelector:@selector(activate)] || ![iface respondsToSelector:@selector(invalidate)])return 3;
 @try {
  [iface activate];id profile=[iface currentKnownNetworkProfile];
  if(profile)[params setTargetNetworkProfile:profile];
  printf("CoreWiFi profile API available, in-memory target=%d\n",profile!=nil);
 } @catch(NSException *ex){return 4;} @finally {[iface invalidate];}
 return 0;
}}
