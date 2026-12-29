#include <CoreGraphics/CoreGraphics.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/sysctl.h>
static void report(void){ char b[1024]={0};size_t n=sizeof b;if(!sysctlbyname("debug.phxfb_gamma_stat",b,&n,0,0)) puts(b); }
int main(void){
 CGDirectDisplayID d=CGMainDisplayID();uint32_t n=0;
 float r[4096],g[4096],b[4096],test[4096];
 if(!CGDisplayIsBuiltin(d)||CGDisplayGammaTableCapacity(d)>4096||CGGetDisplayTransferByTable(d,4096,r,g,b,&n)||n<2)return 1;
 report();for(unsigned i=0;i<n;i++) test[i]=b[i]*0.96f;
 CGError e=CGSetDisplayTransferByTable(d,n,r,g,test);usleep(350000);report();
 CGError undo=CGSetDisplayTransferByTable(d,n,r,g,b);if(undo)CGDisplayRestoreColorSyncSettings();usleep(350000);report();printf("samples=%u test=%d restore=%d\n",n,e,undo);return e||undo;
}
