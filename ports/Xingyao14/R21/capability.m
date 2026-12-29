#import <LocalAuthentication/LocalAuthentication.h>
#import <Foundation/Foundation.h>
int main(){@autoreleasepool{LAContext *c=[LAContext new];NSError *e=nil;BOOL ok=[c canEvaluatePolicy:LAPolicyDeviceOwnerAuthenticationWithBiometrics error:&e];printf("available=%d type=%ld error=%ld\n",ok,(long)c.biometryType,(long)e.code);return !ok;}}
